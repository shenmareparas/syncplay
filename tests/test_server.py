import hashlib
from types import SimpleNamespace

import pytest
from syncplay import constants
from syncplay.server import (
    ControlledRoom,
    PublicRoomManager,
    Room,
    RoomManager,
    SyncFactory,
    Watcher,
)
from syncplay.utils import RoomPasswordProvider


def _make_fake_connector(version="1.7.7", features=None):
    sent = []
    return SimpleNamespace(
        sent=sent,
        getVersion=lambda: version,
        getFeatures=lambda: (
            features
            if features is not None
            else {"uiMode": constants.GRAPHICAL_UI_MODE}
        ),
        setWatcher=lambda w: None,
        isLogged=lambda: True,
        sendState=lambda pos, paused, doSeek, setBy, forced: sent.append(
            ("state", pos, paused, doSeek, forced)
        ),
        sendUserSetting=lambda u, r, f, e: sent.append(("user", u, r.getName(), e)),
        sendNewControlledRoom=lambda r, p: sent.append(("newControlledRoom", r, p)),
        sendControlledRoomAuthStatus=lambda s, u, r: sent.append(
            ("controllerAuth", s, u, r)
        ),
        sendMessage=lambda msg: sent.append(("msg", msg)),
        sendList=lambda: sent.append(("list",)),
        sendSetReady=lambda u, r, m, s: sent.append(("ready", u, r)),
        setPlaylistIndex=lambda u, i: sent.append(("playlistIndex", u, i)),
        setPlaylist=lambda u, f: sent.append(("playlist", u, f)),
        meetsMinVersion=lambda v: True,
        drop=lambda: sent.append(("drop",)),
    )


class TestRoomManagerAndRooms:
    def test_find_free_username_and_room_cleanup(self, monkeypatch):
        monkeypatch.setattr("syncplay.server.reactor.callLater", lambda *a, **kw: None)
        factory = SyncFactory(port=8999, salt="ABCDEFGHIJ")
        rm = factory._roomManager

        w1 = Watcher(factory, _make_fake_connector(), "alice")
        rm.moveWatcher(w1, "room1")
        assert rm.findFreeUsername("alice") == "alice_"
        assert rm.findFreeUsername("ALICE") == "ALICE_"
        assert rm.findFreeUsername("bob") == "bob"

        rm.removeWatcher(w1)
        assert "room1" not in rm.exportRooms()

    def test_temporary_and_permanent_rooms(self):
        rm = RoomManager(permanentRooms=["lobby"])
        rm.loadRooms([])
        assert "lobby" in rm.exportRooms()
        assert rm.exportRooms()["lobby"].isPermanent() is True

        temp_room = Room("show-temp", None)
        assert temp_room.isMarkedAsTemporary() is True
        regular_room = Room("show", None)
        assert regular_room.isMarkedAsTemporary() is False

    def test_public_room_manager_isolates_rooms(self, monkeypatch):
        monkeypatch.setattr("syncplay.server.reactor.callLater", lambda *a, **kw: None)
        factory = SyncFactory(port=8999, isolateRooms=True, salt="ABCDEFGHIJ")
        assert isinstance(factory._roomManager, PublicRoomManager)

        w1 = Watcher(factory, _make_fake_connector(), "alice")
        w2 = Watcher(factory, _make_fake_connector(), "bob")
        factory._roomManager.moveWatcher(w1, "roomA")
        factory._roomManager.moveWatcher(w2, "roomB")

        assert factory._roomManager.getAllWatchersForUser(w1) == [w1]
        assert factory._roomManager.getAllWatchersForUser(w2) == [w2]


class TestControlledRoomAndAuth:
    def test_controlled_room_blocks_non_controllers(self, monkeypatch):
        monkeypatch.setattr("syncplay.server.reactor.callLater", lambda *a, **kw: None)
        salt = "ABCDEFGHIJ"
        factory = SyncFactory(port=8999, salt=salt)
        password = "AB-123-456"
        room_name = RoomPasswordProvider.getControlledRoomName("cinema", password, salt)

        c1 = _make_fake_connector()
        c2 = _make_fake_connector()
        w1 = Watcher(factory, c1, "op")
        w2 = Watcher(factory, c2, "viewer")
        factory._roomManager.moveWatcher(w1, room_name)
        factory._roomManager.moveWatcher(w2, room_name)

        room = w1.getRoom()
        assert isinstance(room, ControlledRoom)

        factory.authRoomController(w1, password, room_name)
        assert room.canControl(w1) is True
        assert room.canControl(w2) is False

        room.setPaused(Room.STATE_PLAYING, setBy=w2)
        assert room.isPaused() is True
        room.setPaused(Room.STATE_PLAYING, setBy=w1)
        assert room.isPlaying() is True

        room.setPlaylist(["a.mkv", "b.mkv"], setBy=w2)
        assert room.getPlaylist() == []
        room.setPlaylist(["a.mkv", "b.mkv"], setBy=w1)
        assert room.getPlaylist() == ["a.mkv", "b.mkv"]


class TestSyncFactoryFeaturesAndMotd:
    def test_factory_password_hash_features_and_motd(self, tmp_path):
        motd_file = tmp_path / "motd.txt"
        motd_file.write_text("Hello $username in $room ($version)", encoding="utf-8")

        factory = SyncFactory(
            port=8999,
            password="secret",
            motdFilePath=str(motd_file),
            isolateRooms=True,
            disableReady=True,
            disableChat=True,
            salt="ABCDEFGHIJ",
        )
        assert factory.password == hashlib.md5(b"secret").hexdigest()
        features = factory.getFeatures()
        assert features["isolateRooms"] is True
        assert features["readiness"] is False
        assert features["chat"] is False

        motd = factory.getMotd(
            "127.0.0.1", "alice", "lobby", constants.RECENT_CLIENT_THRESHOLD
        )
        assert "Hello alice in lobby" in motd


class TestWatcherState:
    def test_watcher_update_state_and_gui_detection(self, monkeypatch):
        monkeypatch.setattr("syncplay.server.reactor.callLater", lambda *a, **kw: None)
        factory = SyncFactory(port=8999, salt="ABCDEFGHIJ")
        conn = _make_fake_connector(features={"uiMode": constants.CONSOLE_UI_MODE})
        watcher = Watcher(factory, conn, "alice")
        room = Room("r1", None)
        room.addWatcher(watcher)

        assert watcher.isGUIUser(conn.getFeatures()) is False
        watcher.updateState(position=10.0, paused=False, doSeek=False, messageAge=0.5)
        assert room.isPlaying() is True
        assert watcher._position == pytest.approx(10.5, abs=0.1)
