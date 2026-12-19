import io
import json
from types import SimpleNamespace
from syncplay import constants
from syncplay.ui.json_bridge import JsonBridgeUI


class _ImmediateReactor:
    def callFromThread(self, fn, *args, **kwargs):
        fn(*args, **kwargs)


class _FakePlaylist:
    def __init__(self):
        self.calls = []

    def addToPlaylist(self, path):
        self.calls.append(("add", path))

    def deleteAtIndex(self, index):
        self.calls.append(("delete", index))

    def changeToPlaylistIndex(self, index):
        self.calls.append(("select", index))

    def shuffleRemainingPlaylist(self):
        self.calls.append(("shuffle_remaining",))

    def shuffleEntirePlaylist(self):
        self.calls.append(("shuffle_entire",))

    def undoPlaylistChange(self):
        self.calls.append(("undo",))


class _FakeClient:
    def __init__(self):
        self.calls = []
        self.playlist = _FakePlaylist()
        self.playerPositionBeforeLastSeek = 42.0
        self._pos = 120.0
        self._config = {"host": "syncplay.pl", "port": 8999, "room": "Lobby"}

    def getConfig(self):
        return self._config

    def sendChat(self, text):
        self.calls.append(("chat", text))

    def changeReadyState(self, ready, manually_initiated=True):
        self.calls.append(("ready", ready, manually_initiated))

    def setRoom(self, room, reset_autoplay=False):
        self.calls.append(("set_room", room, reset_autoplay))

    def sendRoom(self):
        self.calls.append(("send_room",))

    def openFile(self, path, reset_position=False, from_user=False):
        self.calls.append(("open_file", path, reset_position, from_user))

    def setPaused(self, paused):
        self.calls.append(("set_paused", paused))

    def getPlayerPosition(self):
        return self._pos

    def setPosition(self, pos):
        self.calls.append(("set_position", pos))
        self._pos = pos

    def manualReconnect(self):
        self.calls.append(("reconnect",))

    def stop(self, prompt=False):
        self.calls.append(("stop", prompt))


def test_json_bridge_emits_events():
    out = io.StringIO()
    ui = JsonBridgeUI(stdin=io.StringIO(""), stdout=out)
    ui.showMessage("Hello Syncplay", isMotd=True)
    ui.updateRoomName("TestRoom")

    lines = [json.loads(line) for line in out.getvalue().strip().splitlines()]
    assert lines[0] == {
        "type": "message",
        "payload": {"text": "Hello Syncplay", "isMotd": True},
    }
    assert lines[1] == {"type": "room_updated", "payload": {"room": "TestRoom"}}


def test_json_bridge_handles_invalid_json():
    out = io.StringIO()
    ui = JsonBridgeUI(stdin=io.StringIO(""), stdout=out)
    ui.handleCommand("{not-valid-json")

    event = json.loads(out.getvalue().strip())
    assert event["type"] == "error"
    assert "Invalid JSON command" in event["payload"]["text"]


def test_json_bridge_implements_ui_manager_contract():
    out = io.StringIO()
    ui = JsonBridgeUI(stdin=io.StringIO(""), stdout=out)
    assert ui.uiMode == constants.GRAPHICAL_UI_MODE
    required_methods = [
        "addClient",
        "addFileToPlaylist",
        "setPlaylist",
        "setPlaylistIndexFilename",
        "fileSwitchFoundFiles",
        "setFeatures",
        "setSSLMode",
        "showMessage",
        "updateAutoPlayState",
        "showUserList",
        "setControllerStatus",
        "showErrorMessage",
        "promptFor",
        "userListChange",
        "markEndOfUserlist",
        "updateRoomName",
        "addRoomToList",
        "executeCommand",
        "drop",
    ]
    for method in required_methods:
        assert callable(getattr(ui, method, None)), (
            f"Missing UiManager method: {method}"
        )


def test_json_bridge_show_user_list_dict_file():
    out = io.StringIO()
    ui = JsonBridgeUI(stdin=io.StringIO(""), stdout=out)
    alice = SimpleNamespace(
        username="Alice",
        room="MovieNight",
        isReady=lambda: True,
        isController=lambda: True,
        file={"name": "film.mkv", "duration": 120.5, "size": 1000},
    )
    bob = SimpleNamespace(
        username="Bob",
        room="Lobby",
        isReady=lambda: False,
        isController=lambda: False,
        file=None,
    )
    ui.showUserList(alice, {"MovieNight": [alice], "Lobby": [bob]})

    event = json.loads(out.getvalue().strip())
    assert event["type"] == "userlist_updated"
    users = {u["username"]: u for u in event["payload"]["users"]}
    assert users["Alice"] == {
        "username": "Alice",
        "room": "MovieNight",
        "ready": True,
        "isController": True,
        "file": "film.mkv",
        "duration": 120.5,
    }
    assert users["Bob"]["file"] is None
    assert "MovieNight" in event["payload"]["rooms"]


def test_json_bridge_dispatches_client_commands():
    out = io.StringIO()
    ui = JsonBridgeUI(stdin=io.StringIO(""), stdout=out)
    client = _FakeClient()
    ui._syncplayClient = client
    ui._get_reactor = lambda: _ImmediateReactor()

    ui.handleCommand(json.dumps({"action": "set_ready", "payload": {"ready": True}}))
    ui.handleCommand(json.dumps({"action": "set_room", "payload": {"room": "Cinema"}}))
    ui.handleCommand(json.dumps({"action": "undo_seek", "payload": {}}))
    ui.handleCommand(json.dumps({"action": "playlist_remove", "payload": {"index": 1}}))
    ui.handleCommand(
        json.dumps({"action": "open_file", "payload": {"path": "C:\\video.mkv"}})
    )
    ui.handleCommand(json.dumps({"action": "reconnect", "payload": {}}))

    assert ("ready", True, True) in client.calls
    assert ("set_room", "Cinema", True) in client.calls
    assert ("send_room",) in client.calls
    assert ("set_position", 42.0) in client.calls
    assert client.playerPositionBeforeLastSeek == 120.0
    assert ("delete", 1) in client.playlist.calls
    assert ("open_file", "C:\\video.mkv", False, True) in client.calls
    assert ("reconnect",) in client.calls


def test_json_bridge_emits_utf8_messages():
    out = io.StringIO()
    ui = JsonBridgeUI(stdin=io.StringIO(""), stdout=out)
    ui.showMessage("Hello 🎬 日本語 café")
    event = json.loads(out.getvalue().strip())
    assert event["payload"]["text"] == "Hello 🎬 日本語 café"


def test_json_bridge_discover_players_returns_list():
    players = JsonBridgeUI._discover_players()
    assert isinstance(players, list)
    for item in players:
        assert "name" in item and "path" in item
