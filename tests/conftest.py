import copy
import pytest

from syncplay import constants, messages
from syncplay.players.basePlayer import BasePlayer


_CONSTANTS_TO_RESTORE = (
    "SHOW_OSD",
    "SHOW_OSD_WARNINGS",
    "SHOW_SLOWDOWN_OSD",
    "SHOW_SAME_ROOM_OSD",
    "SHOW_NONCONTROLLER_OSD",
    "SHOW_DIFFERENT_ROOM_OSD",
    "SHOW_DURATION_NOTIFICATION",
    "SHOW_PLAYLIST_SKIP_WARNINGS",
    "SHOW_PLAYLIST_ORDER_WARNINGS",
    "SHOW_TOOLTIPS",
    "AUTO_REMOVE_WATCHED_FROM_PLAYLIST",
    "DEBUG_MODE",
    "OSD_WARNING_MESSAGE_DURATION",
    "WATCHED_SUBFOLDER",
    "WATCHED_AUTOMOVE",
    "WATCHED_AUTOCREATESUBFOLDERS",
    "WATCHED_HISTORY_ENABLED",
    "WATCHED_HISTORY_FILENAME",
    "FOLDER_SEARCH_FIRST_FILE_TIMEOUT",
    "FOLDER_SEARCH_TIMEOUT",
    "FOLDER_SEARCH_DOUBLE_CHECK_INTERVAL",
    "FOLDER_SEARCH_WARNING_THRESHOLD",
    "MPV_NEW_VERSION",
    "MPV_OSC_VISIBILITY_CHANGE_VERSION",
)


@pytest.fixture(autouse=True)
def restore_constants():
    """Restore mutable module globals in constants and messages after each test."""
    snapshot = {
        name: copy.deepcopy(getattr(constants, name)) for name in _CONSTANTS_TO_RESTORE
    }
    prev_lang = messages.messages.get("CURRENT")
    yield
    for name, value in snapshot.items():
        setattr(constants, name, value)
    messages.messages["CURRENT"] = prev_lang


class FakeUI:
    """Headless UI stub recording calls from SyncplayClient and protocols."""

    def __init__(self):
        self.messages = []
        self.debug_messages = []
        self.errors = []
        self.chat_messages = []
        self.playlists = []
        self.playlist_index_filenames = []
        self.user_lists = []
        self.room_names = []
        self.ssl_modes = []
        self.user_list_changes = 0
        self.file_switch_found_count = 0
        self.autoplay_states = []
        self.added_files = []

    def showMessage(self, message, noPlayer=False, noTimestamp=False, isMotd=False):
        self.messages.append((message, noPlayer, noTimestamp, isMotd))

    def showDebugMessage(self, message):
        self.debug_messages.append(message)

    def showErrorMessage(self, message, criticalerror=False):
        self.errors.append((message, criticalerror))

    def showChatMessage(self, username, message):
        self.chat_messages.append((username, message))

    def setPlaylist(self, newPlaylist, newIndexFilename=None):
        self.playlists.append((list(newPlaylist), newIndexFilename))

    def setPlaylistIndexFilename(self, filename):
        self.playlist_index_filenames.append(filename)

    def showUserList(self, currentUser, rooms):
        self.user_lists.append((currentUser, rooms))

    def userListChange(self):
        self.user_list_changes += 1

    def updateRoomName(self, room=""):
        self.room_names.append(room)

    def setSSLMode(self, sslMode, details=None):
        self.ssl_modes.append((sslMode, details))

    def updateAutoPlayState(self, newState):
        self.autoplay_states.append(newState)

    def fileSwitchFoundFiles(self):
        self.file_switch_found_count += 1

    def addFileToPlaylist(self, path):
        self.added_files.append(path)

    def drop(self):
        pass


