import ctypes
import sys


_IS_DARWIN = sys.platform == "darwin"

_NS_WINDOW_STYLE_MASK_FULL_SIZE_CONTENT_VIEW = 1 << 15
_NS_WINDOW_BELOW = -1
_NS_VIEW_WIDTH_SIZABLE = 2
_NS_VIEW_HEIGHT_SIZABLE = 16
_NS_VISUAL_EFFECT_BLENDING_BEHIND_WINDOW = 0
_NS_VISUAL_EFFECT_MATERIAL_UNDER_WINDOW_BACKGROUND = 21
_NS_VISUAL_EFFECT_STATE_FOLLOWS_WINDOW_ACTIVE = 0

_objc = None
_appkit = None
_sel_cache = {}
_cls_cache = {}


class _NSRect(ctypes.Structure):
    _fields_ = [
        ("x", ctypes.c_double),
        ("y", ctypes.c_double),
        ("width", ctypes.c_double),
        ("height", ctypes.c_double),
    ]


def _ensure_runtime():
    global _objc, _appkit
    if not _IS_DARWIN:
        return False
    if _objc is not None and _appkit is not None:
        return True
    try:
        _objc = ctypes.CDLL("/usr/lib/libobjc.A.dylib")
        _appkit = ctypes.CDLL("/System/Library/Frameworks/AppKit.framework/AppKit")
        _objc.objc_getClass.restype = ctypes.c_void_p
        _objc.objc_getClass.argtypes = [ctypes.c_char_p]
        _objc.sel_registerName.restype = ctypes.c_void_p
        _objc.sel_registerName.argtypes = [ctypes.c_char_p]
        return True
    except OSError:
        _objc = None
        _appkit = None
        return False


def _get_class(name):
    if not _ensure_runtime():
        return None
    if name not in _cls_cache:
        _cls_cache[name] = _objc.objc_getClass(name)
    return _cls_cache[name]


def _sel(name):
    if name not in _sel_cache:
        _sel_cache[name] = _objc.sel_registerName(name)
    return _sel_cache[name]


def _msg_fn(restype, *argtypes):
    return ctypes.cast(
        _objc.objc_msgSend,
        ctypes.CFUNCTYPE(restype, ctypes.c_void_p, ctypes.c_void_p, *argtypes),
    )


def _send_ptr(target, selector_name):
    fn = _msg_fn(ctypes.c_void_p)
    return fn(target, _sel(selector_name))


def _send_ulong(target, selector_name):
    fn = _msg_fn(ctypes.c_ulong)
    return fn(target, _sel(selector_name))


def _send_set_bool(target, selector_name, value):
    fn = _msg_fn(None, ctypes.c_bool)
    fn(target, _sel(selector_name), bool(value))


def _send_set_long(target, selector_name, value):
    fn = _msg_fn(None, ctypes.c_long)
    fn(target, _sel(selector_name), int(value))


def _send_set_ulong(target, selector_name, value):
    fn = _msg_fn(None, ctypes.c_ulong)
    fn(target, _sel(selector_name), int(value))


def _send_set_double(target, selector_name, value):
    fn = _msg_fn(None, ctypes.c_double)
    fn(target, _sel(selector_name), float(value))


def _send_set_ptr(target, selector_name, ptr):
    fn = _msg_fn(None, ctypes.c_void_p)
    fn(target, _sel(selector_name), ptr)


def _init_with_frame(cls, frame):
    alloc_obj = _send_ptr(cls, b"alloc")
    if not alloc_obj:
        return None
    fn = _msg_fn(ctypes.c_void_p, _NSRect)
    return fn(alloc_obj, _sel(b"initWithFrame:"), frame)


def _add_subview_below(parent_view, child_view, relative_to):
    fn = _msg_fn(None, ctypes.c_void_p, ctypes.c_long, ctypes.c_void_p)
    fn(parent_view, _sel(b"addSubview:positioned:relativeTo:"), child_view, _NS_WINDOW_BELOW, relative_to)


def is_liquid_glass_supported():
    """Return True if running on macOS 26+ with NSGlassEffectView available."""
    if not _IS_DARWIN:
        return False
    return bool(_get_class(b"NSGlassEffectView"))


def prepare_glass_window(widget, full_size_content=True):
    """Prepare a Qt window or dialog for translucent macOS Liquid Glass backing."""
    if not _IS_DARWIN or widget is None:
        return False
    from syncplay.vendor.Qt import QtCore
    widget.setAttribute(QtCore.Qt.WA_TranslucentBackground, True)
    widget.setAttribute(QtCore.Qt.WA_NoSystemBackground, True)
    return True


