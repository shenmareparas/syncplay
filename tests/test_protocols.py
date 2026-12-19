import json
from types import SimpleNamespace

import pytest
from twisted.internet.testing import StringTransport

from syncplay.protocols import (
    JSONCommandProtocol,
    PingService,
    SyncClientProtocol,
    SyncServerProtocol,
)
from syncplay.server import SyncFactory


def _decode_sent_lines(transport):
    raw = transport.value().decode("utf-8").strip()
    if not raw:
        return []
    return [json.loads(line) for line in raw.splitlines() if line.strip()]


class _RecordingJSONProtocol(JSONCommandProtocol):
    def __init__(self):
        self.received = []
        self.errors = []
        self.debug_lines = []

    def showDebugMessage(self, line):
        self.debug_lines.append(line)

    def dropWithError(self, error):
        self.errors.append(error)

    def handleHello(self, payload):
        self.received.append(("Hello", payload))


class TestJSONCommandProtocol:
    def test_line_received_parses_json_and_ignores_blank_lines(self):
        proto = _RecordingJSONProtocol()
        proto.makeConnection(StringTransport())
        proto.lineReceived(b"   ")
        proto.lineReceived(json.dumps({"Hello": {"username": "alice"}}).encode("utf-8"))

        assert proto.received == [("Hello", {"username": "alice"})]
        assert proto.errors == []

    def test_invalid_utf8_and_invalid_json_trigger_drop_with_error(self):
        proto = _RecordingJSONProtocol()
        proto.makeConnection(StringTransport())
        proto.lineReceived(b"\xff\xfe")
        proto.lineReceived(b"{not-json")
        proto.lineReceived(json.dumps({"UnknownCmd": {}}).encode("utf-8"))

        assert len(proto.errors) == 3

    def test_send_message_writes_newline_delimited_utf8_json(self):
        proto = _RecordingJSONProtocol()
        transport = StringTransport()
        proto.makeConnection(transport)
        proto.sendMessage({"Chat": "hello"})

        assert transport.value().endswith(b"\r\n")
        assert _decode_sent_lines(transport) == [{"Chat": "hello"}]


class TestPingService:
    def test_receive_message_updates_rtt_and_forward_delay(self, monkeypatch):
        now = 100.0
        monkeypatch.setattr("syncplay.protocols.time.time", lambda: now)

        ping = PingService()
        ts = ping.newTimestamp()
        now = 100.2
        ping.receiveMessage(ts, senderRtt=0.1)

        assert ping.getRtt() == pytest.approx(0.2)
        assert ping.getLastForwardDelay() > 0

    def test_negative_rtt_ignored(self, monkeypatch):
        monkeypatch.setattr("syncplay.protocols.time.time", lambda: 100.0)
        ping = PingService()
        ping.receiveMessage(105.0, senderRtt=0.0)
        assert ping.getLastForwardDelay() == 0