class FakePlayer(BasePlayer):
    """In-memory player stub recording playback commands from SyncplayClient."""

    alertOSDSupported = True
    chatOSDSupported = True
    speedSupported = True

    def __init__(self):
        self.paused = True
        self.position = 0.0
        self.speed = 1.0
        self.opened_files = []
        self.displayed_messages = []
        self.ask_count = 0
        self.dropped = False
        self.features = []

    def askForStatus(self):
        self.ask_count += 1

    def displayMessage(
        self,
        message,
        duration=(constants.OSD_DURATION * 1000),
        OSDType=constants.OSD_NOTIFICATION,
        mood=constants.MESSAGE_NEUTRAL,
    ):
        self.displayed_messages.append((message, duration, OSDType, mood))

    def displayChatMessage(self, username, message):
        self.displayed_messages.append(
            (f"<{username}> {message}", None, constants.OSD_CHAT, None)
        )

    def drop(self):
        self.dropped = True

    def setPaused(self, value):
        self.paused = value

    def setFeatures(self, featureList):
        self.features = featureList

    def setPosition(self, value):
        self.position = value

    def setSpeed(self, value):
        self.speed = value

    def openFile(self, filePath, resetPosition=False):
        self.opened_files.append((filePath, resetPosition))


def make_client_config(**overrides):
    """Return a minimal valid configuration dict matching ConfigurationGetter defaults."""
    config = {
        "host": "127.0.0.1",
        "port": constants.DEFAULT_PORT,
        "name": "alice",
        "debug": False,
        "forceGuiPrompt": False,
        "noGui": True,
        "noStore": True,
        "room": "testroom",
        "roomList": [],
        "password": None,
        "playerPath": None,
        "perPlayerArguments": None,
        "mediaSearchDirectories": None,
        "sharedPlaylistEnabled": True,
        "loopAtEndOfPlaylist": False,
        "loopSingleFiles": False,
        "onlySwitchToTrustedDomains": True,
        "autosaveJoinsToList": True,
        "trustedDomains": list(constants.DEFAULT_TRUSTED_DOMAINS),
        "file": None,
        "playerArgs": [],
        "playerClass": None,
        "slowdownThreshold": constants.DEFAULT_SLOWDOWN_KICKIN_THRESHOLD,
        "rewindThreshold": constants.DEFAULT_REWIND_THRESHOLD,
        "fastforwardThreshold": constants.DEFAULT_FASTFORWARD_THRESHOLD,
        "rewindOnDesync": True,
        "slowOnDesync": True,
        "fastforwardOnDesync": True,
        "dontSlowDownWithMe": False,
        "folderSearchFirstFileTimeout": constants.FOLDER_SEARCH_FIRST_FILE_TIMEOUT,
        "folderSearchTimeout": constants.FOLDER_SEARCH_TIMEOUT,
        "folderSearchDoubleCheckInterval": constants.FOLDER_SEARCH_DOUBLE_CHECK_INTERVAL,
        "folderSearchWarningThreshold": constants.FOLDER_SEARCH_WARNING_THRESHOLD,
        "filenamePrivacyMode": constants.PRIVACY_SENDRAW_MODE,
        "filesizePrivacyMode": constants.PRIVACY_SENDRAW_MODE,
        "pauseOnLeave": False,
        "readyAtStart": False,
        "unpauseAction": constants.UNPAUSE_IFOTHERSREADY_MODE,
        "autoplayInitialState": None,
        "autoplayMinUsers": -1,
        "autoplayRequireSameFilenames": True,
        "clearGUIData": False,
        "language": "en",
        "checkForUpdatesAutomatically": None,
        "lastCheckedForUpdates": "",
        "resetConfig": False,
        "watchedSubfolder": "Watched",
        "watchedSubfolderAutocreate": False,
        "watchedAutoMove": False,
        "watchedHistoryEnabled": False,
        "autoRemoveWatchedFromPlaylist": False,
        "configDir": "",
        "showOSD": True,
        "showOSDWarnings": True,
        "showSlowdownOSD": True,
        "showDifferentRoomOSD": False,
        "showSameRoomOSD": True,
        "showNonControllerOSD": False,
        "showContactInfo": True,
        "showDurationNotification": True,
        "showPlaylistSkipWarnings": True,
        "showPlaylistOrderWarnings": True,
        "publicServers": [],
        "loadPlaylistFromFile": None,
        "loadedRelativePaths": [],
    }
    config.update(overrides)
    return config


@pytest.fixture
def fake_ui():
    return FakeUI()


@pytest.fixture
def fake_player():
    return FakePlayer()
