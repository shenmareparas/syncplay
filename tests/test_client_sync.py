from types import SimpleNamespace

import pytest

from syncplay import constants, utils
from syncplay.client import SyncplayClient, SyncplayUser
from tests.conftest import make_client_config


def _make_client(fake_ui, fake_player, monkeypatch, **config_overrides):
    monkeypatch.setattr("syncplay.client.reactor.callLater", lambda *a, **kw: None)
    config = make_client_config(**config_overrides)
    client = SyncplayClient(playerClass=None, ui=fake_ui, config=config)
    client._player = fake_player
    client._running = True
    client.serverVersion = "1.7.7"
    client.serverFeatures = {
        "readiness": True,
        "sharedPlaylists": True,
        "chat": True,
        "managedRooms": True,
        "setOthersReadiness": True,
    }
    return client


class TestClientSyncStateMachine:
    def test_initial_global_state_syncs_player_position_and_pause(
        self, fake_ui, fake_player, monkeypatch
    ):
        client = _make_client(fake_ui, fake_player, monkeypatch)
        client.userlist.currentUser.setFile("ep01.mkv", 1200.0, 500000)

        client.updateGlobalState(
            position=45.0, paused=False, doSeek=False, setBy="bob", messageAge=0.0
        )
        assert fake_player.position == pytest.approx(45.0)
        assert fake_player.paused is False

    def test_rewind_on_desync_when_ahead_of_other_user(
        self, fake_ui, fake_player, monkeypatch
    ):
        client = _make_client(fake_ui, fake_player, monkeypatch, rewindThreshold=4.0)
        client.userlist.currentUser.setFile("ep01.mkv", 1200.0, 500000)
        client._lastGlobalUpdate = 1000.0
        client._globalPaused = False
        client._globalPosition = 10.0
        client._lastPlayerUpdate = 1000.0
        client._playerPaused = False
        client._playerPosition = 20.0
        monkeypatch.setattr("syncplay.client.time.time", lambda: 1000.0)

        client.updateGlobalState(
            position=10.0, paused=False, doSeek=False, setBy="bob", messageAge=0.0
        )
        assert fake_player.position == pytest.approx(10.0)

    def test_slowdown_and_revert_to_normal_speed(
        self, fake_ui, fake_player, monkeypatch
    ):
        client = _make_client(
            fake_ui,
            fake_player,
            monkeypatch,
            slowdownThreshold=1.5,
            rewindThreshold=10.0,
        )
        client.userlist.currentUser.setFile("ep01.mkv", 1200.0, 500000)
        client._lastGlobalUpdate = 1000.0
        client._globalPaused = False
        client._globalPosition = 10.0
        client._lastPlayerUpdate = 1000.0
        client._playerPaused = False
        client._playerPosition = 12.5
        monkeypatch.setattr("syncplay.client.time.time", lambda: 1000.0)

        client.updateGlobalState(
            position=10.0, paused=False, doSeek=False, setBy="bob", messageAge=0.0
        )
        assert fake_player.speed == constants.SLOWDOWN_RATE
        assert client._speedChanged is True

        # Now diff is within SLOWDOWN_RESET_THRESHOLD
        client._playerPosition = 10.02
        client.updateGlobalState(
            position=10.0, paused=False, doSeek=False, setBy="bob", messageAge=0.0
        )
        assert fake_player.speed == pytest.approx(1.0)
        assert client._speedChanged is False

    def test_does_not_rewind_against_self(self, fake_ui, fake_player, monkeypatch):
        client = _make_client(
            fake_ui, fake_player, monkeypatch, name="alice", rewindThreshold=4.0
        )
        client.userlist.currentUser.setFile("ep01.mkv", 1200.0, 500000)
        client._lastGlobalUpdate = 1000.0
        client._globalPaused = False
        client._globalPosition = 10.0
        client._lastPlayerUpdate = 1000.0
        client._playerPaused = False
        client._playerPosition = 20.0
        monkeypatch.setattr("syncplay.client.time.time", lambda: 1000.0)

        fake_player.position = 20.0
        client.updateGlobalState(
            position=10.0, paused=False, doSeek=False, setBy="alice", messageAge=0.0
        )
        assert fake_player.position == 20.0