def _create_glass_backdrop(frame, corner_radius, style, interactive):
    glass_cls = _get_class(b"NSGlassEffectView")
    if glass_cls:
        glass_view = _init_with_frame(glass_cls, frame)
        if not glass_view:
            return None
        _send_set_double(glass_view, b"setCornerRadius:", corner_radius)
        _send_set_long(glass_view, b"setStyle:", style)
        _send_set_bool(glass_view, b"setEffectIsInteractive:", interactive)
        _send_set_ulong(glass_view, b"setAutoresizingMask:", _NS_VIEW_WIDTH_SIZABLE | _NS_VIEW_HEIGHT_SIZABLE)
        return glass_view

    visual_cls = _get_class(b"NSVisualEffectView")
    if visual_cls:
        visual_view = _init_with_frame(visual_cls, frame)
        if not visual_view:
            return None
        _send_set_long(visual_view, b"setBlendingMode:", _NS_VISUAL_EFFECT_BLENDING_BEHIND_WINDOW)
        _send_set_long(visual_view, b"setMaterial:", _NS_VISUAL_EFFECT_MATERIAL_UNDER_WINDOW_BACKGROUND)
        _send_set_long(visual_view, b"setState:", _NS_VISUAL_EFFECT_STATE_FOLLOWS_WINDOW_ACTIVE)
        _send_set_ulong(visual_view, b"setAutoresizingMask:", _NS_VIEW_WIDTH_SIZABLE | _NS_VIEW_HEIGHT_SIZABLE)
        return visual_view

    return None


def apply_window_glass(widget, *, corner_radius=14.0, style=0, interactive=False, full_size_content=True):
    """Attach a native NSGlassEffectView (or NSVisualEffectView fallback) behind a Qt window."""
    if not _IS_DARWIN or widget is None:
        return False
    if getattr(widget, "_macos_glass_applied", False):
        return True
    if not _ensure_runtime():
        return False

    try:
        win_id = int(widget.winId())
    except Exception:
        return False
    if not win_id:
        return False

    ns_window = _send_ptr(win_id, b"window")
    if not ns_window:
        return False

    ns_color_cls = _get_class(b"NSColor")
    if ns_color_cls:
        clear_color = _send_ptr(ns_color_cls, b"clearColor")
        if clear_color:
            _send_set_ptr(ns_window, b"setBackgroundColor:", clear_color)
    _send_set_bool(ns_window, b"setOpaque:", False)
    _send_set_bool(ns_window, b"setTitlebarAppearsTransparent:", True)

    if full_size_content:
        current_mask = _send_ulong(ns_window, b"styleMask")
        _send_set_ulong(ns_window, b"setStyleMask:", current_mask | _NS_WINDOW_STYLE_MASK_FULL_SIZE_CONTENT_VIEW)

    content_view = _send_ptr(ns_window, b"contentView")
    if not content_view:
        return False

    frame = _NSRect(0.0, 0.0, float(max(widget.width(), 1)), float(max(widget.height(), 1)))
    backdrop_view = _create_glass_backdrop(frame, corner_radius, style, interactive)
    if not backdrop_view:
        return False

    container_cls = _get_class(b"NSGlassEffectContainerView")
    if container_cls and _get_class(b"NSGlassEffectView"):
        container = _init_with_frame(container_cls, frame)
        if container:
            _send_set_ulong(container, b"setAutoresizingMask:", _NS_VIEW_WIDTH_SIZABLE | _NS_VIEW_HEIGHT_SIZABLE)
            _send_set_ptr(container, b"setContentView:", backdrop_view)
            backdrop_view = container

    superview = _send_ptr(content_view, b"superview")
    target_parent = superview if superview else content_view
    relative_view = content_view if superview else None
    _add_subview_below(target_parent, backdrop_view, relative_view)

    widget._macos_glass_applied = True
    widget._macos_glass_view = backdrop_view
    return True


def get_sf_symbol_icon(symbol_name, is_dark=False):
    """Return a monochrome macOS SF Symbol QIcon tinted for Light/Dark mode, or empty QIcon off macOS."""
    if not _IS_DARWIN or not symbol_name or not _ensure_runtime():
        return None
    try:
        from syncplay.vendor.Qt import QtCore, QtGui
        ns_str_cls = _get_class(b"NSString")
        ns_img_cls = _get_class(b"NSImage")
        if not ns_str_cls or not ns_img_cls:
            return None

        fn_str = _msg_fn(ctypes.c_void_p, ctypes.c_char_p)
        ns_name = fn_str(ns_str_cls, _sel(b"stringWithUTF8String:"), symbol_name.encode("utf-8"))
        if not ns_name:
            return None

        fn_sym = _msg_fn(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)
        ns_img = fn_sym(ns_img_cls, _sel(b"imageWithSystemSymbolName:accessibilityDescription:"), ns_name, None)
        if not ns_img:
            return None

        tiff_data = _send_ptr(ns_img, b"TIFFRepresentation")
        if not tiff_data:
            return None
        length = _send_ulong(tiff_data, b"length")
        ptr = _send_ptr(tiff_data, b"bytes")
        if not length or not ptr:
            return None

        raw = ctypes.string_at(ptr, length)
        pixmap = QtGui.QPixmap()
        if not pixmap.loadFromData(raw, "TIFF"):
            return None

        tinted = QtGui.QPixmap(pixmap.size())
        tinted.fill(QtCore.Qt.transparent)
        painter = QtGui.QPainter(tinted)
        painter.drawPixmap(0, 0, pixmap)
        painter.setCompositionMode(QtGui.QPainter.CompositionMode_SourceIn)
        color = QtGui.QColor("#F5F7FA" if is_dark else "#16181D")
        painter.fillRect(tinted.rect(), color)
        painter.end()
        return QtGui.QIcon(tinted)
    except Exception:
        return None