class TestSyncClientAndServerProtocols:
    def test_server_requires_hello_before_set_or_chat(self, monkeypatch):
        monkeypatch.setattr("syncplay.server.reactor.callLater", lambda *a, **kw: None)
        factory = SyncFactory(port=8999, disableChat=True, salt="ABCDEFGHIJ")
        server_proto = SyncServerProtocol(factory)
        transport = StringTransport()
        server_proto.makeConnection(transport)

        server_proto.lineReceived(json.dumps({"Chat": "hi"}).encode("utf-8"))
        sent = _decode_sent_lines(transport)
        assert "Error" in sent[0]
        assert transport.disconnecting is True

    def test_hello_handshake_between_client_and_server(self, monkeypatch):
        monkeypatch.setattr("syncplay.server.reactor.callLater", lambda *a, **kw: None)
        factory = SyncFactory(port=8999, salt="ABCDEFGHIJ")
        server_proto = SyncServerProtocol(factory)
        server_transport = StringTransport()
        server_proto.makeConnection(server_transport)

        client_state = {
            "username": "alice",
            "room": "cinema",
            "connected": False,
            "server_ver": None,
        }

        class DummyClient:
            _clientSupportsTLS = False
            _serverSupportsTLS = False
            ui = SimpleNamespace(
                showDebugMessage=lambda m: None,
                showMessage=lambda m, **kw: None,
                showErrorMessage=lambda m, **kw: None,
            )
            protocolFactory = SimpleNamespace(stopRetrying=lambda: None, options=None)
            playlist = SimpleNamespace(
                changePlaylist=lambda files, user: None,
                changeToPlaylistIndex=lambda idx, user, resetPosition=False: None,
            )

            def initProtocol(self, p):
                self._p = p

            def destroyProtocol(self):
                pass

            def getUsername(self):
                return client_state["username"]

            def setUsername(self, u):
                client_state["username"] = u

            def getPassword(self):
                return None

            def getRoom(self):
                return client_state["room"]

            def setRoom(self, r):
                client_state["room"] = r

            def getFeatures(self):
                return {
                    "sharedPlaylists": True,
                    "chat": True,
                    "readiness": True,
                    "managedRooms": True,
                }

            def connected(self):
                client_state["connected"] = True

            def sendFile(self):
                pass

            def setServerVersion(self, ver, features):
                client_state["server_ver"] = ver

            def setReady(self, user, isReady, manuallyInitiated, setBy):
                pass

        client_proto = SyncClientProtocol(DummyClient())
        client_transport = StringTransport()
        client_proto.makeConnection(client_transport)

        # Client sends Hello on connectionMade when TLS is disabled
        client_lines = client_transport.value().splitlines()
        assert len(client_lines) == 1
        server_proto.lineReceived(client_lines[0])

        # Server responds with initial Set messages and Hello
        server_lines = server_transport.value().splitlines()
        assert any("Hello" in json.loads(line) for line in server_lines)
        for line in server_lines:
            client_proto.lineReceived(line)

        assert client_proto.logged is True
        assert client_state["connected"] is True
        assert client_state["room"] == "cinema"

    def test_server_rejects_wrong_password(self, monkeypatch):
        monkeypatch.setattr("syncplay.server.reactor.callLater", lambda *a, **kw: None)
        factory = SyncFactory(port=8999, password="secret", salt="ABCDEFGHIJ")
        server_proto = SyncServerProtocol(factory)
        transport = StringTransport()
        server_proto.makeConnection(transport)

        bad_hello = {
            "Hello": {
                "username": "alice",
                "room": {"name": "cinema"},
                "version": "1.7.7",
                "password": "wrong",
            }
        }
        server_proto.lineReceived(json.dumps(bad_hello).encode("utf-8"))
        sent = _decode_sent_lines(transport)
        assert "Error" in sent[0]
        assert transport.disconnecting is True

    def test_tls_inquiry_returns_false_when_server_tls_disabled(self, monkeypatch):
        monkeypatch.setattr("syncplay.server.reactor.callLater", lambda *a, **kw: None)
        factory = SyncFactory(port=8999, salt="ABCDEFGHIJ", tlsCertPath=None)
        server_proto = SyncServerProtocol(factory)
        transport = StringTransport()
        server_proto.makeConnection(transport)

        server_proto.lineReceived(
            json.dumps({"TLS": {"startTLS": "send"}}).encode("utf-8")
        )
        assert _decode_sent_lines(transport) == [{"TLS": {"startTLS": "false"}}]

    def test_client_handle_state_and_ignoring_on_the_fly(self, fake_ui):
        updates = []

        class StubClient:
            _clientSupportsTLS = False
            _serverSupportsTLS = False
            ui = fake_ui

            def initProtocol(self, p):
                pass

            def getUsername(self):
                return "alice"

            def getPassword(self):
                return None

            def getRoom(self):
                return "cinema"

            def getFeatures(self):
                return {}

            def updateGlobalState(self, pos, paused, doSeek, setBy, messageAge):
                updates.append((pos, paused, doSeek, setBy))

            def getLocalState(self):
                return 10.0, False, False, True

        proto = SyncClientProtocol(StubClient())
        transport = StringTransport()
        proto.makeConnection(transport)
        transport.clear()

        # Server sends forced update (serverIgnoringOnTheFly = 1)
        proto.handleState(
            {
                "ignoringOnTheFly": {"server": 1},
                "playstate": {
                    "position": 25.0,
                    "paused": False,
                    "doSeek": True,
                    "setBy": "bob",
                },
                "ping": {"latencyCalculation": 1.0},
            }
        )
        assert updates == [(25.0, False, True, "bob")]
        sent = _decode_sent_lines(transport)
        assert sent[0]["State"]["ignoringOnTheFly"]["server"] == 1
        assert sent[0]["State"]["ignoringOnTheFly"]["client"] == 1
