import json
import sys
import threading
from typing import Any

from syncplay import constants
from syncplay.players import getAvailablePlayers


PLAYER_DISPLAY_NAMES = {
    "MPCHCAPIPlayer": "MPC-HC",
    "MpcBePlayer": "MPC-BE",
    "MpvPlayer": "mpv",
    "MpvnetPlayer": "mpv.net",
    "MementoPlayer": "Memento",
    "VlcPlayer": "VLC",
    "MplayerPlayer": "MPlayer",
    "IinaPlayer": "IINA",
}

ALLOWED_CONFIG_KEYS = {
    "host",
    "port",
    "name",
    "room",
    "password",
    "playerPath",
    "sharedPlaylistEnabled",
    "pauseOnLeave",
    "unpauseAction",
    "slowOnDesync",
    "rewindOnDesync",
    "chatInputEnabled",
    "showOSD",
    "filenamePrivacyMode",
    "filesizePrivacyMode",
}


def _ensure_utf8_stream(stream):
    reconfigure = getattr(stream, "reconfigure", None)
    if callable(reconfigure):
        try:
            reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    return stream


def _serialize_user_file(file_info: Any) -> tuple[str | None, float | None]:
    if not file_info:
        return None, None
    if isinstance(file_info, dict):
        return file_info.get("name"), file_info.get("duration")
    return getattr(file_info, "name", None), getattr(file_info, "duration", None)