def get_macos_glass_stylesheet(is_dark, is_dialog=False):
    """Return scoped Light/Dark QSS for macOS 27 inset grouped cards without overriding QMacStyle controls."""
    if is_dark:
        text_color = "#F5F7FA"
        title_color = "rgba(245, 247, 250, 0.78)"
        muted_text = "#B8C1CC"
        card_bg = "rgba(255, 255, 255, 0.06)"
        view_bg = "rgba(28, 30, 36, 0.42)"
        header_bg = "rgba(255, 255, 255, 0.07)"
        border_hairline = "rgba(255, 255, 255, 0.14)"
        selection_bg = "rgba(10, 132, 255, 0.40)"
        splitter_bg = "rgba(255, 255, 255, 0.12)"
    else:
        text_color = "#16181D"
        title_color = "rgba(22, 24, 29, 0.75)"
        muted_text = "#4F5663"
        card_bg = "rgba(255, 255, 255, 0.46)"
        view_bg = "rgba(255, 255, 255, 0.54)"
        header_bg = "rgba(255, 255, 255, 0.62)"
        border_hairline = "rgba(0, 0, 0, 0.09)"
        selection_bg = "rgba(0, 122, 255, 0.20)"
        splitter_bg = "rgba(0, 0, 0, 0.09)"

    return f"""
        QMainWindow, QDialog, QFrame {{
            background: transparent;
            color: {text_color};
        }}
        QToolBar {{
            background: transparent;
            border: none;
            spacing: 6px;
            padding: 4px 8px;
        }}
        QToolBar QToolButton {{
            background: transparent;
            border: none;
            border-radius: 8px;
            padding: 5px 10px;
            color: {text_color};
            font-weight: 500;
        }}
        QToolBar QToolButton:hover {{
            background-color: {card_bg};
        }}
        QToolBar QToolButton:checked {{
            background-color: {selection_bg};
        }}
        QGroupBox {{
            background-color: {card_bg};
            border: 1px solid {border_hairline};
            border-radius: 14px;
            margin-top: 22px;
            padding: 12px 14px 10px 14px;
            color: {text_color};
            font-weight: 600;
        }}
        QGroupBox::title {{
            subcontrol-origin: margin;
            subcontrol-position: top left;
            left: 4px;
            top: 2px;
            padding: 0 2px;
            color: {title_color};
            font-size: 12px;
            font-weight: 600;
        }}
        QTextBrowser, QTreeView, QListWidget, QPlainTextEdit {{
            background-color: {view_bg};
            border: 1px solid {border_hairline};
            border-radius: 12px;
            padding: 4px;
            color: {text_color};
            selection-background-color: {selection_bg};
        }}
        QHeaderView::section {{
            background-color: {header_bg};
            color: {muted_text};
            border: none;
            border-bottom: 1px solid {border_hairline};
            padding: 4px 6px;
        }}
        QSplitter::handle {{
            background-color: {splitter_bg};
            border-radius: 2px;
            margin: 2px;
        }}
    """


def get_macos_tablist_stylesheet(is_dark):
    """Return a translucent pill-selection stylesheet for ConfigDialog's tab sidebar on macOS."""
    if is_dark:
        item_hover = "rgba(255, 255, 255, 0.10)"
        item_selected = "rgba(255, 255, 255, 0.20)"
        text_color = "#F5F7FA"
    else:
        item_hover = "rgba(0, 0, 0, 0.06)"
        item_selected = "rgba(0, 122, 255, 0.18)"
        text_color = "#16181D"

    return f"""
        QListWidget {{
            background-color: transparent;
            border: none;
            outline: 0;
            padding: 4px;
        }}
        QListWidget::item {{
            color: {text_color};
            border-radius: 8px;
            padding: 7px 10px;
            margin: 2px 0px;
            min-height: 20px;
        }}
        QListWidget::item:selected {{
            background-color: {item_selected};
            color: {text_color};
            font-weight: 600;
        }}
        QListWidget::item:!selected:hover {{
            background-color: {item_hover};
        }}
    """
