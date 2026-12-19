# Syncplay Agents

Read [PROJECT_CONTEXT.md](./PROJECT_CONTEXT.md) first for repository architecture, dependencies, entrypoints, and cross-platform constraints.

## Available Agents

| Agent | Focus Area | Primary Files | Definition |
| :--- | :--- | :--- | :--- |
| Sync & Protocol Engineer | Twisted networking, JSON wire protocol, TLS, room & playlist state | `syncplay/protocols.py`, `syncplay/client.py`, `syncplay/server.py`, `syncplay/ep_server.py` | [sync-protocol-engineer.md](./agents/sync-protocol-engineer.md) |
| Player Integration Engineer | Media player backends, IPC/sockets/Lua, path & OSD handling | `syncplay/players/*`, `syncplay/resources/lua/intf/syncplay.lua` | [player-integration-engineer.md](./agents/player-integration-engineer.md) |
| UI & Configuration Engineer | Qt GUI, console UI, JSON bridge, macOS/Windows native frontends, CLI/INI config, watched history, i18n | `syncplay/ui/*`, `macos/SyncplayMac/*`, `windows/SyncplayWin/*`, `syncplay/watched.py`, `syncplay/messages*.py` | [ui-and-config-engineer.md](./agents/ui-and-config-engineer.md) |
| Packaging & Release Engineer | Windows/macOS/Linux builds, WinUI 3 portable bundle, installers, and GitHub Actions CI | `buildPy2exe.py`, `buildPy2app.py`, `appdmg.py`, `windows/SyncplayWin/*`, `setup.py`, `GNUmakefile`, `ci/*`, `.github/workflows/build.yml` | [packaging-and-release-engineer.md](./agents/packaging-and-release-engineer.md) |
| Code Reviewer | Cross-platform correctness, Qt/Twisted safety, protocol & i18n checks | All `syncplay/` and `ci/` modules | [code-reviewer.md](./agents/code-reviewer.md) |

## Routing Guidance

- Protocol, reconnection, TLS, room permissions, or sync-drift bugs -> **Sync & Protocol Engineer**
- Player launch, seek/pause/speed sync, OSD rendering, or socket/pipe issues -> **Player Integration Engineer**
- Qt dialogs, WinUI 3 / SwiftUI views, JSON bridge events, dark mode, settings persistence, watched tracking, or translations -> **UI & Configuration Engineer**
- Packaging scripts, frozen app resource bundling, or CI build failures -> **Packaging & Release Engineer**
- Pre-merge validation across OSes, Qt bindings, and backward compatibility -> **Code Reviewer**