class JsonBridgeUI(threading.Thread):
    """Headless stdio JSON-RPC UI bridge for native frontends (macOS SwiftUI, Windows WinUI 3)."""

    def __init__(self, stdin=None, stdout=None):
        super().__init__(daemon=True)
        self._stdin = stdin if stdin is not None else _ensure_utf8_stream(sys.stdin)
        self._stdout = stdout if stdout is not None else _ensure_utf8_stream(sys.stdout)
        self._write_lock = threading.Lock()
        self._syncplayClient = None
        self._running = True
        self.uiMode = constants.GRAPHICAL_UI_MODE

    def addClient(self, client):
        self._syncplayClient = client
        self._emit_initial_state()

    def _emit(self, event_type: str, payload: dict[str, Any] | None = None):
        msg = {"type": event_type, "payload": payload or {}}
        line = json.dumps(msg, ensure_ascii=False)
        with self._write_lock:
            self._stdout.write(line + "\n")
            self._stdout.flush()

    def _emit_initial_state(self):
        client = self._syncplayClient
        if not client:
            return
        config = client.getConfig() if hasattr(client, "getConfig") else {}
        self._emit("connection_state", {"connected": True, "status": "Connected"})
        self._emit("config_updated", {"config": self._serialize_config(config)})
        self._emit("players_listed", {"players": self._discover_players()})
        self._emit(
            "public_servers_listed",
            {
                "servers": [
                    "syncplay.pl:8995",
                    "syncplay.pl:8996",
                    "syncplay.pl:8997",
                    "syncplay.pl:8998",
                    "syncplay.pl:8999",
                ]
            },
        )

    @staticmethod
    def _serialize_config(config: dict[str, Any]) -> dict[str, Any]:
        safe = {}
        for k, v in (config or {}).items():
            if isinstance(v, (str, int, float, bool, list, dict)) or v is None:
                safe[k] = v
        return safe

    @staticmethod
    def _discover_players() -> list[dict[str, str]]:
        players = []
        try:
            for player_cls in getAvailablePlayers():
                cls_name = player_cls.__name__
                if cls_name == "DummyPlayer":
                    continue
                if cls_name == "IinaPlayer" and sys.platform != "darwin":
                    continue
                name = getattr(
                    player_cls,
                    "DISPLAY_NAME",
                    PLAYER_DISPLAY_NAMES.get(cls_name, cls_name),
                )
                for path in player_cls.getDefaultPlayerPathsList():
                    if player_cls.isValidPlayerPath(path):
                        players.append({"name": name, "path": path})
                        break
        except Exception:
            pass
        return players

    @staticmethod
    def _serialize_user(user: Any, fallback_room: str = "") -> dict[str, Any]:
        file_name, duration = _serialize_user_file(getattr(user, "file", None))
        is_ready = getattr(user, "isReady", lambda: False)()
        is_controller = getattr(user, "isController", lambda: False)()
        return {
            "username": getattr(user, "username", "") or "",
            "room": getattr(user, "room", "") or fallback_room,
            "ready": bool(is_ready),
            "isController": bool(is_controller),
            "file": file_name,
            "duration": duration,
        }

    # --- UiManager interface ---

    def showMessage(self, message, noPlayer=False, noTimestamp=False, isMotd=False):
        self._emit(
            "message",
            {
                "text": str(message),
                "isMotd": bool(isMotd),
            },
        )

    def showErrorMessage(self, message, criticalerror=False):
        self._emit(
            "error",
            {
                "text": str(message),
                "critical": bool(criticalerror),
            },
        )

    def showDebugMessage(self, message):
        self._emit("debug", {"text": str(message)})

    def updateRoomName(self, room=""):
        self._emit("room_updated", {"room": room})

    def addRoomToList(self, room):
        pass

    def showUserList(self, currentUser, rooms):
        users = []
        rooms_payload: dict[str, list[dict[str, Any]]] = {}
        for room_name, room_users in (rooms or {}).items():
            serialized = [
                self._serialize_user(user, fallback_room=room_name)
                for user in room_users
            ]
            rooms_payload[room_name] = serialized
            users.extend(serialized)
        self._emit("userlist_updated", {"users": users, "rooms": rooms_payload})

    def updateUserlist(self, userlist):
        users = [self._serialize_user(user) for user in (userlist or [])]
        self._emit("userlist_updated", {"users": users})

    def userListChange(self):
        client = self._syncplayClient
        if client and hasattr(client, "showUserList"):
            client.showUserList(altUI=self)

    def markEndOfUserlist(self):
        pass

    def setControllerStatus(self, username, isController):
        self._emit(
            "controller_updated",
            {
                "username": str(username),
                "isController": bool(isController),
            },
        )

    def addFileToPlaylist(self, newPlaylistItem):
        client = self._syncplayClient
        if client and getattr(client, "playlist", None):
            client.playlist.addToPlaylist(newPlaylistItem)

    def setPlaylist(self, newPlaylist, newIndexFilename=None):
        self._emit(
            "playlist_updated",
            {
                "items": list(newPlaylist or []),
                "current": newIndexFilename,
            },
        )

    def setPlaylistIndexFilename(self, filename):
        self._emit("playlist_index_updated", {"current": filename})

    def fileSwitchFoundFiles(self):
        pass

    def setFeatures(self, featureList):
        self._emit("features_updated", {"features": dict(featureList or {})})

    def setSSLMode(self, sslMode, sslInformation=""):
        self._emit(
            "ssl_updated",
            {
                "enabled": bool(sslMode),
                "info": str(sslInformation or ""),
            },
        )

    def updateAutoPlayState(self, newState):
        self._emit("autoplay_updated", {"state": newState})

    def promptFor(self, prompt=">"):
        return ""

    def executeCommand(self, command):
        pass

    def drop(self):
        self._emit("connection_state", {"connected": False, "status": "Offline"})

    # --- Command dispatch ---

    def _handle_undo_seek(self, client):
        if hasattr(client, "undoSeek"):
            client.undoSeek()
            return
        if (
            hasattr(client, "getPlayerPosition")
            and hasattr(client, "setPosition")
            and hasattr(client, "playerPositionBeforeLastSeek")
        ):
            tmp_pos = client.getPlayerPosition()
            client.setPosition(client.playerPositionBeforeLastSeek)
            client.playerPositionBeforeLastSeek = tmp_pos

    def _handle_save_config(self, client, updates: dict[str, Any]):
        if not isinstance(updates, dict):
            return
        config = client.getConfig() if hasattr(client, "getConfig") else {}
        filtered = {k: v for k, v in updates.items() if k in ALLOWED_CONFIG_KEYS}
        if not filtered:
            return
        try:
            from syncplay.ui.ConfigurationGetter import ConfigurationGetter

            getter = ConfigurationGetter()
            for key, value in filtered.items():
                if isinstance(config, dict):
                    config[key] = value
                getter.setConfigOption(key, value)
        except Exception as exc:
            self._emit(
                "error",
                {"text": f"Failed to save configuration: {exc}", "critical": False},
            )
            return
        self._emit("config_updated", {"config": self._serialize_config(config)})

    def _get_reactor(self):
        from twisted.internet import reactor

        return reactor

    def handleCommand(self, raw_line: str):
        raw_line = raw_line.strip()
        if not raw_line:
            return
        try:
            cmd = json.loads(raw_line)
        except json.JSONDecodeError as exc:
            self._emit(
                "error", {"text": f"Invalid JSON command: {exc}", "critical": False}
            )
            return

        action = cmd.get("action")
        payload = cmd.get("payload") or {}

        if action == "ping":
            self._emit("pong", {})
            return
        if action == "list_players":
            self._emit("players_listed", {"players": self._discover_players()})
            return

        client = self._syncplayClient
        if not client:
            self._emit("error", {"text": "Client not attached", "critical": False})
            return

        reactor = self._get_reactor()

        if action == "send_chat":
            text = str(payload.get("text", ""))
            if text:
                reactor.callFromThread(client.sendChat, text)
        elif action == "set_ready":
            ready = bool(payload.get("ready", False))
            if hasattr(client, "changeReadyState"):
                reactor.callFromThread(client.changeReadyState, ready, True)
            elif hasattr(client, "setReady"):
                reactor.callFromThread(client.setReady, ready, True)
        elif action == "set_room":
            room = str(payload.get("room", "")).strip()
            if room:

                def _join_room():
                    client.setRoom(room, True)
                    self.updateRoomName(room)
                    if hasattr(client, "sendRoom"):
                        client.sendRoom()

                reactor.callFromThread(_join_room)
        elif action == "open_file":
            path = str(payload.get("path", ""))
            if path:
                if hasattr(client, "openFile"):
                    reactor.callFromThread(client.openFile, path, False, True)
                elif getattr(client, "_player", None):
                    reactor.callFromThread(client._player.openFile, path)
        elif action == "open_url":
            url = str(payload.get("url", ""))
            if url:
                if hasattr(client, "openFile"):
                    reactor.callFromThread(client.openFile, url, False, True)
                elif getattr(client, "_player", None):
                    reactor.callFromThread(client._player.openFile, url)
        elif action == "play":
            if hasattr(client, "setPaused"):
                reactor.callFromThread(client.setPaused, False)
            elif getattr(client, "_player", None):
                reactor.callFromThread(client._player.setPaused, False)
        elif action == "pause":
            if hasattr(client, "setPaused"):
                reactor.callFromThread(client.setPaused, True)
            elif getattr(client, "_player", None):
                reactor.callFromThread(client._player.setPaused, True)
        elif action == "seek":
            try:
                pos = float(payload.get("seconds", 0.0))
            except (TypeError, ValueError):
                return
            if hasattr(client, "setPosition"):
                reactor.callFromThread(client.setPosition, pos)
            elif getattr(client, "_player", None):
                reactor.callFromThread(client._player.setPosition, pos)
        elif action == "undo_seek":
            reactor.callFromThread(self._handle_undo_seek, client)
        elif action == "playlist_add":
            path = str(payload.get("path", ""))
            if path and getattr(client, "playlist", None):
                reactor.callFromThread(client.playlist.addToPlaylist, path)
        elif action == "playlist_remove":
            index = payload.get("index")
            playlist = getattr(client, "playlist", None)
            if isinstance(index, int) and playlist:
                if hasattr(playlist, "deleteAtIndex"):
                    reactor.callFromThread(playlist.deleteAtIndex, index)
                elif hasattr(playlist, "removeFromPlaylist"):
                    reactor.callFromThread(playlist.removeFromPlaylist, index)
        elif action == "playlist_select":
            index = payload.get("index")
            if isinstance(index, int) and getattr(client, "playlist", None):
                reactor.callFromThread(client.playlist.changeToPlaylistIndex, index)
        elif action == "playlist_shuffle":
            entire = bool(payload.get("entire", False))
            if getattr(client, "playlist", None):
                fn = (
                    client.playlist.shuffleEntirePlaylist
                    if entire
                    else client.playlist.shuffleRemainingPlaylist
                )
                reactor.callFromThread(fn)
        elif action == "playlist_undo":
            if getattr(client, "playlist", None):
                reactor.callFromThread(client.playlist.undoPlaylistChange)
        elif action == "get_config":
            config = client.getConfig() if hasattr(client, "getConfig") else {}
            self._emit("config_updated", {"config": self._serialize_config(config)})
        elif action == "save_config":
            updates = payload.get("config") or {}
            reactor.callFromThread(self._handle_save_config, client, updates)
        elif action == "reconnect":
            if hasattr(client, "manualReconnect"):
                reactor.callFromThread(client.manualReconnect)
        elif action == "disconnect":
            reactor.callFromThread(client.stop, False)

    def run(self):
        while self._running:
            line = self._stdin.readline()
            if not line:
                break
            self.handleCommand(line)

    def stop(self):
        self._running = False