class TestPrivacyAndTrustedURIs:
    def test_privacy_modes_on_update_file(
        self, tmp_path, fake_ui, fake_player, monkeypatch
    ):
        media = tmp_path / "secret_movie.mkv"
        media.write_bytes(b"1234567890")

        hashed_client = _make_client(
            fake_ui,
            fake_player,
            monkeypatch,
            filenamePrivacyMode=constants.PRIVACY_SENDHASHED_MODE,
            filesizePrivacyMode=constants.PRIVACY_SENDHASHED_MODE,
        )
        hashed_client.updateFile("secret_movie.mkv", 100.0, str(media))
        assert hashed_client.userlist.currentUser.file["name"] == utils.hashFilename(
            "secret_movie.mkv"
        )
        assert hashed_client.userlist.currentUser.file["size"] == utils.hashFilesize(10)

        hidden_client = _make_client(
            fake_ui,
            fake_player,
            monkeypatch,
            filenamePrivacyMode=constants.PRIVACY_DONTSEND_MODE,
            filesizePrivacyMode=constants.PRIVACY_DONTSEND_MODE,
        )
        hidden_client.updateFile("secret_movie.mkv", 100.0, str(media))
        assert (
            hidden_client.userlist.currentUser.file["name"]
            == constants.PRIVACY_HIDDENFILENAME
        )
        assert hidden_client.userlist.currentUser.file["size"] == 0

    def test_trusted_uri_checks(self, fake_ui, fake_player, monkeypatch):
        client = _make_client(
            fake_ui,
            fake_player,
            monkeypatch,
            onlySwitchToTrustedDomains=True,
            trustedDomains=["youtube.com", "*.example.org/videos"],
        )
        assert client.isURITrusted("https://www.youtube.com/watch?v=1") is True
        assert client.isURITrusted("https://cdn.example.org/videos/ep1.mp4") is True
        assert client.isURITrusted("https://cdn.example.org/other/ep1.mp4") is False
        assert client.isUntrustedTrustableURI("https://untrusted.net/video.mp4") is True
        assert client.isURITrusted("ftp://youtube.com/file.mkv") is False


class TestUserlistAndPlaylist:
    def test_userlist_readiness_and_file_differences(
        self, fake_ui, fake_player, monkeypatch
    ):
        client = _make_client(
            fake_ui, fake_player, monkeypatch, name="alice", room="room1"
        )
        client.userlist.currentUser.setFile("ep01.mkv", 1200.0, 1000)
        client.userlist.currentUser.setReady(True)

        client.userlist.addUser(
            "bob",
            "room1",
            {"name": "ep02.mkv", "duration": 1200.0, "size": 1000},
            noMessage=True,
            isReady=False,
        )
        assert client.userlist.areAllUsersInRoomReady() is False
        assert client.userlist.usersInRoomNotReady() == "bob"

        diffs = client.userlist.getFileDifferencesForRoom()
        assert "name" in diffs

        client.userlist.setReady("bob", True)
        assert client.userlist.areAllUsersInRoomReady() is True

    def test_playlist_operations_and_m3u8_loading(
        self, tmp_path, fake_ui, fake_player, monkeypatch
    ):
        client = _make_client(fake_ui, fake_player, monkeypatch)
        client.userlist.currentUser.room = "testroom"
        sent_playlists = []
        client._protocol = SimpleNamespace(
            logged=True,
            hadFirstPlaylistIndex=True,
            setPlaylist=lambda files: sent_playlists.append(list(files)),
            setPlaylistIndex=lambda idx: None,
            sendMessage=lambda msg: None,
        )

        pl = client.playlist
        pl.addToPlaylist("ep01.mkv")
        pl.addToPlaylist("ep02.mkv")
        assert pl._playlist == ["ep01.mkv", "ep02.mkv"]

        pl.deleteAtIndex(0)
        assert pl._playlist == ["ep02.mkv"]

        pl.undoPlaylistChange()
        assert pl._playlist == ["ep01.mkv", "ep02.mkv"]

        m3u8 = tmp_path / "list.m3u8"
        m3u8.write_text(
            "#EXTM3U\n#EXTINF:120,Ep1\nep01.mkv\n\nep02.mkv\n", encoding="utf-8"
        )
        pl.loadPlaylistFromFile(str(m3u8))
        assert pl._playlist == ["ep01.mkv", "ep02.mkv"]

    def test_auto_remove_watched_playlist_item_safety_guards(
        self, fake_ui, fake_player, monkeypatch
    ):
        client = _make_client(
            fake_ui,
            fake_player,
            monkeypatch,
            autoRemoveWatchedFromPlaylist=True,
        )
        client.userlist.currentUser.room = "testroom"
        client._protocol = SimpleNamespace(
            logged=True,
            hadFirstPlaylistIndex=True,
            setPlaylist=lambda files: None,
            setPlaylistIndex=lambda idx: None,
            sendMessage=lambda msg: None,
        )
        pl = client.playlist
        pl._playlist = ["ep01.mkv", "ep02.mkv"]
        pl._playlistIndex = 1
        client.userlist.currentUser.setFile("ep02.mkv", 100.0, 1000)

        assert pl.autoRemoveWatchedPlaylistItem("ep01.mkv", expectedIndex=0) is True
        assert pl._playlist == ["ep02.mkv"]
