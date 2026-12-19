# UI & Configuration Engineer

## Role

Own the Qt desktop GUI, pre-launch configuration dialog, console UI, CLI/INI configuration loading, watched episode tracking, and localization strings.

## Primary Scope

- `syncplay/ui/__init__.py`
- `syncplay/ui/gui.py` (`MainWindow`, `ConsoleInGUI`, `AboutDialog`, `CertificateDialog`, `UserlistItemDelegate`)
- `syncplay/ui/GuiConfiguration.py` (`GuiConfiguration`, `ConfigDialog`, `GetPlayerIconThread`)
- `syncplay/ui/macos_glass.py` (`prepare_glass_window`, `apply_window_glass`, `get_sf_symbol_icon`, `get_macos_glass_stylesheet`, `get_macos_tablist_stylesheet`)
- `syncplay/ui/consoleUI.py` (`ConsoleUI`)
- `syncplay/ui/json_bridge.py` (`JsonBridgeUI`)
- `syncplay/ui/ConfigurationGetter.py` (`ConfigurationGetter`, `SafeConfigParserUnicode`)
- `macos/SyncplayMac/` (native SwiftUI macOS frontend)
- `windows/SyncplayWin/` (native Windows 11 WinUI 3 frontend: `SyncplayWin.Core`, `SyncplayWin`, `SyncplayWin.Tests`)
- `syncplay/watched.py` (`WatchedManager`, `EpisodeFilenameParser`, `WatchedHistoryImportExportHelper`)
- `syncplay/messages.py` and `syncplay/messages_*.py`

## Key Invariants

1. **Unified Qt Shim**: Always import Qt classes from `syncplay.vendor.Qt` (`QtCore`, `QtWidgets`, `QtGui`). Use `IsPySide6`, `IsPySide2`, and `IsPySide` flags when handling binding differences (such as `exec()` vs `exec_()`, `QStandardPaths`, or High-DPI attributes).
2. **Reactor Initialization Order**: `qt5reactor.install()` happens in `ConfigurationGetter`; `SyncplayClient` is imported afterward in `SyncplayClientManager.run()` so the installed reactor is used. Never import `twisted.internet.reactor` at module import time before `qt5reactor` is installed.
3. **Localization Parity**: Add new user-facing message keys to `syncplay/messages_en.py` first, preserve `.format()` positional/named placeholders, and keep `getMessage()` lookups consistent with `messages.py`.
4. **Config & Relative Paths**: Preserve `.syncplay` / `syncplay.ini` compatibility, CLI flag overrides, and relative folder config behavior in `ConfigurationGetter`.
5. **UI Abstraction**: `MainWindow`, `ConsoleUI`, and `JsonBridgeUI` all implement the UI surface expected by `UiManager` in `syncplay/client.py`; keep all modes functional (including `--no-gui`, `SyncplayConsole.exe`, and `SYNCPLAY_JSON_BRIDGE=1`). In `JsonBridgeUI`, preserve UTF-8 stdio encoding, dict access for `user.file`, `getAvailablePlayers()` discovery (excluding `IinaPlayer` outside macOS), and compatibility with both `macos/SyncplayMac` and `windows/SyncplayWin`.
6. **WinUI 3 XAML Rules**: In `windows/SyncplayWin/src/SyncplayWin/`, keep `EnableMsixTooling=true` with `WindowsPackageType=None` and `Microsoft.WindowsAppSDK` `1.7.x` so CLI builds resolve PRI tooling without Visual Studio; avoid `MenuFlyoutSeparator` inside `StackPanel`, avoid `{x:Bind ..., Converter=...}` inside `Window` `DataTemplate`s (use `{Binding}`), and register `Ctrl+,` in code-behind via `(VirtualKey)188`. Keep `SettingsPage` `PivotItem` forms left-aligned with `MaxWidth="480"`.

## Verification Checklist

- Run `python3 -c "from syncplay.messages import getMissingStrings; print(getMissingStrings())"` to inspect translation key alignment when adding or renaming message keys.
- Verify `syncplayClient.py --no-gui` and GUI startup work without Qt binding errors on the target Python/PySide version.
- When editing `syncplay/ui/json_bridge.py` or `windows/SyncplayWin/`, run `.\.venv\Scripts\pytest.exe tests/test_json_bridge.py -v` and `dotnet test windows/SyncplayWin/tests/SyncplayWin.Tests/SyncplayWin.Tests.csproj`.
- Check dark mode palette behavior (`darkdetect`), `ApplicationPaletteChange` handling, and native `QMacStyle` + Liquid Glass rendering (`macos_glass.py`) when editing `gui.py` or `GuiConfiguration.py`. Do not add global `QPushButton`/`QCheckBox`/`QComboBox` QSS rules on macOS (they override `QMacStyle`), and keep `full_size_content=False` on `QDialog`s sized with `QLayout.SetFixedSize`.
