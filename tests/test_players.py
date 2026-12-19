import threading
from types import SimpleNamespace

import pytest

from syncplay import constants
from syncplay.players.mplayer import MplayerPlayer
from syncplay.players.mpv import MpvPlayer
from syncplay.players.playerFactory import PlayerFactory
from syncplay.players.vlc import VlcPlayer


class TestPlayerFactory:
    def test_factory_discovers_players_and_icons(self, tmp_path):
        factory = PlayerFactory()
        paths = factory.getAvailablePlayerPaths()
        assert len(paths) > 0
        assert factory.getPlayerByPath("/nonexistent/unknown_player_xyz") is None

        fake_mpv = tmp_path / "mpv"
        fake_mpv.write_text("#!/bin/sh\n", encoding="utf-8")
        fake_mpv.chmod(0o755)

        mpv_cls = factory.getPlayerByPath(str(fake_mpv))
        assert mpv_cls is MpvPlayer
        assert factory.getPlayerIconByPath(str(fake_mpv)) == constants.MPV_ICONPATH


class TestVlcPlayerParsing:
    def _make_stub_vlc(self, fake_ui):
        player = VlcPlayer.__new__(VlcPlayer)
        player._client = SimpleNamespace(
            ui=fake_ui,
            getGlobalPaused=lambda: True,
            getGlobalPosition=lambda: 0.0,
            updateFile=lambda *a: None,
        )
        player._filechanged = False
        player._filepath = None
        player._duration = 0
        player._filename = None
        player._paused = True
        player._position = 0.0
        player._pathAsk = threading.Event()
        player._durationAsk = threading.Event()
        player._filenameAsk = threading.Event()
        player._positionAsk = threading.Event()
        player._pausedAsk = threading.Event()
        player.radixChar = "."
        return player

    def test_get_mrl_for_urls_and_local_paths(self):
        assert (
            VlcPlayer.getMRL(None, "https://example.com/my video.mp4")
            == "https://example.com/my%20video.mp4"
        )
        mrl = VlcPlayer.getMRL(None, "/movies/My Show/ep 01.mkv")
        assert mrl.startswith("file://")
        assert "%20" in mrl

    def test_line_received_parses_filepath_and_duration(self, fake_ui):
        player = self._make_stub_vlc(fake_ui)
        player.lineReceived(b"filepath: https://example.com/video%201.mp4")
        assert player._filepath == "https://example.com/video 1.mp4"
        assert player._pathAsk.is_set() is True

        player.lineReceived(b"duration: 123,45")
        assert player._duration == pytest.approx(123.45)
        assert player._durationAsk.is_set() is True


class TestMpvPlayerParsing:
    def _make_stub_mpv(self, fake_ui):
        player = MpvPlayer.__new__(MpvPlayer)
        player._client = SimpleNamespace(
            ui=fake_ui,
            getGlobalPaused=lambda: False,
            getGlobalPosition=lambda: 50.0,
        )
        player.reactor = SimpleNamespace(callFromThread=lambda *a, **kw: None)
        player.fileLoaded = True
        player.lastLoadedTime = 0.0
        player.lastResetTime = None
        player.lastMPVPositionUpdate = 1000.0
        player._position = 0.0
        player._paused = True
        player._duration = None
        player._filepath = None
        player._filename = None
        player._positionAsk = threading.Event()
        player._pausedAsk = threading.Event()
        player._durationAsk = threading.Event()
        player._pathAsk = threading.Event()
        player._filenameAsk = threading.Event()
        player.quitReason = None
        player._getFilename = lambda: None
        player._getLength = lambda: None
        player._getFilepath = lambda: None
        return player

    def test_line_received_parses_properties_and_prefixes(self, fake_ui, monkeypatch):
        monkeypatch.setattr("syncplay.players.mpv.time.time", lambda: 1000.0)
        player = self._make_stub_mpv(fake_ui)

        player.lineReceived("[cplayer] ANS_time-pos=42.5")
        assert player._position == pytest.approx(42.5)
        assert player._positionAsk.is_set() is True

        player.lineReceived("[term-msg] ANS_pause=no")
        assert player._paused is False
        assert player._pausedAsk.is_set() is True

        player.lineReceived("ANS_length=1420.0")
        assert player._duration == pytest.approx(1420.0)
        assert player._durationAsk.is_set() is True

        player.lineReceived("ANS_filename=episode01.mkv")
        assert player._filename == "episode01.mkv"

    def test_store_position_uses_global_when_file_not_loaded(
        self, fake_ui, monkeypatch
    ):
        monkeypatch.setattr("syncplay.players.mpv.time.time", lambda: 1000.0)
        player = self._make_stub_mpv(fake_ui)
        player.fileLoaded = False
        player._storePosition(12.0)
        assert player._position == pytest.approx(50.0)


class TestMplayerPlayerSanitization:
    def test_sanitize_text_and_quote_arg(self):
        player = MplayerPlayer.__new__(MplayerPlayer)
        sanitized = player._sanitizeText('Hello "world" 100% {test}\n')
        assert '\\"' in sanitized
        assert "%%" in sanitized
        assert "\\\\{" in sanitized
        assert "\n" not in sanitized

        quoted = player._quoteArg(r'C:\media\ep "1".mkv')
        assert quoted.startswith('"') and quoted.endswith('"')
        assert "\\\\" in quoted
