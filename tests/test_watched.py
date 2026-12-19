import json
import os
from types import SimpleNamespace

import pytest

from syncplay import constants
from syncplay.watched import (
    EpisodeFilenameParser,
    WatchedHistoryError,
    WatchedHistoryImportExportHelper,
    WatchedHistoryInvalidImportError,
    WatchedManager,
    getWatchedHistoryJsonPath,
)


class TestEpisodeFilenameParser:
    def test_explicit_season_episode_and_ranges(self):
        parser = EpisodeFilenameParser()

        info = parser.parse("My.Show.S02E05.1080p.mkv")
        assert info is not None
        assert info["season"] == 2
        assert info["episodeStart"] == 5
        assert info["episodeEnd"] is None

        info_x = parser.parse("My Show 1x12.mkv")
        assert info_x is not None
        assert info_x["season"] == 1
        assert info_x["episodeStart"] == 12

        info_range = parser.parse("My.Show.S01E01-E02.mkv")
        assert info_range is not None
        assert info_range["episodeStart"] == 1
        assert info_range["episodeEnd"] == 2

    def test_fractional_and_episode_word_patterns(self):
        parser = EpisodeFilenameParser()

        info = parser.parse("Anime Title - Episode 12.5.mkv")
        assert info is not None
        assert info["episodeStart"] == 12.5

        info_ep = parser.parse("Show Name Ep 07.mkv")
        assert info_ep is not None
        assert info_ep["episodeStart"] == 7

    def test_contextual_disambiguation(self):
        parser = EpisodeFilenameParser()
        context_files = [
            "[Group] Show Title - 01 [1080p].mkv",
            "[Group] Show Title - 02 [1080p].mkv",
            "[Group] Show Title - 03 [1080p].mkv",
        ]
        ctx = parser.getContext(context_files)
        info = parser.parse("[Group] Show Title - 04 [1080p].mkv", context=ctx)
        assert info is not None
        assert info["episodeStart"] == 4


class TestWatchedHistoryImportExport:
    def test_get_watched_history_json_path(self, tmp_path):
        path = getWatchedHistoryJsonPath({"configDir": str(tmp_path)})
        assert path == str(tmp_path / constants.WATCHED_HISTORY_FILENAME)

    def test_export_and_unindexed_subfolder_files(self, tmp_path):
        config_dir = tmp_path / "cfg"
        config_dir.mkdir()
        media_dir = tmp_path / "media"
        watched_dir = media_dir / "Watched"
        watched_dir.mkdir(parents=True)
        (watched_dir / "Show.S01E01.mkv").write_bytes(b"ep1")
        (watched_dir / "Show.S01E02.mkv").write_bytes(b"ep2")

        helper = WatchedHistoryImportExportHelper(
            {"configDir": str(config_dir)},
            mediaSearchDirectories=[str(media_dir)],
            watchedSubfolderName="Watched",
        )
        unindexed = helper.getUnindexedWatchedSubfolderFiles()
        assert unindexed == ["Show.S01E01.mkv", "Show.S01E02.mkv"]

        export_path = tmp_path / "export.json"
        helper.exportWatchedHistory(str(export_path), addMissingFiles=True)
        assert export_path.is_file()
        exported = json.loads(export_path.read_text(encoding="utf-8"))
        assert exported["version"] == 1
        assert os.path.normcase("Show.S01E01.mkv") in exported["watched"]
        assert os.path.normcase("Show.S01E02.mkv") in exported["watched"]

    def test_export_requires_path(self, tmp_path):
        helper = WatchedHistoryImportExportHelper({"configDir": str(tmp_path)})
        with pytest.raises(WatchedHistoryError):
            helper.exportWatchedHistory("")

    def test_import_rejects_invalid_json(self, tmp_path):
        config_dir = tmp_path / "cfg"
        config_dir.mkdir()
        bad_import = tmp_path / "bad.json"
        bad_import.write_text("{not valid json", encoding="utf-8")

        helper = WatchedHistoryImportExportHelper({"configDir": str(config_dir)})
        with pytest.raises(WatchedHistoryInvalidImportError):
            helper.importAndMergeWatchedHistory(str(bad_import))


class TestWatchedManager:
    def test_queue_auto_move_skips_urls_and_deduplicates(self, tmp_path, fake_ui):
        client = SimpleNamespace(
            ui=fake_ui,
            userlist=SimpleNamespace(currentUser=SimpleNamespace(file=None)),
            fileSwitch=SimpleNamespace(updateInfo=lambda queueIfUpdating=True: None),
        )
        manager = WatchedManager(client)

        manager.queueAutoMove("https://example.com/video.mp4")
        assert manager._pendingMoves == []

        video = tmp_path / "ep01.mkv"
        video.write_bytes(b"video")
        manager.queueAutoMove(str(video))
        manager.queueAutoMove(str(video))
        assert len(manager._pendingMoves) == 1

    def test_process_queue_moves_file_when_autocreate_enabled(self, tmp_path, fake_ui):
        constants.WATCHED_SUBFOLDER = "Watched"
        constants.WATCHED_AUTOMOVE = True
        constants.WATCHED_AUTOCREATESUBFOLDERS = True

        video = tmp_path / "ep01.mkv"
        video.write_bytes(b"video")
        client = SimpleNamespace(
            ui=fake_ui,
            userlist=SimpleNamespace(currentUser=SimpleNamespace(file=None)),
            fileSwitch=SimpleNamespace(updateInfo=lambda queueIfUpdating=True: None),
        )
        manager = WatchedManager(client)
        manager.queueAutoMove(str(video))
        manager.processQueue()

        moved = tmp_path / "Watched" / "ep01.mkv"
        assert moved.is_file()
        assert not video.exists()
        assert manager._pendingMoves == []
