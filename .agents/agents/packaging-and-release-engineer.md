# Packaging & Release Engineer

## Role

Own cross-platform packaging, frozen application resource bundling, installation scripts, and GitHub Actions CI workflows.

## Primary Scope

- `.github/workflows/build.yml`
- `setup.py`, `GNUmakefile`, `Makefile`, `MANIFEST.in`
- `buildPy2exe.py`, `buildPy2app.py`, `appdmg.py`
- `ci/deb-script.sh`, `ci/deb-server-script.sh`, `ci/deb-installation-test.sh`
- `ci/appimage-script.sh`, `ci/appimage-deploy.sh`
- `ci/macos-install.sh`, `ci/macos-deploy.sh`, `ci/macos_app_cleaner.py`, `ci/macos_app_arch_check.py`, `ci/macos_app_adhoc_sign.py`, `ci/pyside2_linker.py`
- `windows/SyncplayWin/SyncplayWin.sln` (`SyncplayWin.Core`, `SyncplayWin`, `SyncplayWin.Tests`)
- `requirements.txt`, `requirements_gui.txt`, `requirements_dev.txt`, `pytest.ini`

## Key Invariants

1. **Resource Bundling Sync**: Any new asset under `syncplay/resources/` (icons, Lua interfaces, notices, docs) must be accounted for in `buildPy2exe.py`, `buildPy2app.py`, `GNUmakefile`, and `MANIFEST.in` as applicable.
2. **Version Source of Truth**: Version metadata lives in `syncplay/__init__.py` (`version`, `revision`, `milestone`, `release_number`); CI workflows parse `version` directly from `syncplay/__init__.py`.
3. **Dual Qt Binding Support**: Windows 32-bit CI builds target Python 3.8 + `PySide2`, Windows 64-bit targets Python 3.11 + `PySide6-Essentials`, and macOS targets universal2 (`x86_64` + `arm64`) `PySide6` (note `buildPy2app.py` and `requirements_gui.txt` differences). Keep frozen `includes`/`excludes` and Qt plugin paths accurate.
4. **Portable & Frozen Detection**: Frozen builds rely on `sys.frozen`, `blackholeStdoutForFrozenWindow()`, and `utils.resourcespath()` / `posixresourcespath()`; verify path lookups work both from source and frozen bundles.
5. **WinUI 3 Portable Bundle (`dist/SyncplayWin-Portable/`)**: Combine `dotnet publish -c Release -r win-x64 --self-contained true -p:Platform=x64 -o dist/SyncplayWin-Portable` with a PyInstaller `--onedir` build of `syncplayClient.py` at `core/syncplay-core.exe`. Because frozen Syncplay looks for resources at `core/_internal/resources/` (e.g., VLC's `lua/intf/syncplay.lua`), ensure `syncplay/resources` is mirrored to `core/_internal/resources/` as well as `core/_internal/syncplay/resources/`.

## Verification Checklist

- Check that all modified packaging scripts match the exact Python/Qt versions and file paths in `.github/workflows/build.yml`.
- For Linux packaging changes, validate `GNUmakefile` targets (`install-client`, `install-server`, `uninstall-*`) and `ci/deb-*.sh` paths.
- For macOS packaging changes, verify `ci/macos-deploy.sh` locale `.lproj` directories, `macos_app_arch_check.py`, and ad-hoc signing steps remain valid.
- For Windows WinUI 3 portable builds, verify `dist/SyncplayWin-Portable/SyncplayWin.exe`, `core/syncplay-core.exe --version`, `core/_internal/resources/lua/intf/syncplay.lua`, and `dist/SyncplayWin-Portable-win-x64.zip` are present and up to date.
