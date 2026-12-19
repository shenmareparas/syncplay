import pytest

from syncplay import constants, messages, utils
from syncplay.utils import (
    NotControlledRoom,
    RandomStringGenerator,
    RoomPasswordProvider,
)


class TestTimeAndSizeFormatting:
    def test_parse_time_variants(self):
        assert utils.parseTime("42") == 42.0
        assert utils.parseTime("01:30") == 90.0
        assert utils.parseTime("1:02:03.500") == pytest.approx(3723.5)
        assert utils.parseTime("not:a:time") is None

    def test_format_time_ranges(self):
        assert utils.formatTime(0) == "00:00"
        assert utils.formatTime(95) == "01:35"
        assert utils.formatTime(-95) == "-01:35"
        assert utils.formatTime(3661) == "01:01:01"
        assert utils.formatTime(90061) == "1d, 01:01:01"
        assert utils.formatTime(604800, weeksAsTitles=True) == "00:00 (Title 1)"
        assert utils.formatTime(604800, weeksAsTitles=False) == "1w, 0d, 00:00:00"

    def test_format_size(self):
        messages.setLanguage("en")
        assert utils.formatSize(0) == "???"
        assert utils.formatSize("hashed-size") == "???"
        assert utils.formatSize(5 * 1048576) == "5" + messages.getMessage(
            "megabyte-suffix"
        )
        assert utils.formatSize(
            int(1.5 * 1048576), precise=True
        ) == "1.5" + messages.getMessage("megabyte-suffix")


class TestTextAndVersionHelpers:
    def test_truncate_and_split_text(self):
        assert utils.truncateText("hello world", 5) == "hello"
        assert utils.truncateText(b"hello world", 5) == "hello"
        assert utils.splitText("abcdef", 2) == ["ab", "cd", "ef"]

    def test_meets_min_version(self):
        assert utils.meetsMinVersion("1.7.7", "1.7.6") is True
        assert utils.meetsMinVersion("1.7.7", "1.7.7") is True
        assert utils.meetsMinVersion("1.7.5", "1.7.6") is False
        assert utils.meetsMinVersion("1.10.0", "1.7.9") is True

    def test_is_ascii(self):
        assert utils.isASCII("syncplay.mkv") is True
        assert utils.isASCII("アニメ.mkv") is False

    def test_url_and_domain_helpers(self):
        assert utils.isURL("https://www.youtube.com/watch?v=123") is True
        assert utils.isURL("/local/video.mkv") is False
        assert utils.isURL(None) is False
        assert (
            utils.getDomainFromURL("https://www.youtube.com/watch?v=123")
            == "youtube.com"
        )
        assert utils.getDomainFromURL("https://youtu.be/abc") == "youtu.be"
        assert utils.getDomainFromURL("not-a-url") is None

    def test_playlist_is_valid(self):
        assert utils.playlistIsValid(["a.mkv", "b.mkv"]) is True
        assert (
            utils.playlistIsValid(["x.mkv"] * (constants.PLAYLIST_MAX_ITEMS + 1))
            is False
        )
        assert (
            utils.playlistIsValid(["a" * (constants.PLAYLIST_MAX_CHARACTERS + 1)])
            is False
        )


class TestFilenameAndPrivacyComparison:
    def test_strip_and_hash_filename(self):
        assert utils.stripfilename("My.Movie_[2024].mkv", False) == "MyMovie2024mkv"
        assert utils.stripRoomName("+room:AABBCCDDEEFF") == "room"
        assert len(utils.hashFilename("Movie.mkv")) == 12
        assert len(utils.hashFilesize(123456)) == 12

    def test_same_filename_raw_hashed_and_hidden(self):
        assert utils.sameFilename("Movie.mkv", "movie_mkv") is True
        assert utils.sameFilename("Movie.mkv", utils.hashFilename("Movie.mkv")) is True
        assert (
            utils.sameFilename(constants.PRIVACY_HIDDENFILENAME, "anything.mkv") is True
        )
        assert utils.sameFilename("Episode1.mkv", "Episode2.mkv") is False

    def test_same_filesize_and_duration(self):
        assert utils.sameFilesize(0, 9999) is True
        assert utils.sameFilesize(1024, utils.hashFilesize(1024)) is True
        assert utils.sameFilesize(1024, 2048) is False
        assert utils.sameFileduration(100.0, 101.0) is True
        assert utils.sameFileduration(100.0, 110.0) is False


class TestControlledRoomsAndWatchedSubfolders:
    def test_room_password_provider_roundtrip(self):
        salt = RandomStringGenerator.generate_server_salt()
        password = RandomStringGenerator.generate_room_password()
        assert len(salt) == 10
        assert RoomPasswordProvider.PASSWORD_REGEX.match(password)

        controlled = RoomPasswordProvider.getControlledRoomName("anime", password, salt)
        assert RoomPasswordProvider.isControlledRoom(controlled) is True
        assert RoomPasswordProvider.check(controlled, password, salt) is True
        assert RoomPasswordProvider.check(controlled, "ZZ-999-999", salt) is False

    def test_room_password_provider_errors(self):
        with pytest.raises(ValueError):
            RoomPasswordProvider.check("+anime:0123456789AB", "badpass", "SALT")
        with pytest.raises(NotControlledRoom):
            RoomPasswordProvider.check("regular-room", "AA-123-456", "SALT")

    def test_watched_subfolder_helpers(self, tmp_path):
        media_dir = tmp_path / "shows"
        watched_dir = media_dir / "Watched"
        watched_dir.mkdir(parents=True)
        moved_file = watched_dir / "ep01.mkv"
        moved_file.write_bytes(b"data")

        original_path = str(media_dir / "ep01.mkv")
        assert utils.isWatchedSubfolder(str(watched_dir)) is True
        assert utils.isWatchedSubfolder(str(media_dir)) is False
        assert utils.getWatchedSubfolder(str(media_dir)) == str(watched_dir)
        assert utils.getCorrectedDirectoryForFile(original_path) == str(watched_dir)
        assert utils.getCorrectedPathForFile(original_path) == str(moved_file)
