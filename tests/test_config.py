import sys

import pytest

from syncplay.players.basePlayer import DummyPlayer
from syncplay.ui.ConfigurationGetter import ConfigurationGetter, InvalidConfigValue


class TestConfigurationGetter:
    def test_no_gui_cli_parsing_and_no_store(self, tmp_path, monkeypatch):
        ini_path = tmp_path / "syncplay.ini"
        initial_ini = "[client_settings]\nhost = saved.example.org\n"
        ini_path.write_text(initial_ini, encoding="utf-8")
        media_dir = tmp_path / "media"
        media_dir.mkdir()
        player_bin = tmp_path / "mpv"
        player_bin.write_text("#!/bin/sh\n", encoding="utf-8")

        getter = ConfigurationGetter()
        monkeypatch.setattr(getter, "_getConfigurationFilePath", lambda: str(ini_path))
        monkeypatch.setattr(
            getter._playerFactory,
            "getPlayerByPath",
            lambda path: DummyPlayer if path == str(player_bin) else None,
        )
        monkeypatch.setattr(
            sys,
            "argv",
            [
                "syncplay",
                "--no-gui",
                "--no-store",
                "--host",
                "127.0.0.1",
                "--name",
                "tester",
                "--room",
                "room1",
                "--player-path",
                str(player_bin),
                "--language",
                "en",
            ],
        )

        config = getter.getConfiguration()
        assert config["noGui"] is True
        assert config["noStore"] is True
        assert config["host"] == "127.0.0.1"
        assert config["name"] == "tester"
        assert config["room"] == "room1"
        assert config["playerClass"] is DummyPlayer
        assert ini_path.read_text(encoding="utf-8") == initial_ini

    def test_ini_save_and_reload(self, tmp_path, monkeypatch):
        ini_path = tmp_path / "syncplay.ini"
        player_bin = tmp_path / "mpv"
        player_bin.write_text("#!/bin/sh\n", encoding="utf-8")

        getter = ConfigurationGetter()
        monkeypatch.setattr(getter, "_getConfigurationFilePath", lambda: str(ini_path))
        monkeypatch.setattr(
            getter._playerFactory,
            "getPlayerByPath",
            lambda path: DummyPlayer if path == str(player_bin) else None,
        )
        monkeypatch.setattr(
            sys,
            "argv",
            [
                "syncplay",
                "--no-gui",
                "--host",
                "example.org:8999",
                "--name",
                "alice",
                "--room",
                "cinema",
                "--player-path",
                str(player_bin),
            ],
        )

        config = getter.getConfiguration()
        assert config["host"] == "example.org"
        assert config["port"] == 8999
        assert ini_path.is_file()

        # Reload saved config without passing --host/--name/--room on CLI
        getter2 = ConfigurationGetter()
        monkeypatch.setattr(getter2, "_getConfigurationFilePath", lambda: str(ini_path))
        monkeypatch.setattr(
            getter2._playerFactory,
            "getPlayerByPath",
            lambda path: DummyPlayer if path == str(player_bin) else None,
        )
        monkeypatch.setattr(sys, "argv", ["syncplay", "--no-gui"])

        reloaded = getter2.getConfiguration()
        assert reloaded["host"] == "example.org"
        assert reloaded["name"] == "alice"
        assert reloaded["room"] == "cinema"

    def test_invalid_port_raises_invalid_config_value(self):
        getter = ConfigurationGetter()
        getter._config["host"] = "127.0.0.1"
        getter._config["port"] = "not-a-port"
        getter._config["room"] = "room"
        getter._config["playerPath"] = "/usr/bin/mpv"
        getter._config["playerClass"] = DummyPlayer

        with pytest.raises(InvalidConfigValue):
            getter._validateArguments()

    def test_relative_configuration_loaded_from_media_dir(self, tmp_path, monkeypatch):
        ini_path = tmp_path / "syncplay.ini"
        show_dir = tmp_path / "shows" / "season1"
        show_dir.mkdir(parents=True)
        media_file = show_dir / "ep01.mkv"
        media_file.write_bytes(b"video")
        rel_cfg = show_dir / ".syncplay"
        rel_cfg.write_text(
            "[client_settings]\nroom = relative-room\n", encoding="utf-8"
        )

        player_bin = tmp_path / "mpv"
        player_bin.write_text("#!/bin/sh\n", encoding="utf-8")

        getter = ConfigurationGetter()
        monkeypatch.setattr(getter, "_getConfigurationFilePath", lambda: str(ini_path))
        monkeypatch.setattr(
            getter._playerFactory,
            "getPlayerByPath",
            lambda path: DummyPlayer if path == str(player_bin) else None,
        )
        monkeypatch.setattr(
            sys,
            "argv",
            [
                "syncplay",
                "--no-gui",
                "--no-store",
                "--host",
                "127.0.0.1",
                "--name",
                "alice",
                "--room",
                "default-room",
                "--player-path",
                str(player_bin),
                str(media_file),
            ],
        )

        config = getter.getConfiguration()
        assert config["room"] == "relative-room"
        assert config["loadedRelativePaths"]
