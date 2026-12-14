from types import SimpleNamespace

from syncplay.ui import macos_glass


class TestMacOSGlassHelpers:
    def test_non_darwin_safe_noops(self, monkeypatch):
        monkeypatch.setattr(macos_glass, "_IS_DARWIN", False)
        dummy_widget = SimpleNamespace(winId=lambda: 123, width=lambda: 800, height=lambda: 600)

        assert macos_glass.is_liquid_glass_supported() is False
        assert macos_glass.prepare_glass_window(dummy_widget) is False
        assert macos_glass.apply_window_glass(dummy_widget) is False
        assert macos_glass.get_sf_symbol_icon("folder", is_dark=False) is None

    def test_liquid_glass_detection_uses_ns_glass_effect_view(self, monkeypatch):
        monkeypatch.setattr(macos_glass, "_IS_DARWIN", True)
        monkeypatch.setattr(macos_glass, "_get_class", lambda name: 0x1234 if name == b"NSGlassEffectView" else None)
        assert macos_glass.is_liquid_glass_supported() is True

        monkeypatch.setattr(macos_glass, "_get_class", lambda name: None)
        assert macos_glass.is_liquid_glass_supported() is False

    def test_stylesheets_preserve_native_qmacstyle_controls(self):
        dark_qss = macos_glass.get_macos_glass_stylesheet(is_dark=True)
        light_qss = macos_glass.get_macos_glass_stylesheet(is_dark=False)
        assert "QGroupBox" in dark_qss and "border-radius: 14px" in dark_qss
        assert "QGroupBox" in light_qss and "border-radius: 14px" in light_qss
        assert "QPushButton" not in dark_qss
        assert "QCheckBox" not in dark_qss
        assert "QComboBox" not in dark_qss
        assert dark_qss != light_qss

        dark_tab = macos_glass.get_macos_tablist_stylesheet(is_dark=True)
        light_tab = macos_glass.get_macos_tablist_stylesheet(is_dark=False)
        assert "QListWidget::item:selected" in dark_tab
        assert "QListWidget::item:selected" in light_tab
        assert dark_tab != light_tab
