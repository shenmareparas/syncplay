
<!-- markdownlint-disable MD033 MD041 -->
<p align="center">
  <img src="syncplay/resources/syncplay.png" alt="Syncplay Logo" width="64" />
</p>

<h1 align="center">Syncplay</h1>

<p align="center">
  Synchronize video playback across multiple instances of <strong>mpv</strong>, <strong>VLC</strong>, <strong>MPC-HC</strong>, <strong>MPC-BE</strong>, <strong>IINA</strong>, and <strong>mplayer2</strong> over the Internet.
</p>

<p align="center">
  <a href="https://syncplay.pl">Website</a> &middot;
  <a href="https://syncplay.pl/download/">Download</a> &middot;
  <a href="https://syncplay.pl/guide/">Documentation</a>
</p>
<!-- markdownlint-enable MD033 MD041 -->

---

## Overview

Syncplay synchronizes the playback position and play state of multiple media players so viewers can watch the same video together in real time. When someone pauses, unpauses, or seeks, the action is replicated across everyone connected to the same server and room.

> **Note:** Syncplay is not a file-sharing or video-streaming service. Each participant must have their own local copy of the media file.

## Features

- **Real-time playback sync:** Pause, unpause, seek, and speed changes stay in sync across all participants in a room.
- **Shared playlists:** Manage and advance through a shared queue of files.
- **In-app chat & OSD:** Built-in room chat and on-screen notifications inside your media player.
- **Self-hostable server:** Connect to public Syncplay servers or run your own (`syncplayServer.py`).
- **Cross-platform:** Supports Windows, macOS, and Linux, including a native Swift macOS client in `macos/SyncplayMac`.

## Supported Media Players

- **mpv** (and **IINA** via `iina-cli`)
- **VLC**
- **MPC-HC** / **MPC-BE**
- **mplayer2**

## Running from Source

### Python Client & Server

Syncplay requires Python 3.9+ and dependencies listed in `requirements.txt` and `requirements_gui.txt`.

```bash
# Install dependencies with uv
uv sync

# Run the GUI client
uv run python syncplayClient.py

# Run the server
uv run python syncplayServer.py
```

### Native macOS Client (Swift)

A native SwiftUI macOS client is available in `macos/SyncplayMac` (requires macOS 15+ and Swift 6.0+):

```bash
swift build --package-path macos/SyncplayMac -c release
```

## Building `.app` Bundles (macOS)

- **Python / Qt bundle (`py2app`):**

  ```bash
  uv run --with setuptools --with py2app python buildPy2app.py py2app
  ```

- **Swift bundle:** Build `SyncplayMac` in release mode and package `macos/SyncplayMac/.build/release/SyncplayMac` into `dist/Syncplay.app`.

## License

This project, the Syncplay released binaries, and all files included in this repository (unless stated otherwise in the file header) are licensed under the [Apache License, Version 2.0](https://www.apache.org/licenses/LICENSE-2.0.html). See [LICENSE](LICENSE) for details and [third-party-notices.txt](syncplay/resources/third-party-notices.txt) for third-party attributions.

## Authors

- **Uriziel** — Initial concept and core internals developer
- **Et0h** — GUI design and current lead developer
- **Tomasz Kowalczyk (Fluxid)** — Original SyncPlay code ([github.com/fluxid/syncplay](https://github.com/fluxid/syncplay))
- **Contributors** — See [syncplay.pl/about/development](http://syncplay.pl/about/development/)
