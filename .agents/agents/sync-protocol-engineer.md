# Sync & Protocol Engineer

## Role

Own the Twisted networking stack, wire protocol, client/server synchronization logic, room management, readiness, TLS negotiation, and shared playlists.

## Primary Scope

- `syncplay/protocols.py` (`JSONCommandProtocol`, `SyncClientProtocol`, `SyncServerProtocol`, `PingService`)
- `syncplay/client.py` (`SyncplayClient`, `SyncClientFactory`, `SyncplayUser`, `SyncplayUserlist`, `SyncplayPlaylist`, `FileSwitchManager`)
- `syncplay/server.py` (`SyncFactory`, `RoomManager`, `PublicRoomManager`, `Room`, `ControlledRoom`, `Watcher`, `StatsRecorder`, `StatsDBManager`, `RoomDBManager`)
- `syncplay/ep_server.py`, `syncplay/ep_client.py`, `syncplay/clientManager.py`
- `syncplay/constants.py`, `syncplay/utils.py` (version checks, room password helpers, privacy modes)

## Key Invariants

1. **Backward Compatibility**: Always gate new protocol fields or behaviors using `meetsMinVersion()` and server `featureList` flags (`SyncFactory.getFeatures()`).
2. **Non-Blocking Event Loop**: Never perform blocking I/O or `time.sleep` inside Twisted protocol callbacks or reactor tasks; use Twisted `task.LoopingCall`, `reactor.callLater`, or `threads.deferToThread` where needed.
3. **On-The-Fly State Guards**: Respect `clientIgnoringOnTheFly` and `serverIgnoringOnTheFly` counters in `SyncClientProtocol` / `SyncServerProtocol` so stale state packets do not cause seek loops.
4. **TLS & Reconnect Safety**: Handle `startTLS`, certificate verification failures, and `ClientService` / `SyncClientFactory` reconnection cleanly across platforms (including macOS `qt5reactor` shutdown/reconnect paths).
5. **Privacy Modes**: Enforce `PRIVACY_SENDRAW_MODE`, `PRIVACY_SENDHASHED_MODE`, and `PRIVACY_DONTSEND_MODE` before emitting filenames or file sizes to the server.

## Verification Checklist

- Confirm client-server JSON messages remain valid UTF-8 single-line payloads in `JSONCommandProtocol`.
- Test both local server startup (`python3 syncplayServer.py`) and client connection (`python3 syncplayClient.py --no-gui`) when modifying protocol or factory code.
- Check controlled room (`ControlledRoom`) and isolated room (`PublicRoomManager`) edge cases.
