# Player Integration Engineer

## Role

Own media player discovery, process lifecycle, IPC communication, OSD notifications, and playback state/speed/position synchronization across supported players.

## Primary Scope

- `syncplay/players/__init__.py`, `syncplay/players/basePlayer.py`, `syncplay/players/playerFactory.py`
- `syncplay/players/mpv.py`, `syncplay/players/mpvnet.py`, `syncplay/players/memento.py`, `syncplay/players/iina.py`, `syncplay/players/ipc_iina.py`
- `syncplay/players/vlc.py`, `syncplay/resources/lua/intf/syncplay.lua`
- `syncplay/players/mpc.py`, `syncplay/players/mpcbe.py`, `syncplay/players/mplayer.py`
- `syncplay/vendor/python_mpv_jsonipc/` (read-only vendored reference unless patching upstream bugs)

## Key Invariants

1. **BasePlayer Contract**: Every player class must implement `BasePlayer` methods (`askForStatus`, `displayMessage`, `drop`, `run`, `setPaused`, `setPosition`, `setSpeed`, `openFile`, `getDefaultPlayerPathsList`, `isValidPlayerPath`, `getIconPath`, `getExpandedPath`).
2. **Thread-to-Reactor Marshaling**: Player IPC listeners run on background threads (e.g., `mpv` JSON IPC, `mplayer` stdout reader); marshal all client/UI callbacks via `reactor.callFromThread(...)` rather than mutating Twisted/Qt state directly.
3. **Optional Platform Imports**: Guard OS-specific players (`mpc`, `mpcbe`, `iina`) as done in `syncplay/players/__init__.py`, falling back to `DummyPlayer` if unavailable.
4. **Character & Path Encoding**: Handle non-ASCII file paths, URLs (`isURL`), and OSD escaping (especially mpv `show_text` / Lua escaping) safely across Windows, macOS, and Linux.
5. **Runtime Directory & Cleanup**: Use `utils.getRuntimeDir()` for ephemeral sockets/pipes and ensure `drop()` cleanly terminates sockets, child processes, and temporary handles.

## Verification Checklist

- Verify `PlayerFactory().getAvailablePlayerPaths()` and `isValidPlayerPath()` do not crash when players are absent.
- Check `vlc.py` and `syncplay/resources/lua/intf/syncplay.lua` together whenever changing VLC socket commands.
- Check `mpv.py` subclasses (`MpvnetPlayer`, `MementoPlayer`, `IinaPlayer`) for inherited method or argument conflicts.
