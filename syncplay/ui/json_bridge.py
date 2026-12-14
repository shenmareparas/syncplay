import json
import sys
import threading
from typing import Any

from syncplay import constants, utils
from syncplay.players.playerFactory import PlayerFactory


class JsonBridgeUI(threading.Thread):
    """Headless stdio JSON-RPC UI bridge for native frontends (e.g., SwiftUI on macOS)."""

    def __init__(self, stdin=None, stdout=None):
        super().__init__(daemon=True)
        self._stdin = stdin or sys.stdin
        self._stdout = stdout or sys.stdout
        self._write_lock = threading.Lock()
        self._syncplayClient = None
        self._running = True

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
        self._emit("config_updated", {"config": self._serialize_config(config)})
        self._emit("players_listed", {"players": self._discover_players()})
        self._emit("public_servers_listed", {"servers": [
            "syncplay.pl:8995",
            "syncplay.pl:8996",
            "syncplay.pl:8997",
            "syncplay.pl:8998",
            "syncplay.pl:8999",
        ]})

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
            factory = PlayerFactory()
            for player_cls in factory.getAvailablePlayers():
                name = getattr(player_cls, "DISPLAY_NAME", player_cls.__name__)
                for path in player_cls.getDefaultPlayerPathsList():
                    if player_cls.isValidPlayerPath(path):
                        players.append({"name": name, "path": path})
                        break
        except Exception:
            pass
        return players

    def showMessage(self, message, noPlayer=False, noTimestamp=False, isMotd=False):
        self._emit("message", {
            "text": str(message),
            "isMotd": bool(isMotd),
        })

    def showErrorMessage(self, message, criticalerror=False):
        self._emit("error", {
            "text": str(message),
            "critical": bool(criticalerror),
        })

    def showDebugMessage(self, message):
        self._emit("debug", {"text": str(message)})

    def updateRoomName(self, room=""):
        self._emit("room_updated", {"room": room})

    def updateUserlist(self, userlist):
        users = []
        if userlist:
            for user in userlist:
                file_info = getattr(user, "file", None)
                users.append({
                    "username": getattr(user, "username", ""),
                    "room": getattr(user, "room", ""),
                    "ready": bool(getattr(user, "isReady", lambda: False)()),
                    "isController": bool(getattr(user, "isController", lambda: False)()),
                    "file": getattr(file_info, "name", None) if file_info else None,
                    "duration": getattr(file_info, "duration", None) if file_info else None,
                })
        self._emit("userlist_updated", {"users": users})

    def setPlaylist(self, newPlaylist, newIndexFilename=None):
        self._emit("playlist_updated", {
            "items": list(newPlaylist or []),
            "current": newIndexFilename,
        })

    def setPlaylistIndexFilename(self, filename):
        self._emit("playlist_index_updated", {"current": filename})

    def handleCommand(self, raw_line: str):
        raw_line = raw_line.strip()
        if not raw_line:
            return
        try:
            cmd = json.loads(raw_line)
        except json.JSONDecodeError as exc:
            self._emit("error", {"text": f"Invalid JSON command: {exc}", "critical": False})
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

        from twisted.internet import reactor

        if action == "send_chat":
            text = str(payload.get("text", ""))
            if text:
                reactor.callFromThread(client.sendChat, text)
        elif action == "set_ready":
            ready = bool(payload.get("ready", False))
            reactor.callFromThread(client.setReady, ready, True)
        elif action == "set_room":
            room = str(payload.get("room", ""))
            if room:
                reactor.callFromThread(client.setRoom, room, True)
        elif action == "open_file":
            path = str(payload.get("path", ""))
            if path and getattr(client, "_player", None):
                reactor.callFromThread(client._player.openFile, path)
        elif action == "open_url":
            url = str(payload.get("url", ""))
            if url and getattr(client, "_player", None):
                reactor.callFromThread(client._player.openFile, url)
        elif action == "play":
            if getattr(client, "_player", None):
                reactor.callFromThread(client._player.setPaused, False)
        elif action == "pause":
            if getattr(client, "_player", None):
                reactor.callFromThread(client._player.setPaused, True)
        elif action == "seek":
            pos = float(payload.get("seconds", 0.0))
            if getattr(client, "_player", None):
                reactor.callFromThread(client._player.setPosition, pos)
        elif action == "undo_seek":
            if hasattr(client, "undoSeek"):
                reactor.callFromThread(client.undoSeek)
        elif action == "playlist_add":
            path = str(payload.get("path", ""))
            if path and getattr(client, "playlist", None):
                reactor.callFromThread(client.playlist.addToPlaylist, path)
        elif action == "playlist_remove":
            index = payload.get("index")
            if isinstance(index, int) and getattr(client, "playlist", None):
                reactor.callFromThread(client.playlist.removeFromPlaylist, index)
        elif action == "playlist_select":
            index = payload.get("index")
            if isinstance(index, int) and getattr(client, "playlist", None):
                reactor.callFromThread(client.playlist.changeToPlaylistIndex, index)
        elif action == "playlist_shuffle":
            entire = bool(payload.get("entire", False))
            if getattr(client, "playlist", None):
                fn = client.playlist.shuffleEntirePlaylist if entire else client.playlist.shuffleRemainingPlaylist
                reactor.callFromThread(fn)
        elif action == "playlist_undo":
            if getattr(client, "playlist", None):
                reactor.callFromThread(client.playlist.undoPlaylistChange)
        elif action == "get_config":
            config = client.getConfig() if hasattr(client, "getConfig") else {}
            self._emit("config_updated", {"config": self._serialize_config(config)})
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
