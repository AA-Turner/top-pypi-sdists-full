"""Pure-FASM compiled Qt6 GUI toolkit core (shared by `PyQt6` and `PySide6`)."""

from __future__ import annotations

import os
from urllib.parse import urlparse

from _pyfasmc_native import (
    clipboard_get,
    clipboard_set,
    dlg_message_box,
    dlg_open_file,
    dlg_pick_folder,
    os_getenv,
    pg_active_hwnd,
    pg_key_down,
    pg_set_caption,
    pg_surf_free,
)
from matplotlib.figure import parse_hex_color
from pygame._core import (
    CHAR_EV,
    K_BACKSPACE,
    K_ESCAPE,
    K_LCTRL,
    K_RCTRL,
    K_RETURN,
    KEYDOWN,
    MOUSEBUTTONDOWN,
    MOUSEBUTTONUP,
    MOUSEMOTION,
    QUIT,
    VIDEORESIZE,
    Font,
    K_c,
    K_v,
    K_x,
    Rect,
    Surface,
    Window,
    chr_utf8,
    delay,
    get_ticks,
)


def _parse_int(raw: str, fallback: int) -> int:
    s: str = raw.strip()
    if len(s) == 0:
        return fallback
    neg: bool = False
    i: int = 0
    if s[0] == "-":
        neg = True
        i = 1
    val: int = 0
    while i < len(s):
        d: int = "0123456789".find(s[i])
        if d < 0:
            return fallback
        val = val * 10 + d
        i += 1
    return -val if neg else val


def _parse_qss_color(spec: str, fallback: tuple[int, int, int]) -> tuple[int, int, int]:
    s: str = spec.strip().lower()
    if len(s) == 0:
        return fallback
    if s[0] == "#":
        rgb: tuple[int, int, int] = parse_hex_color(s)
        return rgb
    if s == "white":
        return 255, 255, 255
    if s == "black":
        return 0, 0, 0
    if s == "red":
        return 220, 38, 38
    if s == "green":
        return 22, 163, 74
    if s == "blue":
        return 37, 99, 235
    if s == "gray" or s == "grey":
        return 100, 116, 139
    return fallback


class Qt:
    """Common Qt6 enum constants."""

    AlignLeft = 1
    AlignRight = 2
    AlignHCenter = 4
    AlignJustify = 8
    AlignTop = 32
    AlignBottom = 64
    AlignVCenter = 128
    AlignCenter = 132
    Horizontal = 1
    Vertical = 2
    NoFocus = 0
    PointingHandCursor = 13
    WindowModal = 1
    ApplicationModal = 2
    Key_Escape = 27
    Key_Return = 13
    Key_Tab = 9
    Key_Backspace = 8
    Key_Delete = 46
    Key_Left = 37
    Key_Up = 38
    Key_Right = 39
    Key_Down = 40
    Key_Space = 32
    Key_F = 70
    Key_M = 77
    Key_N = 78
    Key_P = 80
    Key_R = 82
    Key_T = 84
    Key_F11 = 122
    ControlModifier = 67108864
    Window = 1
    WindowStaysOnTopHint = 262144
    WindowCloseButtonHint = 134217728
    ScrollBarAsNeeded = 0
    ScrollBarAlwaysOff = 1
    transparent = 0
    KeepAspectRatio = 1
    KeepAspectRatioByExpanding = 2
    ArrowCursor = 0
    CrossCursor = 2
    OpenHandCursor = 17
    ClosedHandCursor = 18
    StrongFocus = 11
    CustomContextMenu = 3
    LeftButton = 1
    NoPen = 0
    NoBrush = 0
    SolidLine = 1
    DashLine = 2
    RoundCap = 32
    RoundJoin = 128
    UserRole = 256
    AscendingOrder = 0
    DescendingOrder = 1
    ElideMiddle = 2
    TextWordWrap = 4096
    SmoothTransformation = 1


class QSize:
    w: int
    h: int

    def __init__(self, w: int = 0, h: int = 0) -> None:
        self.w = w
        self.h = h

    def isValid(self) -> bool:
        return self.w > 0 and self.h > 0

    def width(self) -> int:
        return self.w

    def height(self) -> int:
        return self.h

    def scaled(self, target: QSize, aspect_mode: int = 1) -> QSize:
        tw: int = target.w
        th: int = target.h
        if self.w <= 0 or self.h <= 0 or tw <= 0 or th <= 0 or aspect_mode == 0:
            return QSize(tw, th)
        sw: float = float(tw) / float(self.w)
        sh: float = float(th) / float(self.h)
        sc: float = sw if sw < sh else sh
        return QSize(int(float(self.w) * sc), int(float(self.h) * sc))


class QPoint:
    px: int
    py: int

    def __init__(self, x: int = 0, y: int = 0) -> None:
        self.px = x
        self.py = y

    def x(self) -> int:
        return self.px

    def y(self) -> int:
        return self.py

    def toPoint(self) -> QPoint:
        return self


class QRect:
    rx: int
    ry: int
    rw: int
    rh: int

    def __init__(self, x: int = 0, y: int = 0, w: int = 0, h: int = 0) -> None:
        self.rx = x
        self.ry = y
        self.rw = w
        self.rh = h

    def x(self) -> int:
        return self.rx

    def y(self) -> int:
        return self.ry

    def width(self) -> int:
        return self.rw

    def height(self) -> int:
        return self.rh

    def bottomLeft(self) -> QPoint:
        return QPoint(self.rx, self.ry + self.rh)


class QColor:
    r: int
    g: int
    b: int
    a: int

    def __init__(self, r: int = 0, g: int = 0, b: int = 0, a: int = 255) -> None:
        self.r = r
        self.g = g
        self.b = b
        self.a = a

    def red(self) -> int:
        return self.r

    def green(self) -> int:
        return self.g

    def blue(self) -> int:
        return self.b

    def alpha(self) -> int:
        return self.a

    def darker(self, factor: int = 200) -> QColor:
        f: int = factor if factor > 0 else 100
        return QColor(
            (self.r * 100) // f,
            (self.g * 100) // f,
            (self.b * 100) // f,
            self.a,
        )

    @staticmethod
    def from_hex(spec: str) -> QColor:
        rgb: tuple[int, int, int] = _parse_qss_color(spec, (0, 0, 0))
        return QColor(rgb[0], rgb[1], rgb[2], 255)

    @staticmethod
    def fromHsl(h: int, s: int, lit: int, a: int = 255) -> QColor:
        hf: float = float(h % 360) / 60.0
        sf: float = float(s) / 255.0
        lf: float = float(lit) / 255.0
        t: float = 2.0 * lf - 1.0
        abs_t: float = -t if t < 0.0 else t
        c: float = (1.0 - abs_t) * sf
        h2: float = hf
        while h2 >= 2.0:
            h2 -= 2.0
        d: float = h2 - 1.0
        abs_d: float = -d if d < 0.0 else d
        x: float = c * (1.0 - abs_d)
        m: float = lf - c * 0.5
        rf: float = 0.0
        gf: float = 0.0
        bf: float = 0.0
        if hf < 1.0:
            rf, gf, bf = c, x, 0.0
        elif hf < 2.0:
            rf, gf, bf = x, c, 0.0
        elif hf < 3.0:
            rf, gf, bf = 0.0, c, x
        elif hf < 4.0:
            rf, gf, bf = 0.0, x, c
        elif hf < 5.0:
            rf, gf, bf = x, 0.0, c
        else:
            rf, gf, bf = c, 0.0, x
        return QColor(int((rf + m) * 255.0), int((gf + m) * 255.0), int((bf + m) * 255.0), a)


class QFont:
    Normal = 400
    Medium = 500
    DemiBold = 600
    Bold = 700

    family_name: str
    pt_size: int
    is_bold: bool
    is_italic: bool

    def __init__(
        self,
        family: str = "Lucida Sans Unicode",
        point_size: int = 12,
        bold: bool = False,
    ) -> None:
        self.family_name = family
        self.pt_size = point_size
        self.is_bold = bold
        self.is_italic = False

    def setBold(self, val: bool) -> None:
        self.is_bold = val

    def setItalic(self, val: bool) -> None:
        self.is_italic = val

    def setPointSize(self, size: int) -> None:
        self.pt_size = size

    def to_font(self) -> Font:
        return Font(self.family_name, self.pt_size + 3, self.is_bold)


class QIcon:
    path: str
    pm: QPixmap | None
    _disp_surf: Surface | None
    _disp_w: int
    _disp_h: int

    def __init__(self, path: str = "") -> None:
        self.path = path
        self.pm = None
        self._disp_surf = None
        self._disp_w = 0
        self._disp_h = 0

    @staticmethod
    def from_pixmap(pixmap: QPixmap) -> QIcon:
        ic: QIcon = QIcon("")
        ic.pm = pixmap
        return ic

    def pixmap(self, w: int, h: int) -> QPixmap:
        if self.pm is not None:
            if (self.pm.w == w and self.pm.h == h) or w <= 0 or h <= 0:
                return self.pm
            out: QPixmap = QPixmap(w, h)
            out.dpr = 1.0
            if self.pm.surf is not None:
                out.surf = _downscale_surface(self.pm.surf, w, h)
            return out
        return QPixmap(w, h)

    def isNull(self) -> bool:
        return len(self.path) == 0 and self.pm is None


class QByteArray:
    raw: bytes

    def __init__(self, data: bytes = b"") -> None:
        self.raw = data

    def data(self) -> bytes:
        return self.raw

    def size(self) -> int:
        return len(self.raw)

    def isEmpty(self) -> bool:
        return len(self.raw) == 0

    def toHex(self) -> str:
        return self.raw.hex()

    def decode(self) -> str:
        return self.raw.decode("utf-8")

    def append(self, extra: bytes) -> None:
        self.raw = self.raw + extra


class QUrl:
    url_str: str

    def __init__(self, url: str = "") -> None:
        self.url_str = url

    def toString(self) -> str:
        return self.url_str

    def isEmpty(self) -> bool:
        return len(self.url_str) == 0

    def isValid(self) -> bool:
        return len(self.url_str) > 0

    def scheme(self) -> str:
        return urlparse(self.url_str).scheme

    def host(self) -> str:
        nl: str = urlparse(self.url_str).netloc
        cp: int = nl.find(":")
        return nl[:cp] if cp >= 0 else nl

    def path(self) -> str:
        return urlparse(self.url_str).path

    def query(self) -> str:
        return urlparse(self.url_str).query

    def fragment(self) -> str:
        return urlparse(self.url_str).fragment

    def toLocalFile(self) -> str:
        s: str = self.url_str
        if s.startswith("file:///"):
            return s[8:]
        if s.startswith("file://"):
            return s[7:]
        return s

    @staticmethod
    def fromLocalFile(path: str) -> QUrl:
        norm: str = path.replace("\\", "/")
        if not norm.startswith("/"):
            return QUrl("file:///" + norm)
        return QUrl("file://" + norm)

    @staticmethod
    def fromUserInput(text: str) -> QUrl:
        s: str = text.strip()
        if "://" in s or s.startswith("about:") or s.startswith("file:"):
            return QUrl(s)
        return QUrl("https://" + s)


class _QMimeData:
    _urls: list[QUrl]

    def __init__(self) -> None:
        self._urls = []

    def hasUrls(self) -> bool:
        return len(self._urls) > 0

    def urls(self) -> list[QUrl]:
        return self._urls


class QEvent:
    MouseButtonPress = 2
    MouseButtonRelease = 3
    MouseMove = 5
    KeyPress = 6
    KeyRelease = 7
    FocusIn = 8
    FocusOut = 9
    Resize = 14
    Close = 19

    ev_type: int
    ev_key: int
    accepted: bool

    def __init__(self, ev_type: int = 0) -> None:
        self.ev_type = ev_type
        self.ev_key = 0
        self.accepted = False

    def key(self) -> int:
        return self.ev_key

    def type(self) -> int:
        return self.ev_type

    def accept(self) -> None:
        self.accepted = True

    def ignore(self) -> None:
        self.accepted = False

    def isAccepted(self) -> bool:
        return self.accepted

    def angleDelta(self) -> QPoint:
        return QPoint(0, 0)

    def position(self) -> QPointF:
        return QPointF(0.0, 0.0)

    def button(self) -> int:
        return 1

    def acceptProposedAction(self) -> None:
        self.accepted = True

    def mimeData(self) -> _QMimeData:
        return _QMimeData()


class QStandardPaths:
    TempLocation = 7
    HomeLocation = 8
    CacheLocation = 10
    DownloadLocation = 14
    AppDataLocation = 17

    @staticmethod
    def writableLocation(location: int) -> str:
        if location == 7:
            t: str = os.getenv("TEMP", "")
            return t if len(t) > 0 else os.getenv("TMP", "/tmp")
        if location == 17:
            ad: str = os.getenv("APPDATA", "")
            if len(ad) > 0:
                return ad
        home: str = os.getenv("USERPROFILE", "")
        if len(home) == 0:
            home = os.getenv("HOME", ".")
        if location == 10:
            return os.path.join(home, ".cache")
        if location == 14:
            return os.path.join(home, "Downloads")
        if location == 17:
            return os.path.join(home, ".config")
        return home


class _QSignal:
    """Lightweight signal slot storing integer callback IDs routed through `_dispatch_cb`."""

    slot_ids: list[int]

    def __init__(self) -> None:
        self.slot_ids = []

    def connect_cb(self, cb_id: int) -> None:
        if cb_id != 0:
            self.slot_ids.append(cb_id)

    def emit(self, value: float = 0.0) -> None:
        _v: float = value

    def clear(self) -> None:
        self.slot_ids = []

    def disconnect(self) -> None:
        self.slot_ids = []


class pyqtSignal(_QSignal):
    """Qt6 signal facade compatible with `PyQt6.QtCore.pyqtSignal`."""

    def __init__(self) -> None:
        super().__init__()


class Signal(_QSignal):
    """Qt6 signal facade compatible with `PySide6.QtCore.Signal`."""

    def __init__(self) -> None:
        super().__init__()


class QKeySequence:
    Copy = "Ctrl+C"
    Paste = "Ctrl+V"
    Cut = "Ctrl+X"
    Undo = "Ctrl+Z"
    Redo = "Ctrl+Y"
    SelectAll = "Ctrl+A"
    Find = "Ctrl+F"
    New = "Ctrl+N"
    Open = "Ctrl+O"
    Save = "Ctrl+S"
    Close = "Ctrl+W"
    Refresh = "F5"

    key_str: str

    def __init__(self, key: str = "") -> None:
        self.key_str = key

    def toString(self) -> str:
        return self.key_str

    def isEmpty(self) -> bool:
        return len(self.key_str) == 0


class QAction:
    text_str: str
    shortcut_str: str
    checkable: bool
    checked: bool
    enabled: bool
    triggered: _QSignal
    toggled: _QSignal

    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        _p: QWidget | None = parent
        self.text_str = text
        self.shortcut_str = ""
        self.checkable = False
        self.checked = False
        self.enabled = True
        self.triggered = _QSignal()
        self.toggled = _QSignal()

    @staticmethod
    def from_icon_text(
        icon: QIcon, text: str = "", parent: QWidget | None = None
    ) -> QAction:
        _i: QIcon = icon
        return QAction(text, parent)

    def text(self) -> str:
        return self.text_str

    def setIcon(self, icon: QIcon) -> None:
        _i: QIcon = icon

    def setIconSize(self, size: QSize) -> None:
        _s: QSize = size

    def setText(self, text: str) -> None:
        self.text_str = text

    def setShortcut(self, seq: str) -> None:
        self.shortcut_str = seq

    def setCheckable(self, val: bool) -> None:
        self.checkable = val

    def isChecked(self) -> bool:
        return self.checked

    def setChecked(self, val: bool) -> None:
        self.checked = val

    def setEnabled(self, val: bool) -> None:
        self.enabled = val

    def isEnabled(self) -> bool:
        return self.enabled


class QShortcut:
    key_seq: str
    enabled: bool
    activated: _QSignal

    def __init__(self, key: str = "") -> None:
        self.key_seq = key
        self.enabled = True
        self.activated = _QSignal()

    def setEnabled(self, val: bool) -> None:
        self.enabled = val

    def isEnabled(self) -> bool:
        return self.enabled


class QDesktopServices:
    @staticmethod
    def openUrl(url: QUrl) -> bool:
        return not url.isEmpty()


class QPixmap:
    w: int
    h: int
    dpr: float
    surf: Surface | None

    def __init__(self, width: int = 0, height: int = 0) -> None:
        self.w = width if width > 0 else 0
        self.h = height if height > 0 else 0
        self.dpr = 1.0
        self.surf = Surface(self.w, self.h) if (self.w > 0 and self.h > 0) else None

    def isValid(self) -> bool:
        return self.w > 0 and self.h > 0

    def width(self) -> int:
        return self.w

    def height(self) -> int:
        return self.h

    def isNull(self) -> bool:
        return self.surf is None

    def rect(self) -> QRectF:
        return QRectF(0.0, 0.0, float(self.w), float(self.h))

    @staticmethod
    def fromImage(img: QImage) -> QPixmap:
        return QPixmap(img.width(), img.height())

    @staticmethod
    def from_file(path: str) -> QPixmap:
        _p: str = path
        return QPixmap(0, 0)

    def toImage(self) -> QImage:
        return QImage(self.w, self.h, 5)

    def loadFromData(self, data: bytes) -> bool:
        img: QImage = QImage(0, 0, 5)
        ok: bool = img.loadFromData(data)
        if ok:
            self.w = img.width()
            self.h = img.height()
            self.surf = Surface(self.w, self.h)
        return ok

    def scaled(self, w: int, h: int, aspect_mode: int = 1, transform_mode: int = 0) -> QPixmap:
        _a: int = aspect_mode
        _t: int = transform_mode
        return QPixmap(w, h)

    def setDevicePixelRatio(self, scale: float) -> None:
        if scale > 0.0:
            self.dpr = scale

    def copy(self, x: int = 0, y: int = 0, w: int = -1, h: int = -1) -> QPixmap:
        _x: int = x
        _y: int = y
        nw: int = self.w if w < 0 else w
        nh: int = self.h if h < 0 else h
        return QPixmap(nw, nh)

    def fill(self, color: QColor) -> None:
        s: Surface | None = self.surf
        if s is not None:
            s.fill_rgba(color.r, color.g, color.b, color.a)

    def fillStyle(self, color_id: int) -> None:
        s: Surface | None = self.surf
        if s is not None and color_id == 0:
            s.fill_rgba(0, 0, 0, 0)


class QPainter:
    Antialiasing = 1
    SmoothPixmapTransform = 4

    target: QPixmap | None
    pen_rgb: tuple[int, int, int]
    pen_w: int
    has_pen: bool
    brush_rgb: tuple[int, int, int]
    brush_a: int
    has_brush: bool
    scale_x: float
    scale_y: float
    _st_sx: list[float]
    _st_sy: list[float]

    def __init__(self, pixmap: QPixmap | None = None) -> None:
        self.target = pixmap
        self.pen_rgb = (255, 255, 255)
        self.pen_w = 1
        self.has_pen = True
        self.brush_rgb = (0, 0, 0)
        self.brush_a = 255
        self.has_brush = False
        sc: float = pixmap.dpr if (pixmap is not None and pixmap.dpr > 0.0) else 1.0
        self.scale_x = sc
        self.scale_y = sc
        self._st_sx = []
        self._st_sy = []

    def setRenderHint(self, hint: int, on: bool = True) -> None:
        _h: int = hint
        _o: bool = on

    def setRenderHints(self, hints: int, on: bool = True) -> None:
        _h: int = hints
        _o: bool = on

    def begin(self, pixmap: QPixmap) -> bool:
        self.target = pixmap
        sc: float = pixmap.dpr if pixmap.dpr > 0.0 else 1.0
        self.scale_x = sc
        self.scale_y = sc
        self.has_pen = True
        self.has_brush = False
        self._st_sx = []
        self._st_sy = []
        return not pixmap.isNull()

    def end(self) -> bool:
        self.target = None
        return True

    def setPen(self, color: QColor, width: int = 1) -> None:
        self.pen_rgb = (color.r, color.g, color.b)
        self.pen_w = width if width >= 1 else 1
        self.has_pen = True

    def setPenStyle(self, style: int) -> None:
        self.has_pen = style != 0

    def setPenObj(self, pen: QPen) -> None:
        c: QColor = pen.color()
        self.pen_rgb = (c.r, c.g, c.b)
        pw: int = pen.width()
        self.pen_w = pw if pw >= 1 else 1
        self.has_pen = pen.style() != 0

    def setBrush(self, color: QColor) -> None:
        self.brush_rgb = (color.r, color.g, color.b)
        self.brush_a = color.a
        self.has_brush = True

    def setBrushObj(self, brush: QBrush) -> None:
        c: QColor = brush.color()
        self.brush_rgb = (c.r, c.g, c.b)
        self.brush_a = c.a
        self.has_brush = True

    def setBrushStyle(self, style: int) -> None:
        self.has_brush = style != 0

    def save(self) -> None:
        self._st_sx.append(self.scale_x)
        self._st_sy.append(self.scale_y)

    def restore(self) -> None:
        if len(self._st_sx) > 0:
            self.scale_x = self._st_sx.pop()
            self.scale_y = self._st_sy.pop()

    def scale(self, sx: float, sy: float) -> None:
        self.scale_x = self.scale_x * sx
        self.scale_y = self.scale_y * sy

    def setClipRect(self, x: float, y: float, w: float, h: float) -> None:
        _x: float = x
        _y: float = y
        _w: float = w
        _h: float = h

    def setClipRectF(self, rect: QRectF) -> None:
        _r: QRectF = rect

    def drawPixmapFRect(self, target: QRectF, pixmap: QPixmap, source: QRectF) -> None:
        _t: QRectF = target
        _p: QPixmap = pixmap
        _s: QRectF = source

    def drawArc(self, x: int, y: int, w: int, h: int, a: int, alen: int) -> None:
        _x: int = x
        _y: int = y
        _w: int = w
        _h: int = h
        _a: int = a
        _al: int = alen

    def setFont(self, font: QFont) -> None:
        _f: QFont = font

    def setClipPath(self, path: QPainterPath) -> None:
        _p: QPainterPath = path

    def drawRoundedRect(
        self, x: float, y: float, w: float, h: float, rx: float, ry: float
    ) -> None:
        t: QPixmap | None = self.target
        if t is None or t.surf is None:
            return
        _ry: float = ry
        ix: int = int(x * self.scale_x)
        iy: int = int(y * self.scale_y)
        iw: int = int(w * self.scale_x)
        ih: int = int(h * self.scale_y)
        ir: int = int(rx * self.scale_x)
        if iw <= 0 or ih <= 0:
            return
        if self.has_brush:
            t.surf.rect_ex(
                ix,
                iy,
                iw,
                ih,
                self.brush_rgb[0],
                self.brush_rgb[1],
                self.brush_rgb[2],
                self.brush_a,
                0,
                ir,
            )
        if self.has_pen:
            eff_w: int = int(float(self.pen_w) * self.scale_x)
            if eff_w < 1:
                eff_w = 1
            elif eff_w > 4:
                eff_w = 4
            t.surf.rect_ex(
                ix,
                iy,
                iw,
                ih,
                self.pen_rgb[0],
                self.pen_rgb[1],
                self.pen_rgb[2],
                255,
                eff_w,
                ir,
            )

    def drawRoundedRectF(self, rect: QRectF, rx: float, ry: float) -> None:
        self.drawRoundedRect(rect.x(), rect.y(), rect.width(), rect.height(), rx, ry)

    def drawRectF(self, rect: QRectF) -> None:
        self.drawRoundedRect(rect.x(), rect.y(), rect.width(), rect.height(), 0.0, 0.0)

    def drawLineP(self, p1: QPointF, p2: QPointF) -> None:
        self._draw_line_px(
            int(p1.x() * self.scale_x),
            int(p1.y() * self.scale_y),
            int(p2.x() * self.scale_x),
            int(p2.y() * self.scale_y),
        )

    def drawArcF(self, rect: QRectF, a: int, alen: int) -> None:
        self.drawArc(int(rect.x()), int(rect.y()), int(rect.width()), int(rect.height()), a, alen)

    def drawEllipseP(self, center: QPointF, rx: float, ry: float) -> None:
        self.drawEllipseF(
            QRectF(center.x() - rx, center.y() - ry, rx * 2.0, ry * 2.0)
        )

    def drawEllipseF(self, rect: QRectF) -> None:
        t: QPixmap | None = self.target
        if t is None or t.surf is None:
            return
        ix: int = int(rect.x() * self.scale_x)
        iy: int = int(rect.y() * self.scale_y)
        iw: int = int(rect.width() * self.scale_x)
        ih: int = int(rect.height() * self.scale_y)
        rad: int = (iw if iw < ih else ih) // 2
        if rad <= 0:
            return
        cx: int = ix + iw // 2
        cy: int = iy + ih // 2
        if self.has_brush:
            t.surf.circle_ex(
                cx,
                cy,
                rad,
                self.brush_rgb[0],
                self.brush_rgb[1],
                self.brush_rgb[2],
                self.brush_a,
                0,
            )
        if self.has_pen:
            eff_w: int = int(float(self.pen_w) * self.scale_x)
            if eff_w < 1:
                eff_w = 1
            elif eff_w > 4:
                eff_w = 4
            t.surf.circle_ex(
                cx,
                cy,
                rad,
                self.pen_rgb[0],
                self.pen_rgb[1],
                self.pen_rgb[2],
                255,
                eff_w,
            )

    def drawPixmap(self, x: int, y: int, pixmap: QPixmap) -> None:
        _x: int = x
        _y: int = y
        _p: QPixmap = pixmap

    def drawPixmapRect(self, rect: QRect, pixmap: QPixmap) -> None:
        _r: QRect = rect
        _p: QPixmap = pixmap

    def fillRectRect(self, rect: QRect, color: QColor) -> None:
        self.fillRect(rect.x(), rect.y(), rect.width(), rect.height(), color)

    def fillRectRB(self, rect: QRect, brush: QBrush) -> None:
        self.fillRect(rect.x(), rect.y(), rect.width(), rect.height(), brush.color())

    def fillRectFB(self, rect: QRectF, brush: QBrush) -> None:
        self.fillRect(
            int(rect.x()), int(rect.y()), int(rect.width()), int(rect.height()), brush.color()
        )

    def _fill_path_rgba(self, path: QPainterPath, r: int, g: int, b: int, a: int) -> None:
        t: QPixmap | None = self.target
        if t is None or t.surf is None:
            return
        pts: list[tuple[float, float]] = path._pts
        n: int = len(pts)
        if n < 3:
            return
        sx: float = self.scale_x
        sy: float = self.scale_y
        min_y: int = int(pts[0][1] * sy)
        max_y: int = int(pts[0][1] * sy)
        i: int = 1
        while i < n:
            py_f: int = int(pts[i][1] * sy)
            if py_f < min_y:
                min_y = py_f
            if py_f > max_y:
                max_y = py_f
            i += 1
        if min_y < 0:
            min_y = 0
        if max_y >= t.surf.height:
            max_y = t.surf.height - 1
        yy: int = min_y
        while yy <= max_y:
            yf: float = float(yy) + 0.5
            xs: list[float] = []
            j: int = 0
            k: int = n - 1
            while j < n:
                y1: float = pts[j][1] * sy
                y2: float = pts[k][1] * sy
                if (y1 <= yf < y2) or (y2 <= yf < y1):
                    x1: float = pts[j][0] * sx
                    x2: float = pts[k][0] * sx
                    ix: float = x1 + (yf - y1) * (x2 - x1) / (y2 - y1)
                    xs.append(ix)
                k = j
                j += 1
            xs.sort()
            p: int = 0
            while p + 1 < len(xs):
                x0: int = int(xs[p])
                x1_i: int = int(xs[p + 1])
                if x1_i >= x0:
                    t.surf.rect_ex(x0, yy, x1_i - x0 + 1, 1, r, g, b, a, 0, 0)
                p += 2
            yy += 1

    def fillPath(self, path: QPainterPath, brush: QBrush) -> None:
        c: QColor = brush.color()
        self._fill_path_rgba(path, c.r, c.g, c.b, c.a)

    def drawPath(self, path: QPainterPath) -> None:
        pts: list[tuple[float, float]] = path._pts
        n: int = len(pts)
        if n < 2:
            return
        if self.has_brush and n >= 3:
            self._fill_path_rgba(
                path, self.brush_rgb[0], self.brush_rgb[1], self.brush_rgb[2], self.brush_a
            )
        if self.has_pen:
            sx: float = self.scale_x
            sy: float = self.scale_y
            i: int = 0
            while i + 1 < n:
                self._draw_line_px(
                    int(pts[i][0] * sx),
                    int(pts[i][1] * sy),
                    int(pts[i + 1][0] * sx),
                    int(pts[i + 1][1] * sy),
                )
                i += 1

    def drawText(self, rect: QRect, flags: int, text: str) -> None:
        _r: QRect = rect
        _f: int = flags
        _t: str = text

    def drawTextF(self, rect: QRectF, flags: int, text: str) -> None:
        _r: QRectF = rect
        _f: int = flags
        _t: str = text

    def fillRect(self, x: int, y: int, w: int, h: int, color: QColor) -> None:
        t: QPixmap | None = self.target
        if t is not None and t.surf is not None:
            t.surf.rect_ex(
                int(float(x) * self.scale_x),
                int(float(y) * self.scale_y),
                int(float(w) * self.scale_x),
                int(float(h) * self.scale_y),
                color.r,
                color.g,
                color.b,
                color.a,
                0,
                0,
            )

    def drawRect(self, x: int, y: int, w: int, h: int) -> None:
        self.drawRoundedRect(float(x), float(y), float(w), float(h), 0.0, 0.0)

    def _draw_line_px(self, x1: int, y1: int, x2: int, y2: int) -> None:
        t: QPixmap | None = self.target
        if t is not None and t.surf is not None:
            eff_w: int = int(float(self.pen_w) * self.scale_x)
            if eff_w < 1:
                eff_w = 1
            elif eff_w > 4:
                eff_w = 4
            dx: int = x2 - x1
            dy: int = y2 - y1
            r: int = self.pen_rgb[0]
            g: int = self.pen_rgb[1]
            b: int = self.pen_rgb[2]
            t.surf.line(x1, y1, x2, y2, r, g, b)
            o: int = 1
            while o < eff_w:
                off: int = (o + 1) // 2 if (o % 2) == 1 else -((o + 1) // 2)
                if abs(dx) >= abs(dy):
                    t.surf.line(x1, y1 + off, x2, y2 + off, r, g, b)
                else:
                    t.surf.line(x1 + off, y1, x2 + off, y2, r, g, b)
                o += 1

    def drawLine(self, x1: int, y1: int, x2: int, y2: int) -> None:
        self._draw_line_px(
            int(float(x1) * self.scale_x),
            int(float(y1) * self.scale_y),
            int(float(x2) * self.scale_x),
            int(float(y2) * self.scale_y),
        )

    def drawEllipse(self, x: int, y: int, w: int, h: int) -> None:
        self.drawEllipseF(QRectF(float(x), float(y), float(w), float(h)))

    def drawPoint(self, x: int, y: int) -> None:
        t: QPixmap | None = self.target
        if t is not None and t.surf is not None:
            t.surf.rect_ex(
                int(float(x) * self.scale_x),
                int(float(y) * self.scale_y),
                1,
                1,
                self.pen_rgb[0],
                self.pen_rgb[1],
                self.pen_rgb[2],
                255,
                0,
                0,
            )

    def drawPolygon(self, poly: QPolygon) -> None:
        pts: list[tuple[int, int]] = poly.points
        n: int = len(pts)
        if n < 2:
            return
        i: int = 0
        while i < n:
            nxt: int = (i + 1) % n
            self.drawLine(pts[i][0], pts[i][1], pts[nxt][0], pts[nxt][1])
            i += 1


class QTextCursor:
    """Text cursor constants and minimal facade matching `QtGui.QTextCursor`."""

    Start = 1
    End = 11
    Left = 9
    Right = 19

    _pos: int

    def __init__(self) -> None:
        self._pos = 0

    def movePosition(self, op: int) -> bool:
        _o: int = op
        return True

    def insertHtml(self, html_text: str) -> None:
        _h: str = html_text


class QTextCharFormat:
    fg_rgb: tuple[int, int, int]
    bg_rgb: tuple[int, int, int]
    weight: int
    italic: bool

    def __init__(self) -> None:
        self.fg_rgb = (241, 245, 249)
        self.bg_rgb = (15, 23, 42)
        self.weight = 400
        self.italic = False

    def setForeground(self, color: QColor) -> None:
        self.fg_rgb = (color.r, color.g, color.b)

    def foreground(self) -> QColor:
        return QColor(self.fg_rgb[0], self.fg_rgb[1], self.fg_rgb[2], 255)

    def setBackground(self, color: QColor) -> None:
        self.bg_rgb = (color.r, color.g, color.b)

    def setFontWeight(self, weight: int) -> None:
        self.weight = weight

    def setFontItalic(self, italic: bool) -> None:
        self.italic = italic

    def isItalic(self) -> bool:
        return self.italic


class QSyntaxHighlighter:
    spans: list[tuple[int, int]]

    def __init__(self) -> None:
        self.spans = []

    def setFormat(self, start: int, count: int, fmt: QTextCharFormat) -> None:
        _f: QTextCharFormat = fmt
        if count > 0:
            self.spans.append((start, count))

    def highlightBlock(self, text: str) -> None:
        _t: str = text
        return

    def rehighlight(self) -> None:
        self.spans = []


class _QClipboard:
    buf: str

    def __init__(self) -> None:
        self.buf = ""

    def setText(self, text: str) -> None:
        self.buf = text
        clipboard_set(text)

    def text(self) -> str:
        if os_getenv("PYFASMC_HEADLESS_DIALOG", "") == "1":
            return self.buf
        raw: str = clipboard_get()
        if len(raw) > 0:
            self.buf = raw
        return self.buf


_NEXT_QOBJ_ID: list[int] = [1]


class QObject:
    """Lightweight base object matching common `QtCore.QObject` lifecycle API."""

    _obj_id: int
    parent_obj: QObject | None
    object_name: str

    def __init__(self, parent: QObject | None = None) -> None:
        self._obj_id = _NEXT_QOBJ_ID[0]
        _NEXT_QOBJ_ID[0] = _NEXT_QOBJ_ID[0] + 1
        self.parent_obj = parent
        self.object_name = ""

    def setObjectName(self, name: str) -> None:
        self.object_name = name

    def objectName(self) -> str:
        return self.object_name

    def deleteLater(self) -> None:
        return

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        _o: QObject = obj
        _e: QEvent = event
        return False

    def installEventFilter(self, obj: QObject) -> None:
        _o: QObject = obj
        return


class QTimer(QObject):
    interval_ms: int
    running: bool
    next_fire: int
    single_shot: bool
    timeout: _QSignal

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.interval_ms = 100
        self.running = False
        self.next_fire = 0
        self.single_shot = False
        self.timeout = _QSignal()

    def setSingleShot(self, val: bool) -> None:
        self.single_shot = val

    @staticmethod
    def _noop_single_shot(msecs: int) -> None:
        _m: int = msecs

    def setInterval(self, ms: int) -> None:
        self.interval_ms = ms if ms >= 1 else 1

    def start(self, ms: int = -1) -> None:
        if ms >= 0:
            self.interval_ms = ms if ms >= 1 else 1
        self.running = True
        self.next_fire = get_ticks() + self.interval_ms

    def stop(self) -> None:
        self.running = False


class _QStyle:
    def unpolish(self, widget: QWidget) -> None:
        _w: QWidget = widget

    def polish(self, widget: QWidget) -> None:
        _w: QWidget = widget


class _LayoutItem:
    widget: QWidget | None
    sublayout: QLayout | None
    stretch: int
    row: int
    col: int
    row_span: int
    col_span: int

    def __init__(
        self,
        widget: QWidget | None,
        sublayout: QLayout | None,
        stretch: int = 0,
        row: int = 0,
        col: int = 0,
        row_span: int = 1,
        col_span: int = 1,
    ) -> None:
        self.widget = widget
        self.sublayout = sublayout
        self.stretch = stretch
        self.row = row
        self.col = col
        self.row_span = row_span if row_span >= 1 else 1
        self.col_span = col_span if col_span >= 1 else 1


class QLayout:
    kind: str  # "vbox", "hbox", "grid", "form"
    items: list[_LayoutItem]
    pad_l: int
    pad_t: int
    pad_r: int
    pad_b: int
    spacing: int

    def __init__(self, kind: str = "vbox") -> None:
        self.kind = kind
        self.items = []
        self.pad_l = 10
        self.pad_t = 10
        self.pad_r = 10
        self.pad_b = 10
        self.spacing = 8

    def setContentsMargins(self, left: int, top: int, right: int, bottom: int) -> None:
        self.pad_l = left
        self.pad_t = top
        self.pad_r = right
        self.pad_b = bottom

    def setSpacing(self, spacing: int) -> None:
        self.spacing = spacing if spacing >= 0 else 0

    def setAlignment(self, align: int) -> None:
        _a: int = align

    def addWidget(
        self,
        w: QWidget,
        stretch: int = 0,
        row: int = 0,
        col: int = 0,
        row_span: int = 1,
        col_span: int = 1,
        alignment: int = 0,
    ) -> None:
        _al: int = alignment
        self.items.append(_LayoutItem(w, None, stretch, row, col, row_span, col_span))

    def addLayout(
        self,
        layout: QLayout,
        stretch: int = 0,
        col: int = 0,
        row_span: int = 1,
        col_span: int = 1,
        alignment: int = 0,
    ) -> None:
        _al: int = alignment
        if self.kind == "grid":
            self.items.append(_LayoutItem(None, layout, 0, stretch, col, row_span, col_span))
        else:
            self.items.append(_LayoutItem(None, layout, stretch))

    def addStretch(self, stretch: int = 1) -> None:
        self.items.append(_LayoutItem(None, None, stretch))

    def addSpacing(self, size: int) -> None:
        _s: int = size

    def count(self) -> int:
        return len(self.items)

    def takeAt(self, index: int) -> QLayoutItem | None:
        if 0 <= index < len(self.items):
            it: _LayoutItem = self.items.pop(index)
            return QLayoutItem(it.widget)
        return None

    def addRow(self, label: QWidget, field: QWidget) -> None:
        row_idx: int = len(self.items) // 2
        self.items.append(_LayoutItem(label, None, 0, row_idx, 0, 1, 1))
        self.items.append(_LayoutItem(field, None, 1, row_idx, 1, 1, 1))

    def addRowText(self, label: str, field: QWidget) -> None:
        lbl: QLabel = QLabel(label)
        self.addRow(lbl, field)


class QVBoxLayout(QLayout):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("vbox")
        if parent is not None:
            parent.setLayout(self)


class QHBoxLayout(QLayout):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("hbox")
        if parent is not None:
            parent.setLayout(self)


class QGridLayout(QLayout):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("grid")
        if parent is not None:
            parent.setLayout(self)


class QFormLayout(QLayout):
    AllNonCustomFieldsGrow = 0
    ExpandingFieldsGrow = 1

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("form")
        if parent is not None:
            parent.setLayout(self)

    def setFieldGrowthPolicy(self, policy: int) -> None:
        _p: int = policy

    def setHorizontalSpacing(self, spacing: int) -> None:
        _s: int = spacing

    def setVerticalSpacing(self, spacing: int) -> None:
        _s: int = spacing


class QWidget(QObject):
    """Base Qt6 widget rendered directly via pure-FASM Win32/GDI32 surfaces."""

    kind: str
    parent_w: QWidget | None
    child_widgets: list[QWidget]
    layout_obj: QLayout | None
    title_str: str
    win_w: int
    win_h: int
    min_w: int
    min_h: int
    fixed_w: int
    fixed_h: int
    icon_obj: QIcon | None
    icon_w: int
    icon_h: int
    splitter_stretches: list[int]
    col_widths: dict[int, int]
    abs_x: int
    abs_y: int
    abs_w: int
    abs_h: int
    meas_w: int
    meas_h: int
    visible: bool
    enabled: bool
    text_str: str
    placeholder: str
    font_obj: QFont
    alignment: int
    bg_rgb: tuple[int, int, int]
    fg_rgb: tuple[int, int, int]
    border_rgb: tuple[int, int, int]
    accent_rgb: tuple[int, int, int]
    radius: int
    has_bg: bool
    checked: bool
    num_min: int
    num_max: int
    num_val: int
    fmt_str: str
    combo_items: list[str]
    combo_data: list[str]
    combo_idx: int
    popup_open: bool
    hovered: bool
    focused: bool
    dragging: bool
    closed: bool
    win_hwnd: int
    echo_password: bool
    clicked: _QSignal
    textChanged: _QSignal
    returnPressed: _QSignal
    toggled: _QSignal
    stateChanged: _QSignal
    valueChanged: _QSignal
    currentIndexChanged: _QSignal
    currentTextChanged: _QSignal
    cache_key: str
    cache_surfs: list[Surface]
    cache_ws: list[int]
    cache_hs: list[int]
    cache_tot_h: int
    status_msg: str
    central_w: QWidget | None
    modal_title: str
    modal_text: str
    orientation: int
    read_only: bool
    checkable: bool
    tooltip_str: str
    current_idx: int
    tab_labels: list[str]
    tab_pages: list[QWidget]
    splitter_sizes: list[int]
    list_items: list[str]
    table_rows: int
    table_cols: int
    table_headers: list[str]
    table_cells: list[str]
    tree_headers: list[str]
    tree_items: list[str]
    currentChanged: _QSignal
    currentRowChanged: _QSignal
    itemClicked: _QSignal
    cellClicked: _QSignal

    def __init__(self, parent: QWidget | None = None, kind: str = "widget") -> None:
        super().__init__(parent)
        self.kind = kind
        self.parent_w = parent
        self.child_widgets = []
        self.layout_obj = None
        self.title_str = "Qt6 Window"
        self.win_w = 720
        self.win_h = 480
        self.min_w = 240
        self.min_h = 160
        self.fixed_w = 0
        self.fixed_h = 0
        self.icon_obj = None
        self.icon_w = 18
        self.icon_h = 18
        self.splitter_stretches = []
        self.col_widths = {}
        self.abs_x = 0
        self.abs_y = 0
        self.abs_w = 0
        self.abs_h = 0
        self.meas_w = 40
        self.meas_h = 28
        self.visible = True
        self.enabled = True
        self.text_str = ""
        self.placeholder = ""
        self.font_obj = QFont("Lucida Sans Unicode", 12, False)
        self.alignment = Qt.AlignLeft | Qt.AlignVCenter
        self.bg_rgb = (24, 28, 38)
        self.fg_rgb = (241, 245, 249)
        self.border_rgb = (71, 85, 105)
        self.accent_rgb = (59, 130, 246)
        self.radius = 6
        self.has_bg = kind == "widget" or kind == "mainwindow"
        self.checked = False
        self.num_min = 0
        self.num_max = 100
        self.num_val = 0
        self.fmt_str = "%p%"
        self.combo_items = []
        self.combo_data = []
        self.combo_idx = -1
        self.popup_open = False
        self.hovered = False
        self.focused = False
        self.dragging = False
        self.closed = False
        self.win_hwnd = 0
        self.echo_password = False
        self.clicked = _QSignal()
        self.textChanged = _QSignal()
        self.returnPressed = _QSignal()
        self.toggled = _QSignal()
        self.stateChanged = _QSignal()
        self.valueChanged = _QSignal()
        self.currentIndexChanged = _QSignal()
        self.currentTextChanged = _QSignal()
        self.cache_key = "\x01"
        self.cache_surfs = []
        self.cache_ws = []
        self.cache_hs = []
        self.cache_tot_h = 0
        self.status_msg = ""
        self.central_w = None
        self.modal_title = ""
        self.modal_text = ""
        self.orientation = 1
        self.read_only = False
        self.checkable = False
        self.tooltip_str = ""
        self.current_idx = 0
        self.tab_labels = []
        self.tab_pages = []
        self.splitter_sizes = []
        self.list_items = []
        self.table_rows = 0
        self.table_cols = 0
        self.table_headers = []
        self.table_cells = []
        self.tree_headers = []
        self.tree_items = []
        self.currentChanged = _QSignal()
        self.currentRowChanged = _QSignal()
        self.itemClicked = _QSignal()
        self.cellClicked = _QSignal()
        if parent is not None:
            parent.child_widgets.append(self)

    def _dispatch_cb(self, cb_id: int, arg: str) -> None:
        _c: int = cb_id
        _a: str = arg
        return

    def setWindowTitle(self, title: str) -> None:
        self.title_str = title
        if self.win_hwnd != 0:
            pg_set_caption(self.win_hwnd, title)

    def setWindowIcon(self, icon: QIcon) -> None:
        _i: QIcon = icon

    def setWindowFlags(self, flags: int) -> None:
        _f: int = flags

    def setFocus(self) -> None:
        self.focused = True

    def focusWidget(self) -> QWidget | None:
        return None

    def windowTitle(self) -> str:
        return self.title_str

    def resize(self, w: int, h: int) -> None:
        self.win_w = w if w >= 100 else 100
        self.win_h = h if h >= 80 else 80

    def setMinimumSize(self, w: int, h: int) -> None:
        self.min_w = w
        self.min_h = h

    def setMinimumWidth(self, w: int) -> None:
        self.min_w = w

    def setMinimumHeight(self, h: int) -> None:
        self.min_h = h

    def setMaximumWidth(self, w: int) -> None:
        _w: int = w

    def setMaximumHeight(self, h: int) -> None:
        _h: int = h

    def setContentsMargins(self, left: int, top: int, right: int, bottom: int) -> None:
        _l: int = left
        _t: int = top
        _r: int = right
        _b: int = bottom

    def setProperty(self, name: str, value: bool) -> bool:
        _n: str = name
        _v: bool = value
        return True

    def setMouseTracking(self, enable: bool) -> None:
        _e: bool = enable

    def setFocusPolicy(self, policy: int) -> None:
        _p: int = policy

    def setContextMenuPolicy(self, policy: int) -> None:
        _p: int = policy

    def showFullScreen(self) -> None:
        self.visible = True

    def saveGeometry(self) -> bytes:
        return b""

    def restoreGeometry(self, geom: bytes) -> bool:
        _g: bytes = geom
        return True

    def setFixedWidth(self, w: int) -> None:
        self.win_w = w
        self.min_w = w
        self.fixed_w = w

    def setFixedHeight(self, h: int) -> None:
        self.win_h = h
        self.min_h = h
        self.fixed_h = h

    def setFixedSize(self, w: int, h: int) -> None:
        self.win_w = w
        self.win_h = h
        self.min_w = w
        self.min_h = h
        self.fixed_w = w
        self.fixed_h = h

    def setLayout(self, layout: QLayout) -> None:
        self.layout_obj = layout
        self._collect_layout_widgets(layout)

    def _collect_layout_widgets(self, layout: QLayout) -> None:
        for it in layout.items:
            if it.widget is not None:
                found: bool = False
                for cw in self.child_widgets:
                    if cw._obj_id == it.widget._obj_id:
                        found = True
                        break
                if not found:
                    it.widget.parent_w = self
                    self.child_widgets.append(it.widget)
            elif it.sublayout is not None:
                self._collect_layout_widgets(it.sublayout)

    def setFont(self, font: QFont) -> None:
        self.font_obj = font

    def setStyleSheet(self, qss: str) -> None:
        decls: list[str] = qss.split(";")
        for d in decls:
            part: str = d.strip()
            if "{" in part:
                sub: list[str] = part.split("{")
                part = sub[len(sub) - 1].strip()
            if "}" in part:
                part = part.replace("}", "").strip()
            cp: int = part.find(":")
            if cp <= 0:
                continue
            k: str = part[:cp].strip().lower()
            v: str = part[cp + 1 :].strip()
            if k == "background-color" or k == "background":
                self.bg_rgb = _parse_qss_color(v, self.bg_rgb)
                self.has_bg = True
            elif k == "color":
                self.fg_rgb = _parse_qss_color(v, self.fg_rgb)
            elif k == "border-radius":
                self.radius = _parse_int(v.replace("px", ""), self.radius)
            elif k == "font-size":
                self.font_obj.pt_size = _parse_int(v.replace("px", "").replace("pt", ""), 12)

    def setEnabled(self, enabled: bool) -> None:
        self.enabled = enabled

    def isEnabled(self) -> bool:
        return self.enabled

    def setVisible(self, visible: bool) -> None:
        self.visible = visible

    def isVisible(self) -> bool:
        return self.visible

    def show(self) -> None:
        self.visible = True

    def hide(self) -> None:
        self.visible = False

    def close(self) -> None:
        self.closed = True

    def setAcceptDrops(self, val: bool) -> None:
        _v: bool = val

    def setCursor(self, cursor: int) -> None:
        _c: int = cursor

    def unsetCursor(self) -> None:
        return

    def update(self) -> None:
        return

    def rect(self) -> QRect:
        return QRect(0, 0, self.win_w, self.win_h)

    def mapToGlobal(self, pt: QPoint) -> QPoint:
        return QPoint(self.abs_x + pt.x(), self.abs_y + pt.y())

    def width(self) -> int:
        return self.win_w

    def height(self) -> int:
        return self.win_h

    def move(self, x: int, y: int) -> None:
        self.abs_x = x
        self.abs_y = y

    def adjustSize(self) -> None:
        return

    def raise_(self) -> None:
        return

    def activateWindow(self) -> None:
        return

    def showNormal(self) -> None:
        self.visible = True

    def parent(self) -> QWidget | None:
        return self.parent_w

    def setToolTip(self, tip: str) -> None:
        self.tooltip_str = tip

    def style(self) -> _QStyle:
        return _QStyle()

    def blockSignals(self, block: bool) -> bool:
        _b: bool = block
        return False

    def sizePolicy(self) -> QSizePolicy:
        return QSizePolicy(5, 5)

    def setSizePolicy(self, horizontal: int, vertical: int) -> None:
        _h: int = horizontal
        _v: int = vertical

    def mousePressEvent(self, event: QEvent) -> None:
        _e: QEvent = event

    def mouseMoveEvent(self, event: QEvent) -> None:
        _e: QEvent = event

    def mouseReleaseEvent(self, event: QEvent) -> None:
        _e: QEvent = event

    def mouseDoubleClickEvent(self, event: QEvent) -> None:
        _e: QEvent = event

    def wheelEvent(self, event: QEvent) -> None:
        _e: QEvent = event

    def keyPressEvent(self, event: QEvent) -> None:
        _e: QEvent = event

    def resizeEvent(self, event: QEvent) -> None:
        _e: QEvent = event

    def closeEvent(self, event: QEvent) -> None:
        _e: QEvent = event

    def leaveEvent(self, event: QEvent) -> None:
        _e: QEvent = event

    def enterEvent(self, event: QEvent) -> None:
        _e: QEvent = event

    def focusInEvent(self, event: QEvent) -> None:
        _e: QEvent = event

    def focusOutEvent(self, event: QEvent) -> None:
        _e: QEvent = event

    def paintEvent(self, event: QEvent) -> None:
        _e: QEvent = event


class QStatusBar(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent, "statusbar")
        self.meas_h = 24
        self.bg_rgb = (15, 23, 42)
        self.has_bg = True

    def showMessage(self, msg: str, timeout: int = 0) -> None:
        _t: int = timeout
        self.text_str = msg

    def currentMessage(self) -> str:
        return self.text_str

    def addWidget(self, w: QWidget, stretch: int = 0) -> None:
        _s: int = stretch
        w.parent_w = self
        self.child_widgets.append(w)

    def addPermanentWidget(self, w: QWidget, stretch: int = 0) -> None:
        _s: int = stretch
        w.parent_w = self
        self.child_widgets.append(w)


class QMainWindow(QWidget):
    status_bar_obj: QStatusBar | None

    def __init__(self) -> None:
        super().__init__(None, "mainwindow")
        self.status_bar_obj = None

    def setCentralWidget(self, widget: QWidget) -> None:
        self.central_w = widget
        widget.parent_w = self
        self.child_widgets.append(widget)

    def addToolBar(self, toolbar: QToolBar) -> None:
        toolbar.parent_w = self
        self.child_widgets.append(toolbar)

    def setStatusBar(self, bar: QStatusBar) -> None:
        self.status_bar_obj = bar
        bar.parent_w = self
        self.child_widgets.append(bar)

    def statusBar(self) -> QStatusBar:
        sb_opt: QStatusBar | None = self.status_bar_obj
        if sb_opt is None:
            sb: QStatusBar = QStatusBar(self)
            self.status_bar_obj = sb
            return sb
        return sb_opt


class QFrame(QWidget):
    NoFrame = 0
    Box = 1
    Panel = 2
    HLine = 4
    VLine = 5
    StyledPanel = 6

    _frame_shape: int

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent, "frame")
        self.bg_rgb = (30, 41, 59)
        self.has_bg = True
        self._frame_shape = 0

    def setFrameShape(self, shape: int) -> None:
        self._frame_shape = shape


class QLabel(QWidget):
    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent, "label")
        self.text_str = text
        self.has_bg = False

    def setText(self, text: str) -> None:
        self.text_str = text

    def text(self) -> str:
        return self.text_str

    def setIcon(self, icon: QIcon) -> None:
        _i: QIcon = icon

    def setIconSize(self, size: QSize) -> None:
        _s: QSize = size

    def setAlignment(self, align: int) -> None:
        self.alignment = align

    def setWordWrap(self, wrap: bool) -> None:
        _w: bool = wrap
        return

    def setPixmap(self, pixmap: QPixmap) -> None:
        _p: QPixmap = pixmap


class QPushButton(QWidget):
    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent, "button")
        self.text_str = text
        self.bg_rgb = (59, 130, 246)
        self.fg_rgb = (255, 255, 255)
        self.font_obj = QFont("Lucida Sans Unicode", 12, True)
        self.has_bg = True

    def setText(self, text: str) -> None:
        self.text_str = text

    def text(self) -> str:
        return self.text_str

    def setIcon(self, icon: QIcon) -> None:
        self.icon_obj = icon

    def setIconSize(self, size: QSize) -> None:
        if size.width() > 0:
            self.icon_w = size.width()
        if size.height() > 0:
            self.icon_h = size.height()


class QLineEdit(QWidget):
    Normal = 0
    NoEcho = 1
    Password = 2
    PasswordEchoOnEdit = 3

    textEdited: _QSignal

    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent, "lineedit")
        self.text_str = text
        self.bg_rgb = (15, 23, 42)
        self.fg_rgb = (248, 250, 252)
        self.has_bg = True
        self.textEdited = _QSignal()

    def setText(self, text: str) -> None:
        self.text_str = text

    def text(self) -> str:
        return self.text_str

    def setIcon(self, icon: QIcon) -> None:
        _i: QIcon = icon

    def setIconSize(self, size: QSize) -> None:
        _s: QSize = size

    def setPlaceholderText(self, text: str) -> None:
        self.placeholder = text

    def clear(self) -> None:
        self.text_str = ""

    def setClearButtonEnabled(self, enabled: bool) -> None:
        _e: bool = enabled

    def selectAll(self) -> None:
        return

    def setEchoMode(self, mode: int) -> None:
        self.echo_password = mode == 2

    def setMaxLength(self, length: int) -> None:
        _n: int = length


class QTextEdit(QWidget):
    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent, "textedit")
        self.text_str = text
        self.bg_rgb = (15, 23, 42)
        self.fg_rgb = (248, 250, 252)
        self.has_bg = True

    def setPlainText(self, text: str) -> None:
        self.text_str = text

    def toPlainText(self) -> str:
        return self.text_str

    def append(self, text: str) -> None:
        if len(self.text_str) > 0:
            self.text_str = self.text_str + "\n" + text
        else:
            self.text_str = text

    def clear(self) -> None:
        self.text_str = ""

    def moveCursor(self, op: int) -> None:
        _o: int = op

    def textCursor(self) -> QTextCursor:
        return QTextCursor()

    def setTextCursor(self, cursor: QTextCursor) -> None:
        _c: QTextCursor = cursor

    def ensureCursorVisible(self) -> None:
        return

    def setReadOnly(self, val: bool) -> None:
        self.read_only = val

    def isReadOnly(self) -> bool:
        return self.read_only

    def setPlaceholderText(self, text: str) -> None:
        self.placeholder = text


class QCheckBox(QWidget):
    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent, "checkbox")
        self.text_str = text
        self.has_bg = False

    def isChecked(self) -> bool:
        return self.checked

    def setChecked(self, val: bool) -> None:
        self.checked = val

    def text(self) -> str:
        return self.text_str

    def setIcon(self, icon: QIcon) -> None:
        _i: QIcon = icon

    def setIconSize(self, size: QSize) -> None:
        _s: QSize = size


class QRadioButton(QWidget):
    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent, "radio")
        self.text_str = text
        self.has_bg = False

    def isChecked(self) -> bool:
        return self.checked

    def setChecked(self, val: bool) -> None:
        self.checked = val

    def text(self) -> str:
        return self.text_str

    def setIcon(self, icon: QIcon) -> None:
        _i: QIcon = icon

    def setIconSize(self, size: QSize) -> None:
        _s: QSize = size


class QSlider(QWidget):
    sliderPressed: _QSignal
    sliderReleased: _QSignal

    def __init__(
        self, orientation: int = 1, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent, "slider")
        self.orientation = orientation
        self.bg_rgb = (51, 65, 85)
        self.accent_rgb = (59, 130, 246)
        self.has_bg = True
        self.sliderPressed = _QSignal()
        self.sliderReleased = _QSignal()

    def minimum(self) -> int:
        return self.num_min

    def maximum(self) -> int:
        return self.num_max

    def setRange(self, lo: int, hi: int) -> None:
        self.num_min = lo
        self.num_max = hi if hi > lo else lo + 1

    def setMinimum(self, lo: int) -> None:
        self.num_min = lo

    def setMaximum(self, hi: int) -> None:
        self.num_max = hi if hi > self.num_min else self.num_min + 1

    def setValue(self, val: int) -> None:
        v: int = val
        if v < self.num_min:
            v = self.num_min
        elif v > self.num_max:
            v = self.num_max
        self.num_val = v

    def value(self) -> int:
        return self.num_val

    def setSuffix(self, suffix: str) -> None:
        self.fmt_str = suffix


class QProgressBar(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent, "progressbar")
        self.bg_rgb = (51, 65, 85)
        self.accent_rgb = (34, 197, 94)
        self.has_bg = True

    def setRange(self, lo: int, hi: int) -> None:
        self.num_min = lo
        self.num_max = hi if hi > lo else lo + 1

    def setMinimum(self, lo: int) -> None:
        self.num_min = lo

    def setMaximum(self, hi: int) -> None:
        self.num_max = hi if hi > self.num_min else self.num_min + 1

    def setValue(self, val: int) -> None:
        v: int = val
        if v < self.num_min:
            v = self.num_min
        elif v > self.num_max:
            v = self.num_max
        self.num_val = v

    def value(self) -> int:
        return self.num_val

    def setSuffix(self, suffix: str) -> None:
        self.fmt_str = suffix

    def setFormat(self, fmt: str) -> None:
        self.fmt_str = fmt


class QComboBox(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent, "combobox")
        self.bg_rgb = (30, 41, 59)
        self.has_bg = True

    def addItem(self, text: str, user_data: str = "") -> None:
        self.combo_items.append(text)
        self.combo_data.append(user_data)
        if self.combo_idx < 0:
            self.combo_idx = 0

    def addItems(self, items: list[str]) -> None:
        for it in items:
            self.addItem(it)

    def currentData(self) -> str:
        if 0 <= self.combo_idx < len(self.combo_data):
            return self.combo_data[self.combo_idx]
        return ""

    def currentIndex(self) -> int:
        return self.combo_idx

    def setCurrentIndex(self, idx: int) -> None:
        if 0 <= idx < len(self.combo_items):
            self.combo_idx = idx

    def setCurrentText(self, text: str) -> None:
        i: int = 0
        while i < len(self.combo_items):
            if self.combo_items[i] == text:
                self.combo_idx = i
                return
            i += 1

    def currentText(self) -> str:
        if 0 <= self.combo_idx < len(self.combo_items):
            return self.combo_items[self.combo_idx]
        return ""


class QSpinBox(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent, "spinbox")
        self.bg_rgb = (15, 23, 42)
        self.has_bg = True

    def setRange(self, lo: int, hi: int) -> None:
        self.num_min = lo
        self.num_max = hi if hi > lo else lo

    def setValue(self, val: int) -> None:
        v: int = val
        if v < self.num_min:
            v = self.num_min
        elif v > self.num_max:
            v = self.num_max
        self.num_val = v

    def value(self) -> int:
        return self.num_val

    def setSuffix(self, suffix: str) -> None:
        self.fmt_str = suffix


class QMessageBox:
    """Pure-FASM cross-platform message dialog helper."""

    Yes = 16384
    No = 65536
    Ok = 1024
    Cancel = 4194304

    @staticmethod
    def question(
        parent: QWidget | None,
        title: str,
        text: str,
        buttons: int = 81920,
        default_button: int = 65536,
    ) -> int:
        _b: int = buttons
        if os_getenv("PYFASMC_HEADLESS_DIALOG", "") == "1":
            if parent is not None:
                parent.modal_title = title
                parent.modal_text = text
            return default_button
        hwnd: int = (
            parent.win_hwnd if parent is not None and parent.win_hwnd != 0 else pg_active_hwnd()
        )
        rc: int = dlg_message_box(hwnd, title, text, 0x24)
        return 16384 if rc == 6 else 65536

    @staticmethod
    def information(parent: QWidget | None, title: str, text: str) -> int:
        if os_getenv("PYFASMC_HEADLESS_DIALOG", "") == "1":
            if parent is not None:
                parent.modal_title = title
                parent.modal_text = text
            return 0
        hwnd: int = (
            parent.win_hwnd if parent is not None and parent.win_hwnd != 0 else pg_active_hwnd()
        )
        _rc: int = dlg_message_box(hwnd, title, text, 0x40)
        return 1024

    @staticmethod
    def warning(parent: QWidget | None, title: str, text: str) -> int:
        if os_getenv("PYFASMC_HEADLESS_DIALOG", "") == "1":
            if parent is not None:
                parent.modal_title = title
                parent.modal_text = text
            return 0
        hwnd: int = (
            parent.win_hwnd if parent is not None and parent.win_hwnd != 0 else pg_active_hwnd()
        )
        _rc: int = dlg_message_box(hwnd, title, text, 0x30)
        return 1024

    @staticmethod
    def critical(parent: QWidget | None, title: str, text: str) -> int:
        if os_getenv("PYFASMC_HEADLESS_DIALOG", "") == "1":
            if parent is not None:
                parent.modal_title = title
                parent.modal_text = text
            return 0
        hwnd: int = (
            parent.win_hwnd if parent is not None and parent.win_hwnd != 0 else pg_active_hwnd()
        )
        _rc: int = dlg_message_box(hwnd, title, text, 0x10)
        return 1024


class QAbstractItemView(QWidget):
    NoSelection = 0
    SingleSelection = 1
    MultiSelection = 2
    ExtendedSelection = 3
    ScrollPerItem = 0
    ScrollPerPixel = 1
    SelectItems = 0
    SelectRows = 1
    SelectColumns = 2
    NoEditTriggers = 0

    selection_mode: int

    def __init__(self, parent: QWidget | None = None, kind: str = "itemview") -> None:
        super().__init__(parent, kind)
        self.selection_mode = 1

    def setHorizontalScrollMode(self, mode: int) -> None:
        _m: int = mode

    def setTextElideMode(self, mode: int) -> None:
        _m: int = mode

    def setIconSize(self, size: QSize) -> None:
        _s: QSize = size

    def setSpacing(self, spacing: int) -> None:
        _s: int = spacing

    def setWordWrap(self, wrap: bool) -> None:
        _w: bool = wrap

    def setHorizontalScrollBarPolicy(self, policy: int) -> None:
        _p: int = policy

    def setVerticalScrollBarPolicy(self, policy: int) -> None:
        _p: int = policy

    def setSelectionMode(self, mode: int) -> None:
        self.selection_mode = mode

    def setSelectionBehavior(self, behavior: int) -> None:
        _b: int = behavior

    def setEditTriggers(self, triggers: int) -> None:
        _t: int = triggers


class QDialog(QWidget):
    Rejected = 0
    Accepted = 1

    result_code: int

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent, "dialog")
        self.result_code = 0
        self.win_w = 420
        self.win_h = 280

    def accept(self) -> None:
        self.result_code = 1
        self.closed = True

    def reject(self) -> None:
        self.result_code = 0
        self.closed = True

    def done(self, code: int) -> None:
        self.result_code = code
        self.closed = True

    def result(self) -> int:
        return self.result_code

    def exec(self) -> int:
        return self.result_code


def _qt_filter_to_win32(filter_str: str) -> str:
    if len(filter_str) == 0:
        return ""
    parts: list[str] = []
    for seg in filter_str.split(";;"):
        s: str = seg.strip()
        if len(s) == 0:
            continue
        lp: int = s.find("(")
        rp: int = s.rfind(")")
        if lp >= 0 and rp > lp:
            pats: str = s[lp + 1 : rp].replace(" ", ";").strip()
            if len(pats) == 0:
                pats = "*.*"
            parts.append(s + "\t" + pats)
        else:
            parts.append(s + "\t*.*")
    if len(parts) == 0:
        return ""
    return "\t".join(parts) + "\t"


class QFileDialog:
    @staticmethod
    def getOpenFileName(
        parent: QWidget | None = None,
        caption: str = "",
        directory: str = "",
        filter_str: str = "",
    ) -> tuple[str, str]:
        if os_getenv("PYFASMC_HEADLESS_DIALOG", "") == "1":
            _p: QWidget | None = parent
            _c: str = caption
            return directory, filter_str
        hwnd: int = (
            parent.win_hwnd if parent is not None and parent.win_hwnd != 0 else pg_active_hwnd()
        )
        path: str = dlg_open_file(
            hwnd, caption, directory, "", _qt_filter_to_win32(filter_str), False, False, ""
        )
        return path, filter_str

    @staticmethod
    def getOpenFileNames(
        parent: QWidget | None = None,
        caption: str = "",
        directory: str = "",
        filter_str: str = "",
    ) -> tuple[list[str], str]:
        if os_getenv("PYFASMC_HEADLESS_DIALOG", "") == "1":
            _p: QWidget | None = parent
            _c: str = caption
            _d: str = directory
            return [], filter_str
        hwnd: int = (
            parent.win_hwnd if parent is not None and parent.win_hwnd != 0 else pg_active_hwnd()
        )
        raw: str = dlg_open_file(
            hwnd, caption, directory, "", _qt_filter_to_win32(filter_str), True, False, ""
        )
        if len(raw) == 0:
            return [], filter_str
        out: list[str] = []
        for it in raw.split("\n"):
            if len(it) > 0:
                out.append(it)
        return out, filter_str

    @staticmethod
    def getSaveFileName(
        parent: QWidget | None = None,
        caption: str = "",
        directory: str = "",
        filter_str: str = "",
    ) -> tuple[str, str]:
        if os_getenv("PYFASMC_HEADLESS_DIALOG", "") == "1":
            _p: QWidget | None = parent
            _c: str = caption
            return directory, filter_str
        hwnd: int = (
            parent.win_hwnd if parent is not None and parent.win_hwnd != 0 else pg_active_hwnd()
        )
        path: str = dlg_open_file(
            hwnd, caption, "", directory, _qt_filter_to_win32(filter_str), False, True, ""
        )
        return path, filter_str

    @staticmethod
    def getExistingDirectory(
        parent: QWidget | None = None, caption: str = "", directory: str = ""
    ) -> str:
        if os_getenv("PYFASMC_HEADLESS_DIALOG", "") == "1":
            _p: QWidget | None = parent
            _c: str = caption
            return directory
        hwnd: int = (
            parent.win_hwnd if parent is not None and parent.win_hwnd != 0 else pg_active_hwnd()
        )
        return dlg_pick_folder(hwnd, caption, directory)


class QInputDialog:
    @staticmethod
    def getText(
        parent: QWidget | None, title: str, label: str, text: str = ""
    ) -> tuple[str, bool]:
        _p: QWidget | None = parent
        _t: str = title
        _l: str = label
        return text, False

    @staticmethod
    def getInt(
        parent: QWidget | None, title: str, label: str, value: int = 0
    ) -> tuple[int, bool]:
        _p: QWidget | None = parent
        _t: str = title
        _l: str = label
        return value, False


class QGroupBox(QWidget):
    def __init__(self, title: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent, "groupbox")
        self.text_str = title
        self.bg_rgb = (30, 41, 59)
        self.has_bg = True

    def setTitle(self, title: str) -> None:
        self.text_str = title

    def title(self) -> str:
        return self.text_str


class QHeaderView:
    Interactive = 0
    Stretch = 1
    Fixed = 2
    ResizeToContents = 3

    stretch_last: bool
    is_visible: bool
    default_sz: int
    modes: dict[int, int]

    def __init__(self) -> None:
        self.stretch_last = True
        self.is_visible = True
        self.default_sz = 28
        self.modes = {}

    def setSectionResizeMode(self, col: int, mode: int) -> None:
        self.modes[col] = mode

    def setStretchLastSection(self, val: bool) -> None:
        self.stretch_last = val

    def setVisible(self, val: bool) -> None:
        self.is_visible = val

    def setDefaultSectionSize(self, sz: int) -> None:
        self.default_sz = sz


class QListWidgetItem:
    text_str: str
    selected: bool
    data_map: dict[int, str]
    data_int_map: dict[int, int]
    _icon: QIcon

    def __init__(self, text: str = "") -> None:
        self.text_str = text
        self.selected = False
        self.data_map = {}
        self.data_int_map = {}
        self._icon = QIcon("")

    @staticmethod
    def from_icon_text(icon: QIcon, text: str = "") -> QListWidgetItem:
        it: QListWidgetItem = QListWidgetItem(text)
        it._icon = icon
        return it

    def icon(self) -> QIcon:
        return self._icon

    def text(self) -> str:
        return self.text_str

    def setText(self, text: str) -> None:
        self.text_str = text

    def setSelected(self, val: bool) -> None:
        self.selected = val

    def isSelected(self) -> bool:
        return self.selected

    def setData(self, role: int, value: str) -> None:
        self.data_map[role] = value

    def data(self, role: int) -> str:
        return self.data_map.get(role, "")

    def setDataInt(self, role: int, value: int) -> None:
        self.data_int_map[role] = value

    def dataInt(self, role: int) -> int | None:
        if role in self.data_int_map:
            return self.data_int_map[role]
        return None

    def setIcon(self, icon: QIcon) -> None:
        _i: QIcon = icon

    def setSizeHint(self, size: QSize) -> None:
        _s: QSize = size

    def setToolTip(self, tip: str) -> None:
        _t: str = tip

    def setTextAlignment(self, align: int) -> None:
        _a: int = align


class QListWidget(QAbstractItemView):
    LeftToRight = 0
    TopToBottom = 1
    Static = 0
    Free = 1
    Fixed = 0
    Adjust = 1
    ListMode = 0
    IconMode = 1

    items_obj: list[QListWidgetItem]
    itemDoubleClicked: _QSignal
    customContextMenuRequested: _QSignal

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent, "listwidget")
        self.bg_rgb = (15, 23, 42)
        self.has_bg = True
        self.items_obj = []
        self.current_idx = -1
        self.itemDoubleClicked = _QSignal()
        self.customContextMenuRequested = _QSignal()

    def setViewMode(self, mode: int) -> None:
        _m: int = mode

    def setResizeMode(self, mode: int) -> None:
        _m: int = mode

    def setMovement(self, mode: int) -> None:
        _m: int = mode

    def setFlow(self, flow: int) -> None:
        _f: int = flow

    def setWrapping(self, enable: bool) -> None:
        _e: bool = enable

    def setGridSize(self, size: QSize) -> None:
        _s: QSize = size

    def setCurrentItem(self, item: QListWidgetItem | None) -> None:
        if item is None:
            self.current_idx = -1
            return
        i: int = 0
        while i < len(self.items_obj):
            if self.items_obj[i].text_str == item.text_str:
                self.current_idx = i
                return
            i += 1

    def addItem(self, text: str) -> None:
        self.items_obj.append(QListWidgetItem(text))
        self.list_items.append(text)
        if self.current_idx < 0:
            self.current_idx = 0

    def addItemObj(self, item: QListWidgetItem) -> None:
        self.items_obj.append(item)
        self.list_items.append(item.text_str)
        if self.current_idx < 0:
            self.current_idx = 0

    def item(self, row: int) -> QListWidgetItem | None:
        if 0 <= row < len(self.items_obj):
            return self.items_obj[row]
        return None

    def itemAt(self, pt: QPoint) -> QListWidgetItem | None:
        _p: QPoint = pt
        return None

    def count(self) -> int:
        return len(self.items_obj)

    def clear(self) -> None:
        self.items_obj = []
        self.list_items = []
        self.current_idx = -1

    def currentRow(self) -> int:
        return self.current_idx

    def setCurrentRow(self, row: int) -> None:
        if -1 <= row < len(self.items_obj):
            self.current_idx = row

    def currentItem(self) -> QListWidgetItem | None:
        return self.item(self.current_idx)

    def takeItem(self, row: int) -> QListWidgetItem | None:
        if 0 <= row < len(self.items_obj):
            it: QListWidgetItem = self.items_obj.pop(row)
            self.list_items.pop(row)
            if self.current_idx >= len(self.items_obj):
                self.current_idx = len(self.items_obj) - 1
            return it
        return None


class QMenu(QWidget):
    menu_actions: list[QAction]
    triggered: _QSignal

    def __init__(self, title: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent, "menu")
        self.text_str = title
        self.menu_actions = []
        self.triggered = _QSignal()
        self.visible = False

    def title(self) -> str:
        return self.text_str

    def setTitle(self, title: str) -> None:
        self.text_str = title

    def addAction(self, action: QAction) -> None:
        self.menu_actions.append(action)

    def addActionText(self, text: str) -> QAction:
        act: QAction = QAction(text)
        self.menu_actions.append(act)
        return act

    def addSeparator(self) -> None:
        self.menu_actions.append(QAction("---"))

    def addMenu(self, title: str) -> QMenu:
        sub: QMenu = QMenu(title, self)
        return sub

    def exec(self, pos: QPoint | None = None) -> QAction | None:
        _p: QPoint | None = pos
        return None

    def actions(self) -> list[QAction]:
        return self.menu_actions

    def clear(self) -> None:
        self.menu_actions = []


class QPlainTextEdit(QTextEdit):
    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        super().__init__(text, parent)

    def appendPlainText(self, text: str) -> None:
        self.append(text)

    def setPlaceholderText(self, text: str) -> None:
        self.placeholder = text

    def setReadOnly(self, val: bool) -> None:
        self.read_only = val

    def isReadOnly(self) -> bool:
        return self.read_only

    def setTabStopDistance(self, distance: float) -> None:
        _d: float = distance


class QScrollArea(QWidget):
    inner_w: QWidget | None
    resizable: bool

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent, "scrollarea")
        self.inner_w = None
        self.resizable = True
        self.has_bg = False

    def setWidget(self, w: QWidget) -> None:
        self.inner_w = w
        w.parent_w = self
        self.child_widgets = [w]

    def widget(self) -> QWidget | None:
        return self.inner_w

    def setWidgetResizable(self, val: bool) -> None:
        self.resizable = val

    def setHorizontalScrollBarPolicy(self, policy: int) -> None:
        _p: int = policy

    def setVerticalScrollBarPolicy(self, policy: int) -> None:
        _p: int = policy


class QSplitter(QWidget):
    def __init__(self, orientation: int = 1, parent: QWidget | None = None) -> None:
        super().__init__(parent, "splitter")
        self.orientation = orientation
        self.has_bg = False

    def addWidget(self, w: QWidget) -> None:
        w.parent_w = self
        self.child_widgets.append(w)

    def setChildrenCollapsible(self, enable: bool) -> None:
        _e: bool = enable

    def count(self) -> int:
        return len(self.child_widgets)

    def widget(self, idx: int) -> QWidget | None:
        if 0 <= idx < len(self.child_widgets):
            return self.child_widgets[idx]
        return None

    def setSizes(self, sizes: list[int]) -> None:
        self.splitter_sizes = sizes

    def setStretchFactor(self, index: int, stretch: int) -> None:
        while len(self.splitter_stretches) <= index:
            self.splitter_stretches.append(0)
        self.splitter_stretches[index] = stretch


class QStackedWidget(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent, "stacked")
        self.current_idx = 0
        self.has_bg = False

    def addWidget(self, w: QWidget) -> int:
        w.parent_w = self
        idx: int = len(self.child_widgets)
        w.visible = idx == self.current_idx
        self.child_widgets.append(w)
        return idx

    def count(self) -> int:
        return len(self.child_widgets)

    def currentIndex(self) -> int:
        return self.current_idx

    def setCurrentIndex(self, idx: int) -> None:
        if 0 <= idx < len(self.child_widgets):
            self.current_idx = idx
            i: int = 0
            while i < len(self.child_widgets):
                self.child_widgets[i].visible = i == idx
                i += 1

    def setCurrentWidget(self, w: QWidget) -> None:
        i: int = 0
        while i < len(self.child_widgets):
            if self.child_widgets[i]._obj_id == w._obj_id:
                self.setCurrentIndex(i)
                return
            i += 1

    def currentWidget(self) -> QWidget | None:
        if 0 <= self.current_idx < len(self.child_widgets):
            return self.child_widgets[self.current_idx]
        return None


class QTabBar(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent, "tabbar")
        self.bg_rgb = (15, 23, 42)
        self.has_bg = True
        self.current_idx = 0

    def addTab(self, label: str) -> int:
        idx: int = len(self.tab_labels)
        self.tab_labels.append(label)
        return idx

    def count(self) -> int:
        return len(self.tab_labels)

    def currentIndex(self) -> int:
        return self.current_idx

    def setCurrentIndex(self, idx: int) -> None:
        if 0 <= idx < len(self.tab_labels):
            self.current_idx = idx

    def tabText(self, idx: int) -> str:
        if 0 <= idx < len(self.tab_labels):
            return self.tab_labels[idx]
        return ""

    def setTabText(self, idx: int, text: str) -> None:
        if 0 <= idx < len(self.tab_labels):
            self.tab_labels[idx] = text


class QTabWidget(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent, "tabwidget")
        self.bg_rgb = (15, 23, 42)
        self.has_bg = True
        self.current_idx = 0

    def addTab(self, page: QWidget, label: str) -> int:
        page.parent_w = self
        idx: int = len(self.tab_pages)
        page.visible = idx == self.current_idx
        self.tab_pages.append(page)
        self.tab_labels.append(label)
        self.child_widgets.append(page)
        return idx

    def addTabIcon(self, page: QWidget, icon: QIcon, label: str) -> int:
        _ic: QIcon = icon
        return self.addTab(page, label)

    def count(self) -> int:
        return len(self.tab_pages)

    def currentIndex(self) -> int:
        return self.current_idx

    def setCurrentIndex(self, idx: int) -> None:
        if 0 <= idx < len(self.tab_pages):
            self.current_idx = idx
            i: int = 0
            while i < len(self.tab_pages):
                self.tab_pages[i].visible = i == idx
                i += 1

    def widget(self, idx: int) -> QWidget | None:
        if 0 <= idx < len(self.tab_pages):
            return self.tab_pages[idx]
        return None

    def tabText(self, idx: int) -> str:
        if 0 <= idx < len(self.tab_labels):
            return self.tab_labels[idx]
        return ""

    def setTabText(self, idx: int, label: str) -> None:
        if 0 <= idx < len(self.tab_labels):
            self.tab_labels[idx] = label

    def removeTab(self, idx: int) -> None:
        if 0 <= idx < len(self.tab_pages):
            self.tab_pages.pop(idx)
            self.tab_labels.pop(idx)
            self.child_widgets.pop(idx)
            if self.current_idx >= len(self.tab_pages):
                self.current_idx = len(self.tab_pages) - 1


class QTableWidgetItem:
    text_str: str
    selected: bool
    data_map: dict[int, str]
    data_int_map: dict[int, int]

    def __init__(self, text: str = "") -> None:
        self.text_str = text
        self.selected = False
        self.data_map = {}
        self.data_int_map = {}

    def text(self) -> str:
        return self.text_str

    def setText(self, text: str) -> None:
        self.text_str = text

    def setSelected(self, val: bool) -> None:
        self.selected = val

    def isSelected(self) -> bool:
        return self.selected

    def setIcon(self, icon: QIcon) -> None:
        _i: QIcon = icon

    def setForeground(self, brush: QBrush) -> None:
        _b: QBrush = brush

    def setTextAlignment(self, align: int) -> None:
        _a: int = align

    def setData(self, role: int, value: str) -> None:
        self.data_map[role] = value

    def data(self, role: int) -> str:
        return self.data_map.get(role, "")

    def setDataInt(self, role: int, value: int) -> None:
        self.data_int_map[role] = value

    def dataInt(self, role: int) -> int | None:
        if role in self.data_int_map:
            return self.data_int_map[role]
        return None

    def __lt__(self, other: QTableWidgetItem) -> bool:
        return self.text_str < other.text_str


class _QModelIndex:
    _row: int
    _col: int

    def __init__(self, row: int, col: int) -> None:
        self._row = row
        self._col = col

    def row(self) -> int:
        return self._row

    def column(self) -> int:
        return self._col


class QTableWidget(QAbstractItemView):
    items_grid: list[QTableWidgetItem]
    hdr_view: QHeaderView
    vert_hdr: QHeaderView
    cell_widgets: dict[int, QWidget]
    hidden_rows: dict[int, bool]
    sorting_on: bool
    cellDoubleClicked: _QSignal
    customContextMenuRequested: _QSignal

    def __init__(self, rows: int = 0, cols: int = 0, parent: QWidget | None = None) -> None:
        super().__init__(parent, "tablewidget")
        self.bg_rgb = (15, 23, 42)
        self.has_bg = True
        self.hdr_view = QHeaderView()
        self.vert_hdr = QHeaderView()
        self.cell_widgets = {}
        self.hidden_rows = {}
        self.sorting_on = False
        self.cellDoubleClicked = _QSignal()
        self.customContextMenuRequested = _QSignal()
        self.items_grid = []
        self.current_idx = -1
        self.table_rows = rows if rows > 0 else 0
        self.table_cols = cols if cols > 0 else 0
        self._realloc_grid()

    def _realloc_grid(self) -> None:
        total: int = self.table_rows * self.table_cols
        cells: list[str] = []
        objs: list[QTableWidgetItem] = []
        i: int = 0
        while i < total:
            cells.append("")
            objs.append(QTableWidgetItem(""))
            i += 1
        self.table_cells = cells
        self.items_grid = objs
        self.cell_widgets = {}
        self.hidden_rows = {}

    def setRowCount(self, rows: int) -> None:
        self.table_rows = rows if rows > 0 else 0
        self._realloc_grid()

    def setColumnCount(self, cols: int) -> None:
        self.table_cols = cols if cols > 0 else 0
        self._realloc_grid()

    def rowCount(self) -> int:
        return self.table_rows

    def columnCount(self) -> int:
        return self.table_cols

    def insertRow(self, row: int) -> None:
        r: int = row
        if r < 0:
            r = 0
        if r > self.table_rows:
            r = self.table_rows
        pos: int = r * self.table_cols
        c: int = 0
        while c < self.table_cols:
            self.table_cells.insert(pos + c, "")
            self.items_grid.insert(pos + c, QTableWidgetItem(""))
            c += 1
        self.table_rows += 1

    def setHorizontalHeaderLabels(self, labels: list[str]) -> None:
        self.table_headers = labels

    def horizontalHeader(self) -> QHeaderView:
        return self.hdr_view

    def verticalHeader(self) -> QHeaderView:
        return self.vert_hdr

    def setAlternatingRowColors(self, enable: bool) -> None:
        _e: bool = enable

    def setShowGrid(self, show: bool) -> None:
        _s: bool = show

    def setSortingEnabled(self, enable: bool) -> None:
        self.sorting_on = enable

    def sortItems(self, col: int, order: int = 0) -> None:
        _c: int = col
        _o: int = order

    def setColumnWidth(self, col: int, width: int) -> None:
        if col >= 0 and width > 0:
            self.col_widths[col] = width

    def setRowHidden(self, row: int, hide: bool) -> None:
        if 0 <= row < self.table_rows:
            self.hidden_rows[row] = hide

    def setCellWidget(self, row: int, col: int, widget: QWidget) -> None:
        if 0 <= row < self.table_rows and 0 <= col < self.table_cols:
            self.cell_widgets[row * 10000 + col] = widget

    def cellWidget(self, row: int, col: int) -> QWidget | None:
        key: int = row * 10000 + col
        if key in self.cell_widgets:
            return self.cell_widgets[key]
        return None

    def viewport(self) -> QWidget:
        return self

    def selectedIndexes(self) -> list[_QModelIndex]:
        out: list[_QModelIndex] = []
        r: int = 0
        while r < self.table_rows:
            c: int = 0
            while c < self.table_cols:
                if self.items_grid[r * self.table_cols + c].selected:
                    out.append(_QModelIndex(r, c))
                c += 1
            r += 1
        return out

    def scrollToBottom(self) -> None:
        return

    def setItem(self, row: int, col: int, item: QTableWidgetItem) -> None:
        if 0 <= row < self.table_rows and 0 <= col < self.table_cols:
            idx: int = row * self.table_cols + col
            self.items_grid[idx] = item
            self.table_cells[idx] = item.text_str

    def item(self, row: int, col: int) -> QTableWidgetItem | None:
        if 0 <= row < self.table_rows and 0 <= col < self.table_cols:
            return self.items_grid[row * self.table_cols + col]
        return None

    def setCellText(self, row: int, col: int, text: str) -> None:
        if 0 <= row < self.table_rows and 0 <= col < self.table_cols:
            idx: int = row * self.table_cols + col
            self.items_grid[idx].text_str = text
            self.table_cells[idx] = text

    def cellText(self, row: int, col: int) -> str:
        if 0 <= row < self.table_rows and 0 <= col < self.table_cols:
            return self.table_cells[row * self.table_cols + col]
        return ""

    def clearContents(self) -> None:
        self._realloc_grid()


class QToolButton(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent, "toolbutton")
        self.bg_rgb = (51, 65, 85)
        self.fg_rgb = (241, 245, 249)
        self.has_bg = True

    def setText(self, text: str) -> None:
        self.text_str = text

    def text(self) -> str:
        return self.text_str

    def setIcon(self, icon: QIcon) -> None:
        self.icon_obj = icon

    def setIconSize(self, size: QSize) -> None:
        if size.width() > 0:
            self.icon_w = size.width()
        if size.height() > 0:
            self.icon_h = size.height()

    def setToolTip(self, tip: str) -> None:
        self.tooltip_str = tip

    def toolTip(self) -> str:
        return self.tooltip_str

    def setCheckable(self, val: bool) -> None:
        self.checkable = val

    def isChecked(self) -> bool:
        return self.checked

    def setChecked(self, val: bool) -> None:
        self.checked = val


class QTreeWidgetItem:
    cols: list[str]
    children_list: list[QTreeWidgetItem]
    expanded: bool

    def __init__(self, text: str = "") -> None:
        self.cols = [text]
        self.children_list = []
        self.expanded = True

    def text(self, col: int = 0) -> str:
        if 0 <= col < len(self.cols):
            return self.cols[col]
        return ""

    def setText(self, col: int, val: str) -> None:
        while len(self.cols) <= col:
            self.cols.append("")
        self.cols[col] = val

    def addChild(self, child: QTreeWidgetItem) -> None:
        self.children_list.append(child)

    def child(self, idx: int) -> QTreeWidgetItem | None:
        if 0 <= idx < len(self.children_list):
            return self.children_list[idx]
        return None

    def childCount(self) -> int:
        return len(self.children_list)

    def setExpanded(self, val: bool) -> None:
        self.expanded = val

    def isExpanded(self) -> bool:
        return self.expanded


def _flatten_tree_items(node: QTreeWidgetItem, depth: int, out: list[str]) -> None:
    prefix: str = ""
    d: int = 0
    while d < depth:
        prefix = prefix + "  "
        d += 1
    glyph: str = ""
    if len(node.children_list) > 0:
        glyph = "v " if node.expanded else "> "
    out.append(prefix + glyph + node.text(0))
    if node.expanded:
        for ch in node.children_list:
            _flatten_tree_items(ch, depth + 1, out)


class QTreeWidget(QAbstractItemView):
    top_items: list[QTreeWidgetItem]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent, "treewidget")
        self.bg_rgb = (15, 23, 42)
        self.has_bg = True
        self.top_items = []

    def setHeaderLabels(self, labels: list[str]) -> None:
        self.tree_headers = labels

    def addTopLevelItem(self, item: QTreeWidgetItem) -> None:
        self.top_items.append(item)
        self._sync_lines()

    def _sync_lines(self) -> None:
        lines: list[str] = []
        for it in self.top_items:
            _flatten_tree_items(it, 0, lines)
        self.tree_items = lines

    def topLevelItemCount(self) -> int:
        return len(self.top_items)

    def topLevelItem(self, idx: int) -> QTreeWidgetItem | None:
        if 0 <= idx < len(self.top_items):
            return self.top_items[idx]
        return None

    def clear(self) -> None:
        self.top_items = []
        self.tree_items = []

    def expandAll(self) -> None:
        for it in self.top_items:
            it.expanded = True
        self._sync_lines()

    def collapseAll(self) -> None:
        for it in self.top_items:
            it.expanded = False
        self._sync_lines()


def _emit_sig(root: QWidget, sig: _QSignal, arg: str) -> None:
    for cid in sig.slot_ids:
        root._dispatch_cb(cid, arg)


def _push_clip(surf: Surface, x: int, y: int, w: int, h: int) -> tuple[bool, Rect]:
    had: bool = surf._has_clip
    prev: Rect = surf.get_clip()
    x0: int = x
    y0: int = y
    x1: int = x + w
    y1: int = y + h
    if had:
        if prev.x > x0:
            x0 = prev.x
        if prev.y > y0:
            y0 = prev.y
        if prev.x + prev.w < x1:
            x1 = prev.x + prev.w
        if prev.y + prev.h < y1:
            y1 = prev.y + prev.h
    nw: int = x1 - x0 if x1 > x0 else 0
    nh: int = y1 - y0 if y1 > y0 else 0
    surf.set_clip(Rect(x0, y0, nw, nh))
    return had, prev


def _pop_clip(surf: Surface, had: bool, prev: Rect) -> None:
    if had:
        surf.set_clip(prev)
    else:
        surf.set_clip(None)


def _render_cached_text(
    surf: Surface,
    w: QWidget,
    text: str,
    x: int,
    y: int,
    bw: int,
    bh: int,
    rgb: tuple[int, int, int],
    h_align: str,
    v_align: str,
) -> None:
    if len(text) == 0 or bw <= 0 or bh <= 0:
        return
    key: str = (
        text
        + "|"
        + str(rgb[0])
        + ","
        + str(rgb[1])
        + ","
        + str(rgb[2])
        + "|"
        + str(w.font_obj.pt_size)
        + "|"
        + ("1" if w.font_obj.is_bold else "0")
    )
    if key != w.cache_key:
        for old_s in w.cache_surfs:
            pg_surf_free(old_s.handle)
        f: Font = w.font_obj.to_font()
        lines: list[str] = text.split("\n")
        surfs: list[Surface] = []
        ws: list[int] = []
        hs: list[int] = []
        tot_h: int = 0
        for ln in lines:
            if len(ln) == 0:
                surfs.append(Surface(1, 1))
                ws.append(0)
                hs.append(w.font_obj.pt_size + 4)
                tot_h += w.font_obj.pt_size + 4
            else:
                ls: Surface = f.render(ln, rgb[0], rgb[1], rgb[2])
                surfs.append(ls)
                ws.append(ls.width)
                hs.append(ls.height + 2)
                tot_h += ls.height + 2
        w.cache_surfs = surfs
        w.cache_ws = ws
        w.cache_hs = hs
        w.cache_tot_h = tot_h
        w.cache_key = key
    cy: int = y
    if v_align == "top":
        cy = y
    elif v_align == "bottom":
        cy = y + bh - w.cache_tot_h
    else:
        cy = y + (bh - w.cache_tot_h) // 2
    had_c, prev_c = _push_clip(surf, x, y, bw, bh)
    i: int = 0
    while i < len(w.cache_surfs):
        if w.cache_ws[i] > 0:
            lx: int = x
            if h_align == "right":
                lx = x + bw - w.cache_ws[i]
            elif h_align == "center":
                lx = x + (bw - w.cache_ws[i]) // 2
            surf.blit(w.cache_surfs[i], lx, cy)
        cy += w.cache_hs[i]
        i += 1
    _pop_clip(surf, had_c, prev_c)


def _draw_text_temp(
    surf: Surface,
    font_obj: QFont,
    text: str,
    x: int,
    y: int,
    bw: int,
    bh: int,
    rgb: tuple[int, int, int],
    h_align: str,
) -> None:
    if len(text) == 0 or bw <= 0 or bh <= 0:
        return
    f: Font = font_obj.to_font()
    ts: Surface = f.render(text, rgb[0], rgb[1], rgb[2])
    lx: int = x
    if h_align == "center":
        lx = x + (bw - ts.width) // 2
    elif h_align == "right":
        lx = x + bw - ts.width
    ly: int = y + (bh - ts.height) // 2
    had_c, prev_c = _push_clip(surf, x, y, bw, bh)
    surf.blit(ts, lx, ly)
    _pop_clip(surf, had_c, prev_c)
    pg_surf_free(ts.handle)


def _downscale_surface(src: Surface, dw: int, dh: int) -> Surface:
    out: Surface = Surface(dw, dh)
    if src.width == dw * 2 and src.height == dh * 2:
        yy: int = 0
        while yy < dh:
            sy: int = yy * 2
            xx: int = 0
            while xx < dw:
                sx: int = xx * 2
                r0, g0, b0, a0 = src.get_at_rgba(sx, sy)
                r1, g1, b1, a1 = src.get_at_rgba(sx + 1, sy)
                r2, g2, b2, a2 = src.get_at_rgba(sx, sy + 1)
                r3, g3, b3, a3 = src.get_at_rgba(sx + 1, sy + 1)
                sa: int = a0 + a1 + a2 + a3
                if sa > 0:
                    nr: int = (r0 * a0 + r1 * a1 + r2 * a2 + r3 * a3) // sa
                    ng: int = (g0 * a0 + g1 * a1 + g2 * a2 + g3 * a3) // sa
                    nb: int = (b0 * a0 + b1 * a1 + b2 * a2 + b3 * a3) // sa
                    out.set_at_rgba(xx, yy, nr, ng, nb, sa // 4)
                else:
                    out.set_at_rgba(xx, yy, 0, 0, 0, 0)
                xx += 1
            yy += 1
        return out
    yy2: int = 0
    while yy2 < dh:
        sy2: int = (yy2 * src.height) // dh
        xx2: int = 0
        while xx2 < dw:
            sx2: int = (xx2 * src.width) // dw
            rr, gg, bb, aa = src.get_at_rgba(sx2, sy2)
            out.set_at_rgba(xx2, yy2, rr, gg, bb, aa)
            xx2 += 1
        yy2 += 1
    return out


def _get_icon_surface(icon: QIcon, pm: QPixmap) -> Surface | None:
    if pm.surf is None:
        return None
    if pm.dpr <= 1.0:
        return pm.surf
    tw: int = int(float(pm.w) / pm.dpr)
    th: int = int(float(pm.h) / pm.dpr)
    if tw < 1:
        tw = 1
    if th < 1:
        th = 1
    if icon._disp_surf is None or icon._disp_w != tw or icon._disp_h != th:
        if icon._disp_surf is not None:
            pg_surf_free(icon._disp_surf.handle)
        icon._disp_surf = _downscale_surface(pm.surf, tw, th)
        icon._disp_w = tw
        icon._disp_h = th
    return icon._disp_surf


def _is_expanding_kind(kind: str) -> bool:
    return kind in (
        "textedit",
        "scrollarea",
        "listwidget",
        "tablewidget",
        "treewidget",
        "splitter",
        "tabwidget",
        "stacked",
        "graphicsview",
        "videowidget",
    )


def _apply_fixed_meas(w: QWidget) -> None:
    if w.fixed_w > 0:
        w.meas_w = w.fixed_w
    if w.fixed_h > 0:
        w.meas_h = w.fixed_h


def _measure_widget(w: QWidget) -> None:
    if w.kind == "label":
        if len(w.text_str) > 0:
            f: Font = w.font_obj.to_font()
            parts_l: list[str] = w.text_str.split("\n")
            max_tw: int = 0
            tot_th: int = 0
            for pl in parts_l:
                if len(pl) > 0:
                    tw_p, th_p = f.size_of(pl)
                    if tw_p > max_tw:
                        max_tw = tw_p
                    tot_th += th_p + 2
                else:
                    tot_th += w.font_obj.pt_size + 4
            w.meas_w = max_tw + 12
            w.meas_h = tot_th + 6
        else:
            w.meas_w = 10
            w.meas_h = w.font_obj.pt_size + 8
        _apply_fixed_meas(w)
        return
    if w.kind == "button":
        f_b: Font = w.font_obj.to_font()
        has_ic_b: bool = w.icon_obj is not None and w.icon_obj.pm is not None
        if len(w.text_str) > 0:
            tw_b, th_b = f_b.size_of(w.text_str)
            w.meas_w = tw_b + 24 + (w.icon_w + 6 if has_ic_b else 0)
            bh_n: int = th_b + 14
            if has_ic_b and w.icon_h + 12 > bh_n:
                bh_n = w.icon_h + 12
            w.meas_h = bh_n if bh_n > 32 else 32
        elif has_ic_b:
            w.meas_w = w.icon_w + 16 if w.icon_w + 16 > 34 else 34
            w.meas_h = w.icon_h + 12 if w.icon_h + 12 > 32 else 32
        else:
            w.meas_w = 40
            w.meas_h = 32
        _apply_fixed_meas(w)
        return
    if w.kind == "toolbutton":
        f_tb: Font = w.font_obj.to_font()
        has_ic_t: bool = w.icon_obj is not None and w.icon_obj.pm is not None
        if len(w.text_str) > 0:
            tw_tb, th_tb = f_tb.size_of(w.text_str)
            w.meas_w = tw_tb + 16 + (w.icon_w + 4 if has_ic_t else 0)
            w.meas_h = th_tb + 10 if th_tb + 10 > 28 else 28
        elif has_ic_t:
            w.meas_w = w.icon_w + 12 if w.icon_w + 12 > 28 else 28
            w.meas_h = w.icon_h + 10 if w.icon_h + 10 > 28 else 28
        else:
            w.meas_w = 32
            w.meas_h = 28
        _apply_fixed_meas(w)
        return
    if w.kind == "tabbar":
        w.meas_w = 240
        w.meas_h = 32
        _apply_fixed_meas(w)
        return
    if w.kind == "listwidget":
        w.meas_w = 180
        w.meas_h = 110
        _apply_fixed_meas(w)
        return
    if w.kind == "tablewidget":
        w.meas_w = 260
        w.meas_h = 120
        _apply_fixed_meas(w)
        return
    if w.kind == "treewidget":
        w.meas_w = 220
        w.meas_h = 120
        _apply_fixed_meas(w)
        return
    if w.kind in ("tabwidget", "stacked", "splitter", "scrollarea"):
        for cw_c in w.child_widgets:
            _measure_widget(cw_c)
        w.meas_w = 260
        w.meas_h = 140
        _apply_fixed_meas(w)
        return
    if w.kind == "groupbox":
        if w.layout_obj is not None:
            w._collect_layout_widgets(w.layout_obj)
        for cw_g in w.child_widgets:
            _measure_widget(cw_g)
        if w.layout_obj is not None:
            gmw, gmh = _measure_layout_wh(w.layout_obj)
            w.meas_w = gmw + 16
            w.meas_h = gmh + 34
            _apply_fixed_meas(w)
            return
        w.meas_w = 180
        w.meas_h = 90
        _apply_fixed_meas(w)
        return
    if w.kind == "lineedit":
        w.meas_w = 140
        w.meas_h = 34
        _apply_fixed_meas(w)
        return
    if w.kind == "textedit":
        w.meas_w = 200
        w.meas_h = 100
        _apply_fixed_meas(w)
        return
    if w.kind == "checkbox" or w.kind == "radio":
        f_c: Font = w.font_obj.to_font()
        tw_c, _th_c = f_c.size_of(w.text_str) if len(w.text_str) > 0 else (40, 16)
        w.meas_w = tw_c + 30
        w.meas_h = 26
        _apply_fixed_meas(w)
        return
    if w.kind == "slider":
        w.meas_w = 140
        w.meas_h = 24
        _apply_fixed_meas(w)
        return
    if w.kind == "progressbar":
        w.meas_w = 140
        w.meas_h = 22
        _apply_fixed_meas(w)
        return
    if w.kind == "combobox":
        w.meas_w = 120
        w.meas_h = 32
        _apply_fixed_meas(w)
        return
    if w.kind == "spinbox":
        w.meas_w = 96
        w.meas_h = 32
        _apply_fixed_meas(w)
        return
    if w.kind == "statusbar":
        w.meas_w = 100
        w.meas_h = 26
        _apply_fixed_meas(w)
        return
    if w.layout_obj is not None:
        w._collect_layout_widgets(w.layout_obj)
    for cw in w.child_widgets:
        _measure_widget(cw)
    if w.layout_obj is not None:
        lmw, lmh = _measure_layout_wh(w.layout_obj)
        w.meas_w = lmw
        w.meas_h = lmh
        _apply_fixed_meas(w)
        return
    w.meas_w = 120
    w.meas_h = 80
    _apply_fixed_meas(w)


def _measure_layout_wh(lay: QLayout) -> tuple[int, int]:
    n: int = len(lay.items)
    sp_tot: int = lay.spacing * (n - 1) if n > 1 else 0
    if lay.kind == "vbox":
        mw: int = 0
        mh: int = 0
        for it in lay.items:
            if it.widget is not None:
                if it.widget.meas_w > mw:
                    mw = it.widget.meas_w
                mh += it.widget.meas_h
            elif it.sublayout is not None:
                sw, sh = _measure_layout_wh(it.sublayout)
                if sw > mw:
                    mw = sw
                mh += sh
        return mw + lay.pad_l + lay.pad_r, mh + sp_tot + lay.pad_t + lay.pad_b
    if lay.kind == "hbox":
        mw_h: int = 0
        mh_h: int = 0
        for it in lay.items:
            if it.widget is not None:
                mw_h += it.widget.meas_w
                if it.widget.meas_h > mh_h:
                    mh_h = it.widget.meas_h
            elif it.sublayout is not None:
                sw_h, sh_h = _measure_layout_wh(it.sublayout)
                mw_h += sw_h
                if sh_h > mh_h:
                    mh_h = sh_h
        return mw_h + sp_tot + lay.pad_l + lay.pad_r, mh_h + lay.pad_t + lay.pad_b
    # grid / form layout
    max_r: int = 0
    max_c: int = 0
    for it in lay.items:
        if it.row + it.row_span > max_r:
            max_r = it.row + it.row_span
        if it.col + it.col_span > max_c:
            max_c = it.col + it.col_span
    if max_r <= 0:
        max_r = 1
    if max_c <= 0:
        max_c = 1
    col_ws: list[int] = [0] * max_c
    row_hs: list[int] = [0] * max_r
    for it in lay.items:
        iw_g: int = 0
        ih_g: int = 0
        if it.widget is not None:
            iw_g = it.widget.meas_w
            ih_g = it.widget.meas_h
        elif it.sublayout is not None:
            iw_g, ih_g = _measure_layout_wh(it.sublayout)
        if it.col_span == 1 and it.col < max_c and iw_g > col_ws[it.col]:
            col_ws[it.col] = iw_g
        if it.row_span == 1 and it.row < max_r and ih_g > row_hs[it.row]:
            row_hs[it.row] = ih_g
    tot_cw: int = lay.spacing * (max_c - 1) if max_c > 1 else 0
    for cv in col_ws:
        tot_cw += cv
    tot_rh: int = lay.spacing * (max_r - 1) if max_r > 1 else 0
    for rv in row_hs:
        tot_rh += rv
    return tot_cw + lay.pad_l + lay.pad_r, tot_rh + lay.pad_t + lay.pad_b


def _measure_layout(lay: QLayout, owner: QWidget) -> None:
    mw, mh = _measure_layout_wh(lay)
    owner.meas_w = mw
    owner.meas_h = mh


def _layout_box(lay: QLayout, x: int, y: int, w: int, h: int) -> None:
    ix: int = x + lay.pad_l
    iy: int = y + lay.pad_t
    iw: int = w - lay.pad_l - lay.pad_r
    ih: int = h - lay.pad_t - lay.pad_b
    if iw < 0:
        iw = 0
    if ih < 0:
        ih = 0
    n: int = len(lay.items)
    if n == 0:
        return
    sp_tot: int = lay.spacing * (n - 1) if n > 1 else 0
    if lay.kind == "vbox":
        sub_hs: list[int] = []
        has_exp: list[bool] = []
        eff_st: list[int] = []
        any_explicit_st: bool = False
        for it in lay.items:
            if it.stretch > 0:
                any_explicit_st = True
            if it.widget is not None:
                sub_hs.append(it.widget.meas_h)
                has_exp.append(_is_expanding_kind(it.widget.kind))
                eff_st.append(it.stretch)
            elif it.sublayout is not None:
                _sw, sh_m = _measure_layout_wh(it.sublayout)
                sub_hs.append(sh_m)
                has_exp.append(False)
                eff_st.append(it.stretch)
            else:
                sub_hs.append(0)
                has_exp.append(True)
                eff_st.append(it.stretch if it.stretch > 0 else 1)
        if not any_explicit_st:
            k_e: int = 0
            while k_e < n:
                if has_exp[k_e] and eff_st[k_e] == 0:
                    eff_st[k_e] = 1
                k_e += 1
        fixed_h: int = 0
        tot_st: int = 0
        i_v: int = 0
        while i_v < n:
            if eff_st[i_v] > 0:
                tot_st += eff_st[i_v]
            else:
                fixed_h += sub_hs[i_v]
            i_v += 1
        avail_v: int = ih - sp_tot
        if avail_v < 0:
            avail_v = 0
        rem_h: int = avail_v - fixed_h
        shrink_num: int = avail_v
        shrink_den: int = fixed_h
        if rem_h < 0:
            rem_h = 0
        cy: int = iy
        i_v = 0
        while i_v < n:
            it = lay.items[i_v]
            if eff_st[i_v] > 0 and tot_st > 0:
                ch: int = (rem_h * eff_st[i_v]) // tot_st
            elif shrink_den > avail_v and shrink_den > 0:
                ch = (sub_hs[i_v] * shrink_num) // shrink_den
            else:
                ch = sub_hs[i_v]
            if it.widget is not None:
                it.widget.abs_x = ix
                it.widget.abs_y = cy
                it.widget.abs_w = iw
                it.widget.abs_h = ch
                _layout_widget(it.widget)
            elif it.sublayout is not None:
                _layout_box(it.sublayout, ix, cy, iw, ch)
            cy += ch + lay.spacing
            i_v += 1
        return
    if lay.kind == "hbox":
        sub_ws: list[int] = []
        eff_stw: list[int] = []
        fixed_w: int = 0
        tot_stw: int = 0
        i_h: int = 0
        while i_h < n:
            it = lay.items[i_h]
            if it.widget is not None:
                mw_i: int = it.widget.meas_w
                sub_ws.append(mw_i)
                eff_stw.append(it.stretch)
                if it.stretch > 0:
                    tot_stw += it.stretch
                else:
                    fixed_w += mw_i
            elif it.sublayout is not None:
                sw_m, _sh_m = _measure_layout_wh(it.sublayout)
                sub_ws.append(sw_m)
                eff_stw.append(it.stretch)
                if it.stretch > 0:
                    tot_stw += it.stretch
                else:
                    fixed_w += sw_m
            else:
                sub_ws.append(0)
                st_sp: int = it.stretch if it.stretch > 0 else 1
                eff_stw.append(st_sp)
                tot_stw += st_sp
            i_h += 1
        avail_h: int = iw - sp_tot
        if avail_h < 0:
            avail_h = 0
        rem_w: int = avail_h - fixed_w
        if rem_w < 0:
            rem_w = 0
        cx: int = ix
        i_h = 0
        while i_h < n:
            it = lay.items[i_h]
            if eff_stw[i_h] > 0 and tot_stw > 0:
                cw: int = (rem_w * eff_stw[i_h]) // tot_stw
            elif fixed_w > avail_h and fixed_w > 0:
                cw = (sub_ws[i_h] * avail_h) // fixed_w
            else:
                cw = sub_ws[i_h]
            if it.widget is not None:
                if it.widget.fixed_h > 0:
                    ch_h: int = it.widget.fixed_h if it.widget.fixed_h < ih else ih
                elif _is_expanding_kind(it.widget.kind) or it.widget.kind in (
                    "widget",
                    "frame",
                    "groupbox",
                ):
                    ch_h = ih
                else:
                    ch_h = it.widget.meas_h if it.widget.meas_h < ih else ih
                it.widget.abs_x = cx
                it.widget.abs_y = iy + (ih - ch_h) // 2
                it.widget.abs_w = cw
                it.widget.abs_h = ch_h
                _layout_widget(it.widget)
            elif it.sublayout is not None:
                _layout_box(it.sublayout, cx, iy, cw, ih)
            cx += cw + lay.spacing
            i_h += 1
        return
    # grid / form layout
    max_r: int = 0
    max_c: int = 0
    for it in lay.items:
        if it.row + it.row_span > max_r:
            max_r = it.row + it.row_span
        if it.col + it.col_span > max_c:
            max_c = it.col + it.col_span
    if max_r <= 0:
        max_r = 1
    if max_c <= 0:
        max_c = 1
    col_ws_g: list[int] = [1] * max_c
    row_hs_g: list[int] = [1] * max_r
    for it in lay.items:
        if it.widget is not None:
            if it.col_span == 1 and it.col < max_c and it.widget.meas_w > col_ws_g[it.col]:
                col_ws_g[it.col] = it.widget.meas_w
            if it.row_span == 1 and it.row < max_r and it.widget.meas_h > row_hs_g[it.row]:
                row_hs_g[it.row] = it.widget.meas_h
    sum_cw: int = 0
    for cv_g in col_ws_g:
        sum_cw += cv_g
    sum_rh: int = 0
    for rv_g in row_hs_g:
        sum_rh += rv_g
    avail_gw: int = iw - lay.spacing * (max_c - 1)
    avail_gh: int = ih - lay.spacing * (max_r - 1)
    if avail_gw < 0:
        avail_gw = 0
    if avail_gh < 0:
        avail_gh = 0
    col_xs: list[int] = []
    col_act_ws: list[int] = []
    cx_g: int = ix
    ci_g: int = 0
    while ci_g < max_c:
        cw_g: int = (avail_gw * col_ws_g[ci_g]) // sum_cw if sum_cw > 0 else avail_gw // max_c
        col_xs.append(cx_g)
        col_act_ws.append(cw_g)
        cx_g += cw_g + lay.spacing
        ci_g += 1
    row_ys: list[int] = []
    row_act_hs: list[int] = []
    cy_g: int = iy
    ri_g: int = 0
    while ri_g < max_r:
        rh_g: int = (avail_gh * row_hs_g[ri_g]) // sum_rh if sum_rh > 0 else avail_gh // max_r
        row_ys.append(cy_g)
        row_act_hs.append(rh_g)
        cy_g += rh_g + lay.spacing
        ri_g += 1
    for it in lay.items:
        if it.widget is not None:
            sc_i: int = it.col if it.col < max_c else max_c - 1
            sr_i: int = it.row if it.row < max_r else max_r - 1
            ec_i: int = sc_i + it.col_span - 1
            er_i: int = sr_i + it.row_span - 1
            if ec_i >= max_c:
                ec_i = max_c - 1
            if er_i >= max_r:
                er_i = max_r - 1
            it.widget.abs_x = col_xs[sc_i]
            it.widget.abs_y = row_ys[sr_i]
            it.widget.abs_w = col_xs[ec_i] + col_act_ws[ec_i] - col_xs[sc_i]
            it.widget.abs_h = row_ys[er_i] + row_act_hs[er_i] - row_ys[sr_i]
            _layout_widget(it.widget)


def _layout_widget(w: QWidget) -> None:
    if w.kind == "mainwindow":
        sb_h: int = 0
        for cw in w.child_widgets:
            if cw.kind == "statusbar":
                sb_h = 26
                cw.abs_x = w.abs_x
                cw.abs_y = w.abs_y + w.abs_h - sb_h
                cw.abs_w = w.abs_w
                cw.abs_h = sb_h
        if w.central_w is not None:
            w.central_w.abs_x = w.abs_x
            w.central_w.abs_y = w.abs_y
            w.central_w.abs_w = w.abs_w
            w.central_w.abs_h = w.abs_h - sb_h
            _layout_widget(w.central_w)
            return
    if w.kind == "groupbox" and w.layout_obj is not None:
        w._collect_layout_widgets(w.layout_obj)
        _layout_box(w.layout_obj, w.abs_x + 8, w.abs_y + 24, w.abs_w - 16, w.abs_h - 32)
        return
    if w.kind == "tabwidget":
        i: int = 0
        while i < len(w.tab_pages):
            pg: QWidget = w.tab_pages[i]
            pg.visible = i == w.current_idx
            pg.abs_x = w.abs_x + 2
            pg.abs_y = w.abs_y + 32
            pg.abs_w = w.abs_w - 4 if w.abs_w > 4 else 0
            pg.abs_h = w.abs_h - 34 if w.abs_h > 34 else 0
            if pg.visible:
                _layout_widget(pg)
            i += 1
        return
    if w.kind == "stacked":
        j: int = 0
        while j < len(w.child_widgets):
            sc: QWidget = w.child_widgets[j]
            sc.visible = j == w.current_idx
            sc.abs_x = w.abs_x
            sc.abs_y = w.abs_y
            sc.abs_w = w.abs_w
            sc.abs_h = w.abs_h
            if sc.visible:
                _layout_widget(sc)
            j += 1
        return
    if w.kind == "scrollarea" and len(w.child_widgets) > 0:
        inner: QWidget = w.child_widgets[0]
        avail_sw: int = w.abs_w - 4 if w.abs_w > 4 else 0
        avail_sh: int = w.abs_h - 4 if w.abs_h > 4 else 0
        inner.abs_x = w.abs_x + 2
        inner.abs_y = w.abs_y + 2
        inner.abs_w = avail_sw
        inner.abs_h = inner.meas_h if inner.meas_h > avail_sh else avail_sh
        _layout_widget(inner)
        return
    if w.kind == "splitter" and len(w.child_widgets) > 0:
        cnt: int = len(w.child_widgets)
        gap: int = 4
        avail_s: int = (
            (w.abs_w if w.orientation == Qt.Horizontal else w.abs_h) - gap * (cnt - 1)
        )
        if avail_s < 0:
            avail_s = 0
        wts: list[int] = []
        tot_wt_s: int = 0
        if len(w.splitter_sizes) == cnt:
            for sv in w.splitter_sizes:
                v_s: int = sv if sv > 0 else 1
                wts.append(v_s)
                tot_wt_s += v_s
        elif len(w.splitter_stretches) > 0:
            si: int = 0
            while si < cnt:
                st_s: int = (
                    w.splitter_stretches[si]
                    if si < len(w.splitter_stretches) and w.splitter_stretches[si] > 0
                    else 1
                )
                wts.append(st_s)
                tot_wt_s += st_s
                si += 1
        else:
            si = 0
            while si < cnt:
                wts.append(1)
                tot_wt_s += 1
                si += 1
        if w.orientation == Qt.Horizontal:
            cx_s: int = w.abs_x
            si = 0
            while si < cnt:
                sp_c: QWidget = w.child_widgets[si]
                pw: int = (avail_s * wts[si]) // tot_wt_s if tot_wt_s > 0 else avail_s // cnt
                if si == cnt - 1:
                    pw = w.abs_x + w.abs_w - cx_s
                sp_c.abs_x = cx_s
                sp_c.abs_y = w.abs_y
                sp_c.abs_w = pw if pw > 0 else 0
                sp_c.abs_h = w.abs_h
                _layout_widget(sp_c)
                cx_s += pw + gap
                si += 1
        else:
            cy_s: int = w.abs_y
            si = 0
            while si < cnt:
                sp_v: QWidget = w.child_widgets[si]
                ph: int = (avail_s * wts[si]) // tot_wt_s if tot_wt_s > 0 else avail_s // cnt
                if si == cnt - 1:
                    ph = w.abs_y + w.abs_h - cy_s
                sp_v.abs_x = w.abs_x
                sp_v.abs_y = cy_s
                sp_v.abs_w = w.abs_w
                sp_v.abs_h = ph if ph > 0 else 0
                _layout_widget(sp_v)
                cy_s += ph + gap
                si += 1
        return
    if w.layout_obj is not None:
        w._collect_layout_widgets(w.layout_obj)
        _layout_box(w.layout_obj, w.abs_x, w.abs_y, w.abs_w, w.abs_h)


def _render_widget(surf: Surface, w: QWidget, cursor_on: bool) -> None:
    if not w.visible or w.abs_w <= 0 or w.abs_h <= 0:
        return
    if w.has_bg and w.kind != "slider" and w.kind != "progressbar":
        bg: tuple[int, int, int] = w.bg_rgb
        if (w.kind == "button" or w.kind == "toolbutton") and w.hovered:
            nr: int = bg[0] + 22 if bg[0] + 22 <= 255 else 255
            ng: int = bg[1] + 22 if bg[1] + 22 <= 255 else 255
            nb: int = bg[2] + 22 if bg[2] + 22 <= 255 else 255
            bg = (nr, ng, nb)
        surf.rect_ex(
            w.abs_x, w.abs_y, w.abs_w, w.abs_h, bg[0], bg[1], bg[2], 255, 0, w.radius
        )
    if w.kind == "button" or w.kind == "toolbutton":
        ic_obj: QIcon | None = w.icon_obj
        ic_pm: QPixmap | None = ic_obj.pm if ic_obj is not None else None
        if ic_obj is not None and ic_pm is not None:
            ic_s_opt: Surface | None = _get_icon_surface(ic_obj, ic_pm)
            if ic_s_opt is not None:
                ic_s: Surface = ic_s_opt
                iy_ic: int = w.abs_y + (w.abs_h - ic_s.height) // 2
                if len(w.text_str) == 0:
                    ix_ic: int = w.abs_x + (w.abs_w - ic_s.width) // 2
                    had_ic, prev_ic = _push_clip(surf, w.abs_x, w.abs_y, w.abs_w, w.abs_h)
                    surf.blit(ic_s, ix_ic, iy_ic)
                    _pop_clip(surf, had_ic, prev_ic)
                    return
                ix_ic = w.abs_x + 8
                had_ic2, prev_ic2 = _push_clip(surf, w.abs_x, w.abs_y, w.abs_w, w.abs_h)
                surf.blit(ic_s, ix_ic, iy_ic)
                _pop_clip(surf, had_ic2, prev_ic2)
                _render_cached_text(
                    surf,
                    w,
                    w.text_str,
                    w.abs_x + ic_s.width + 12,
                    w.abs_y,
                    w.abs_w - ic_s.width - 16,
                    w.abs_h,
                    w.fg_rgb,
                    "center",
                    "center",
                )
                return
        _render_cached_text(
            surf, w, w.text_str, w.abs_x, w.abs_y, w.abs_w, w.abs_h, w.fg_rgb, "center", "center"
        )
        return
    if w.kind == "scrollarea":
        had_sa, prev_sa = _push_clip(surf, w.abs_x, w.abs_y, w.abs_w, w.abs_h)
        for sa_cw in w.child_widgets:
            _render_widget(surf, sa_cw, cursor_on)
        _pop_clip(surf, had_sa, prev_sa)
        return
    if w.kind == "groupbox":
        surf.rect_ex(
            w.abs_x, w.abs_y, w.abs_w, w.abs_h, w.border_rgb[0], w.border_rgb[1], w.border_rgb[2],
            255, 1, w.radius,
        )
        _draw_text_temp(
            surf, w.font_obj, w.text_str, w.abs_x + 12, w.abs_y + 2, w.abs_w - 24, 22,
            w.accent_rgb, "left",
        )
        for g_cw in w.child_widgets:
            _render_widget(surf, g_cw, cursor_on)
        return
    if w.kind == "tabbar" or w.kind == "tabwidget":
        n_tabs: int = len(w.tab_labels)
        if n_tabs > 0:
            tw_tab: int = w.abs_w // n_tabs
            ti: int = 0
            while ti < n_tabs:
                tx: int = w.abs_x + ti * tw_tab
                active: bool = ti == w.current_idx
                tbg: tuple[int, int, int] = w.accent_rgb if active else (30, 41, 59)
                surf.rect_ex(tx + 1, w.abs_y + 1, tw_tab - 2, 29, tbg[0], tbg[1], tbg[2], 255, 0, 5)
                _draw_text_temp(
                    surf, w.font_obj, w.tab_labels[ti], tx + 4, w.abs_y + 2, tw_tab - 8, 28,
                    (255, 255, 255), "center",
                )
                ti += 1
        if w.kind == "tabwidget":
            surf.rect_ex(
                w.abs_x, w.abs_y + 31, w.abs_w, w.abs_h - 31, w.border_rgb[0], w.border_rgb[1],
                w.border_rgb[2], 255, 1, 4,
            )
            if 0 <= w.current_idx < len(w.tab_pages):
                had_tw, prev_tw = _push_clip(
                    surf, w.abs_x + 2, w.abs_y + 32, w.abs_w - 4, w.abs_h - 34
                )
                _render_widget(surf, w.tab_pages[w.current_idx], cursor_on)
                _pop_clip(surf, had_tw, prev_tw)
        return
    if w.kind == "listwidget":
        surf.rect_ex(
            w.abs_x, w.abs_y, w.abs_w, w.abs_h, w.border_rgb[0], w.border_rgb[1], w.border_rgb[2],
            255, 1, w.radius,
        )
        had_lw, prev_lw = _push_clip(surf, w.abs_x + 2, w.abs_y + 2, w.abs_w - 4, w.abs_h - 4)
        row_h_l: int = 24
        li: int = 0
        while li < len(w.list_items):
            ry_l: int = w.abs_y + 2 + li * row_h_l
            if ry_l + row_h_l > w.abs_y + w.abs_h:
                break
            if li == w.current_idx:
                surf.rect_ex(
                    w.abs_x + 2, ry_l, w.abs_w - 4, row_h_l, w.accent_rgb[0], w.accent_rgb[1],
                    w.accent_rgb[2], 255, 0, 3,
                )
            _draw_text_temp(
                surf, w.font_obj, w.list_items[li], w.abs_x + 8, ry_l, w.abs_w - 16, row_h_l,
                w.fg_rgb, "left",
            )
            li += 1
        _pop_clip(surf, had_lw, prev_lw)
        return
    if w.kind == "tablewidget":
        surf.rect_ex(
            w.abs_x, w.abs_y, w.abs_w, w.abs_h, w.border_rgb[0], w.border_rgb[1], w.border_rgb[2],
            255, 1, w.radius,
        )
        ncols: int = w.table_cols if w.table_cols > 0 else 1
        inner_tw: int = w.abs_w - 2 if w.abs_w > 2 else 0
        raw_cws: list[int] = []
        tot_raw_cw: int = 0
        if len(w.col_widths) > 0:
            ci_w: int = 0
            while ci_w < ncols:
                cw_r: int = w.col_widths.get(ci_w, 120)
                if cw_r < 24:
                    cw_r = 24
                raw_cws.append(cw_r)
                tot_raw_cw += cw_r
                ci_w += 1
        else:
            ci_w = 0
            while ci_w < ncols:
                raw_cws.append(1)
                tot_raw_cw += 1
                ci_w += 1
        col_xs_t: list[int] = []
        col_ws_t: list[int] = []
        cx_t: int = w.abs_x + 1
        ci_w = 0
        while ci_w < ncols:
            cw_a: int = (
                (inner_tw * raw_cws[ci_w]) // tot_raw_cw if tot_raw_cw > 0 else inner_tw // ncols
            )
            if ci_w == ncols - 1:
                cw_a = w.abs_x + w.abs_w - 1 - cx_t
            if cw_a < 0:
                cw_a = 0
            col_xs_t.append(cx_t)
            col_ws_t.append(cw_a)
            cx_t += cw_a
            ci_w += 1
        hdr_h: int = 26
        surf.rect_ex(w.abs_x + 1, w.abs_y + 1, inner_tw, hdr_h, 30, 41, 59, 255, 0, 2)
        had_tb, prev_tb = _push_clip(surf, w.abs_x + 1, w.abs_y + 1, inner_tw, w.abs_h - 2)
        hc: int = 0
        while hc < len(w.table_headers) and hc < ncols:
            _draw_text_temp(
                surf, w.font_obj, w.table_headers[hc], col_xs_t[hc] + 6, w.abs_y + 2,
                col_ws_t[hc] - 10, hdr_h - 2, w.accent_rgb, "left",
            )
            hc += 1
        rh_t: int = 24
        vis_r: int = 0
        rr: int = 0
        while rr < w.table_rows:
            ry_t: int = w.abs_y + hdr_h + vis_r * rh_t
            if ry_t + rh_t > w.abs_y + w.abs_h - 1:
                break
            if rr == w.current_idx:
                surf.rect_ex(w.abs_x + 2, ry_t, w.abs_w - 4, rh_t, 51, 65, 85, 255, 0, 0)
            elif (vis_r % 2) == 1:
                surf.rect_ex(w.abs_x + 2, ry_t, w.abs_w - 4, rh_t, 20, 28, 42, 255, 0, 0)
            cc: int = 0
            while cc < ncols:
                idx_c: int = rr * ncols + cc
                if idx_c < len(w.table_cells):
                    _draw_text_temp(
                        surf, w.font_obj, w.table_cells[idx_c], col_xs_t[cc] + 6, ry_t,
                        col_ws_t[cc] - 10, rh_t, w.fg_rgb, "left",
                    )
                cc += 1
            vis_r += 1
            rr += 1
        _pop_clip(surf, had_tb, prev_tb)
        return
    if w.kind == "treewidget":
        surf.rect_ex(
            w.abs_x, w.abs_y, w.abs_w, w.abs_h, w.border_rgb[0], w.border_rgb[1], w.border_rgb[2],
            255, 1, w.radius,
        )
        had_tr, prev_tr = _push_clip(surf, w.abs_x + 1, w.abs_y + 1, w.abs_w - 2, w.abs_h - 2)
        hdr_tr: int = 24
        if len(w.tree_headers) > 0:
            surf.rect_ex(w.abs_x + 1, w.abs_y + 1, w.abs_w - 2, hdr_tr, 30, 41, 59, 255, 0, 2)
            _draw_text_temp(
                surf, w.font_obj, w.tree_headers[0], w.abs_x + 8, w.abs_y + 2, w.abs_w - 16,
                hdr_tr - 2, w.accent_rgb, "left",
            )
        y_off_tr: int = w.abs_y + (hdr_tr if len(w.tree_headers) > 0 else 4)
        tri: int = 0
        while tri < len(w.tree_items):
            ry_tr: int = y_off_tr + tri * 22
            if ry_tr + 22 > w.abs_y + w.abs_h:
                break
            if tri == w.current_idx:
                surf.rect_ex(w.abs_x + 2, ry_tr, w.abs_w - 4, 22, 51, 65, 85, 255, 0, 0)
            _draw_text_temp(
                surf, w.font_obj, w.tree_items[tri], w.abs_x + 8, ry_tr, w.abs_w - 16, 22,
                w.fg_rgb, "left",
            )
            tri += 1
        _pop_clip(surf, had_tr, prev_tr)
        return
    if w.kind == "label" or w.kind == "statusbar":
        ha: str = "center" if (w.alignment & Qt.AlignHCenter) != 0 else (
            "right" if (w.alignment & Qt.AlignRight) != 0 else "left"
        )
        _render_cached_text(
            surf, w, w.text_str, w.abs_x + 6, w.abs_y, w.abs_w - 12, w.abs_h, w.fg_rgb, ha, "center"
        )
        return
    if w.kind == "lineedit":
        bc: tuple[int, int, int] = w.accent_rgb if w.focused else w.border_rgb
        surf.rect_ex(
            w.abs_x, w.abs_y, w.abs_w, w.abs_h, bc[0], bc[1], bc[2], 255, 2 if w.focused else 1,
            w.radius,
        )
        shown: str = w.text_str if len(w.text_str) > 0 else w.placeholder
        if w.echo_password and len(w.text_str) > 0:
            shown = "*" * len(w.text_str)
        tc: tuple[int, int, int] = w.fg_rgb if len(w.text_str) > 0 else (148, 163, 184)
        _render_cached_text(
            surf, w, shown, w.abs_x + 10, w.abs_y, w.abs_w - 20, w.abs_h, tc, "left", "center"
        )
        if w.focused and cursor_on:
            f_c: Font = w.font_obj.to_font()
            cw_px, _ch_px = f_c.size_of(shown) if len(w.text_str) > 0 else (0, 14)
            cx_cur: int = w.abs_x + 11 + cw_px
            surf.line(cx_cur, w.abs_y + 7, cx_cur, w.abs_y + w.abs_h - 7, 255, 255, 255)
        return
    if w.kind == "textedit":
        bc_t: tuple[int, int, int] = w.accent_rgb if w.focused else w.border_rgb
        surf.rect_ex(
            w.abs_x, w.abs_y, w.abs_w, w.abs_h, bc_t[0], bc_t[1], bc_t[2], 255,
            2 if w.focused else 1, w.radius,
        )
        _render_cached_text(
            surf, w, w.text_str, w.abs_x + 10, w.abs_y + 8, w.abs_w - 20, w.abs_h - 16,
            w.fg_rgb, "left", "top",
        )
        return
    if w.kind == "checkbox":
        by: int = w.abs_y + (w.abs_h - 18) // 2
        if w.checked:
            surf.rect_ex(
                w.abs_x, by, 18, 18, w.accent_rgb[0], w.accent_rgb[1], w.accent_rgb[2], 255, 0, 4
            )
            surf.line(w.abs_x + 4, by + 9, w.abs_x + 8, by + 13, 255, 255, 255)
            surf.line(w.abs_x + 8, by + 13, w.abs_x + 14, by + 5, 255, 255, 255)
        else:
            surf.rect_ex(
                w.abs_x, by, 18, 18, w.border_rgb[0], w.border_rgb[1], w.border_rgb[2], 255, 2, 4
            )
        _render_cached_text(
            surf, w, w.text_str, w.abs_x + 26, w.abs_y, w.abs_w - 26, w.abs_h,
            w.fg_rgb, "left", "center",
        )
        return
    if w.kind == "radio":
        cy_r: int = w.abs_y + w.abs_h // 2
        surf.circle_ex(
            w.abs_x + 9, cy_r, 8, w.border_rgb[0], w.border_rgb[1], w.border_rgb[2], 255, 2
        )
        if w.checked:
            surf.circle_ex(
                w.abs_x + 9, cy_r, 5, w.accent_rgb[0], w.accent_rgb[1], w.accent_rgb[2], 255, 0
            )
        _render_cached_text(
            surf, w, w.text_str, w.abs_x + 26, w.abs_y, w.abs_w - 26, w.abs_h,
            w.fg_rgb, "left", "center",
        )
        return
    if w.kind == "slider":
        my_s: int = w.abs_y + w.abs_h // 2
        surf.rect_ex(
            w.abs_x, my_s - 3, w.abs_w, 6, w.bg_rgb[0], w.bg_rgb[1], w.bg_rgb[2], 255, 0, 3
        )
        span_s: int = w.num_max - w.num_min
        frac: float = (w.num_val - w.num_min) / span_s if span_s > 0 else 0.0
        fw_s: int = int(w.abs_w * frac)
        if fw_s > 0:
            surf.rect_ex(
                w.abs_x, my_s - 3, fw_s, 6, w.accent_rgb[0], w.accent_rgb[1], w.accent_rgb[2],
                255, 0, 3,
            )
        surf.circle_ex(
            w.abs_x + fw_s, my_s, 8, w.accent_rgb[0], w.accent_rgb[1], w.accent_rgb[2], 255, 0
        )
        return
    if w.kind == "progressbar":
        surf.rect_ex(
            w.abs_x, w.abs_y, w.abs_w, w.abs_h, w.bg_rgb[0], w.bg_rgb[1], w.bg_rgb[2], 255, 0, 6
        )
        span_p: int = w.num_max - w.num_min
        pct: float = (w.num_val - w.num_min) / span_p if span_p > 0 else 0.0
        fw_p: int = int(w.abs_w * pct)
        if fw_p > 0:
            surf.rect_ex(
                w.abs_x, w.abs_y, fw_p, w.abs_h, w.accent_rgb[0], w.accent_rgb[1],
                w.accent_rgb[2], 255, 0, 6,
            )
        lbl_p: str = str(int(pct * 100.0)) + "%"
        _render_cached_text(
            surf, w, lbl_p, w.abs_x, w.abs_y, w.abs_w, w.abs_h, (255, 255, 255), "center", "center"
        )
        return
    if w.kind == "combobox":
        surf.rect_ex(
            w.abs_x, w.abs_y, w.abs_w, w.abs_h, w.border_rgb[0], w.border_rgb[1], w.border_rgb[2],
            255, 1, w.radius,
        )
        ct: str = w.combo_items[w.combo_idx] if 0 <= w.combo_idx < len(w.combo_items) else ""
        _render_cached_text(
            surf, w, ct + "  v", w.abs_x + 10, w.abs_y, w.abs_w - 20, w.abs_h,
            w.fg_rgb, "left", "center",
        )
        return
    if w.kind == "spinbox":
        surf.rect_ex(
            w.abs_x, w.abs_y, w.abs_w, w.abs_h, w.border_rgb[0], w.border_rgb[1], w.border_rgb[2],
            255, 1, w.radius,
        )
        _render_cached_text(
            surf, w, "-", w.abs_x, w.abs_y, 26, w.abs_h, w.fg_rgb, "center", "center"
        )
        _render_cached_text(
            surf, w, "+", w.abs_x + w.abs_w - 26, w.abs_y, 26, w.abs_h, w.fg_rgb, "center", "center"
        )
        _render_cached_text(
            surf, w, str(w.num_val), w.abs_x + 26, w.abs_y, w.abs_w - 52, w.abs_h,
            w.fg_rgb, "center", "center",
        )
        return
    for cw in w.child_widgets:
        _render_widget(surf, cw, cursor_on)
    if len(w.modal_text) > 0:
        mw: int = 360
        mh: int = 130
        mx: int = w.abs_x + (w.abs_w - mw) // 2
        my: int = w.abs_y + (w.abs_h - mh) // 2
        surf.rect_ex(mx, my, mw, mh, 15, 23, 42, 245, 0, 10)
        surf.rect_ex(mx, my, mw, mh, 59, 130, 246, 255, 2, 10)
        f_m: Font = Font("Lucida Sans Unicode", 14, True)
        ts_t: Surface = f_m.render(w.modal_title, 255, 255, 255)
        surf.blit(ts_t, mx + 18, my + 16)
        f_mb: Font = Font("Lucida Sans Unicode", 12, False)
        ts_b: Surface = f_mb.render(w.modal_text, 226, 232, 240)
        surf.blit(ts_b, mx + 18, my + 52)
        surf.rect_ex(mx + mw - 88, my + mh - 42, 70, 28, 59, 130, 246, 255, 0, 6)
        ts_ok: Surface = f_mb.render("OK", 255, 255, 255)
        surf.blit(ts_ok, mx + mw - 62, my + mh - 36)


def _point_in(w: QWidget, px: int, py: int) -> bool:
    return w.abs_x <= px < w.abs_x + w.abs_w and w.abs_y <= py < w.abs_y + w.abs_h


def _clear_focus(w: QWidget) -> None:
    w.focused = False
    for cw in w.child_widgets:
        _clear_focus(cw)


def _clear_drag(w: QWidget) -> None:
    w.dragging = False
    for cw in w.child_widgets:
        _clear_drag(cw)


def _update_hover(w: QWidget, mx: int, my: int) -> None:
    w.hovered = w.visible and _point_in(w, mx, my) and (
        w.kind == "button" or w.kind == "toolbutton"
    )
    for cw in w.child_widgets:
        _update_hover(cw, mx, my)


def _find_focused(w: QWidget) -> QWidget | None:
    if (w.kind == "lineedit" or w.kind == "textedit") and w.focused:
        return w
    for cw in w.child_widgets:
        got: QWidget | None = _find_focused(cw)
        if got is not None:
            return got
    return None


def _find_drag_slider(w: QWidget) -> QWidget | None:
    if w.kind == "slider" and w.dragging:
        return w
    for cw in w.child_widgets:
        got: QWidget | None = _find_drag_slider(cw)
        if got is not None:
            return got
    return None


def _hit_widget(w: QWidget, px: int, py: int) -> QWidget | None:
    if not w.visible or not w.enabled or not _point_in(w, px, py):
        return None
    i: int = len(w.child_widgets) - 1
    while i >= 0:
        got: QWidget | None = _hit_widget(w.child_widgets[i], px, py)
        if got is not None:
            return got
        i -= 1
    if w.kind in (
        "button",
        "toolbutton",
        "lineedit",
        "textedit",
        "checkbox",
        "radio",
        "slider",
        "combobox",
        "spinbox",
        "tabbar",
        "tabwidget",
        "listwidget",
        "tablewidget",
        "treewidget",
    ):
        if w.kind == "tabwidget" and py >= w.abs_y + 32:
            return None
        return w
    return None


class QApplication:
    """Qt6 application event loop managing window, timers, input, and rendering."""

    app_name: str
    clip_obj: _QClipboard
    timers: list[QTimer]
    exit_flag: bool
    exit_code: int
    main_widget: QWidget | None

    def __init__(self) -> None:
        self.app_name = "Qt6App"
        self.clip_obj = _QClipboard()
        self.timers = []
        self.exit_flag = False
        self.exit_code = 0
        self.main_widget = None

    def setApplicationName(self, name: str) -> None:
        self.app_name = name

    def setOrganizationName(self, name: str) -> None:
        _n: str = name

    @staticmethod
    def processEvents() -> None:
        return

    def setStyleSheet(self, qss: str) -> None:
        _q: str = qss

    def setStyle(self, style: str) -> None:
        _s: str = style

    @staticmethod
    def instance() -> QApplication:
        return QApplication()

    def clipboard(self) -> _QClipboard:
        return self.clip_obj

    def register_timer(self, timer: QTimer) -> None:
        self.timers.append(timer)

    def quit(self) -> None:
        self.exit_flag = True

    def exit(self, code: int = 0) -> None:
        self.exit_code = code
        self.exit_flag = True

    def run_widget(self, root: QWidget) -> int:
        self.main_widget = root
        win: Window = Window(root.win_w, root.win_h, root.title_str)
        root.win_hwnd = win.hwnd
        root.abs_x = 0
        root.abs_y = 0
        root.abs_w = root.win_w
        root.abs_h = root.win_h
        while not self.exit_flag and not root.closed:
            events = win.get_events()
            for ev in events:
                if ev.type == QUIT:
                    root.closed = True
                elif ev.type == VIDEORESIZE and ev.w >= 100 and ev.h >= 80:
                    if ev.w != root.win_w or ev.h != root.win_h:
                        pg_surf_free(win.surface.handle)
                        win.surface = Surface(ev.w, ev.h)
                        root.win_w = ev.w
                        root.win_h = ev.h
                        root.abs_w = ev.w
                        root.abs_h = ev.h
                elif ev.type == MOUSEMOTION:
                    _update_hover(root, ev.x, ev.y)
                    sl_d: QWidget | None = _find_drag_slider(root)
                    if sl_d is not None and sl_d.abs_w > 0:
                        frac_d: float = (ev.x - sl_d.abs_x) / sl_d.abs_w
                        if frac_d < 0.0:
                            frac_d = 0.0
                        elif frac_d > 1.0:
                            frac_d = 1.0
                        nv: int = sl_d.num_min + int(frac_d * (sl_d.num_max - sl_d.num_min) + 0.5)
                        if nv != sl_d.num_val:
                            sl_d.num_val = nv
                            _emit_sig(root, sl_d.valueChanged, str(nv))
                elif ev.type == MOUSEBUTTONUP and ev.button == 1:
                    _clear_drag(root)
                elif ev.type == MOUSEBUTTONDOWN and ev.button == 1:
                    if len(root.modal_text) > 0:
                        root.modal_text = ""
                        root.modal_title = ""
                        continue
                    _clear_focus(root)
                    hit: QWidget | None = _hit_widget(root, ev.x, ev.y)
                    if hit is not None:
                        if hit.kind == "button" or hit.kind == "toolbutton":
                            if hit.checkable:
                                hit.checked = not hit.checked
                            _emit_sig(root, hit.clicked, "")
                        elif (hit.kind == "tabbar" or hit.kind == "tabwidget") and len(
                            hit.tab_labels
                        ) > 0:
                            tw_h: int = hit.abs_w // len(hit.tab_labels)
                            if tw_h > 0:
                                new_t: int = (ev.x - hit.abs_x) // tw_h
                                if 0 <= new_t < len(hit.tab_labels):
                                    hit.current_idx = new_t
                                    _emit_sig(root, hit.currentChanged, str(new_t))
                        elif hit.kind == "listwidget" and len(hit.list_items) > 0:
                            new_r: int = (ev.y - hit.abs_y - 2) // 24
                            if 0 <= new_r < len(hit.list_items):
                                hit.current_idx = new_r
                                _emit_sig(root, hit.currentRowChanged, str(new_r))
                                _emit_sig(root, hit.itemClicked, hit.list_items[new_r])
                        elif hit.kind == "tablewidget" and hit.table_rows > 0:
                            new_tr: int = (ev.y - hit.abs_y - 26) // 24
                            if 0 <= new_tr < hit.table_rows:
                                hit.current_idx = new_tr
                                _emit_sig(root, hit.cellClicked, str(new_tr))
                        elif hit.kind == "treewidget" and len(hit.tree_items) > 0:
                            hdr_tr_h: int = 24 if len(hit.tree_headers) > 0 else 4
                            new_ti: int = (ev.y - hit.abs_y - hdr_tr_h) // 22
                            if 0 <= new_ti < len(hit.tree_items):
                                hit.current_idx = new_ti
                                _emit_sig(root, hit.itemClicked, hit.tree_items[new_ti])
                        elif hit.kind == "checkbox":
                            hit.checked = not hit.checked
                            st_s: str = "1" if hit.checked else "0"
                            _emit_sig(root, hit.toggled, st_s)
                            _emit_sig(root, hit.stateChanged, st_s)
                        elif hit.kind == "radio":
                            if hit.parent_w is not None:
                                for sib in hit.parent_w.child_widgets:
                                    if sib.kind == "radio":
                                        sib.checked = False
                            hit.checked = True
                            _emit_sig(root, hit.toggled, "1")
                        elif hit.kind == "slider" and hit.abs_w > 0:
                            hit.dragging = True
                            frac_s: float = (ev.x - hit.abs_x) / hit.abs_w
                            if frac_s < 0.0:
                                frac_s = 0.0
                            elif frac_s > 1.0:
                                frac_s = 1.0
                            nv2: int = hit.num_min + int(
                                frac_s * (hit.num_max - hit.num_min) + 0.5
                            )
                            hit.num_val = nv2
                            _emit_sig(root, hit.valueChanged, str(nv2))
                        elif hit.kind == "combobox" and len(hit.combo_items) > 0:
                            hit.combo_idx = (hit.combo_idx + 1) % len(hit.combo_items)
                            _emit_sig(root, hit.currentIndexChanged, str(hit.combo_idx))
                            _emit_sig(root, hit.currentTextChanged, hit.combo_items[hit.combo_idx])
                        elif hit.kind == "spinbox":
                            nv3: int = hit.num_val
                            if ev.x < hit.abs_x + 26:
                                nv3 -= 1
                            elif ev.x > hit.abs_x + hit.abs_w - 26:
                                nv3 += 1
                            if nv3 < hit.num_min:
                                nv3 = hit.num_min
                            elif nv3 > hit.num_max:
                                nv3 = hit.num_max
                            if nv3 != hit.num_val:
                                hit.num_val = nv3
                                _emit_sig(root, hit.valueChanged, str(nv3))
                        elif hit.kind == "lineedit" or hit.kind == "textedit":
                            hit.focused = True
                elif ev.type == CHAR_EV:
                    if ev.key < 32 or ev.key == 127 or pg_key_down(K_LCTRL) or pg_key_down(K_RCTRL):
                        continue
                    fe: QWidget | None = _find_focused(root)
                    if fe is not None and not fe.read_only:
                        ch: str = chr_utf8(ev.key)
                        if len(ch) > 0:
                            fe.text_str = fe.text_str + ch
                            _emit_sig(root, fe.textChanged, fe.text_str)
                elif ev.type == KEYDOWN:
                    if ev.key == K_ESCAPE and len(root.modal_text) > 0:
                        root.modal_text = ""
                        root.modal_title = ""
                        continue
                    fe2: QWidget | None = _find_focused(root)
                    if fe2 is not None:
                        if pg_key_down(K_LCTRL) or pg_key_down(K_RCTRL):
                            if ev.key == K_c and not fe2.echo_password:
                                clipboard_set(fe2.text_str)
                            elif ev.key == K_x and not fe2.read_only:
                                if not fe2.echo_password:
                                    clipboard_set(fe2.text_str)
                                fe2.text_str = ""
                                _emit_sig(root, fe2.textChanged, fe2.text_str)
                            elif ev.key == K_v and not fe2.read_only:
                                pasted_q: str = (
                                    ""
                                    if os_getenv("PYFASMC_HEADLESS_DIALOG", "") == "1"
                                    else clipboard_get()
                                )
                                if len(pasted_q) > 0:
                                    if fe2.kind == "lineedit":
                                        pasted_q = pasted_q.replace("\r", "").replace("\n", " ")
                                    fe2.text_str = fe2.text_str + pasted_q
                                    _emit_sig(root, fe2.textChanged, fe2.text_str)
                            continue
                        if ev.key == K_BACKSPACE and not fe2.read_only and len(fe2.text_str) > 0:
                            fe2.text_str = fe2.text_str[: len(fe2.text_str) - 1]
                            _emit_sig(root, fe2.textChanged, fe2.text_str)
                        elif ev.key == K_RETURN:
                            if fe2.kind == "textedit" and not fe2.read_only:
                                fe2.text_str = fe2.text_str + "\n"
                                _emit_sig(root, fe2.textChanged, fe2.text_str)
                            else:
                                _emit_sig(root, fe2.returnPressed, fe2.text_str)
            now: int = get_ticks()
            for tm in self.timers:
                if tm.running and now >= tm.next_fire:
                    tm.next_fire = now + tm.interval_ms
                    _emit_sig(root, tm.timeout, "")
            _measure_widget(root)
            _layout_widget(root)
            cursor_on: bool = ((now // 500) % 2) == 0
            _render_widget(win.surface, root, cursor_on)
            win.flip()
            delay(16)
        win.close()
        return self.exit_code

    def exec(self) -> int:
        if self.main_widget is not None:
            return self.run_widget(self.main_widget)
        return self.exit_code


class QThread(QObject):
    """Single-threaded lifecycle facade matching common `QtCore.QThread` API."""

    _running: bool
    finished: _QSignal

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._running = False
        self.finished = _QSignal()

    def start(self) -> None:
        self._running = True
        self.run()
        self._running = False

    def run(self) -> None:
        return

    def quit(self) -> None:
        self._running = False

    def wait(self, msecs: int = -1) -> bool:
        _m: int = msecs
        return not self._running

    def isRunning(self) -> bool:
        return self._running


class QPropertyAnimation(QObject):
    """Lightweight property animation descriptor matching `QtCore.QPropertyAnimation`."""

    duration_ms: int
    running: bool
    finished: _QSignal

    def __init__(self, target: QObject | None = None, prop: str = "") -> None:
        super().__init__(target)
        _p: str = prop
        self.duration_ms = 250
        self.running = False
        self.finished = _QSignal()

    def setDuration(self, msecs: int) -> None:
        self.duration_ms = msecs if msecs >= 0 else 0

    def duration(self) -> int:
        return self.duration_ms

    def start(self) -> None:
        self.running = True

    def stop(self) -> None:
        self.running = False


class QPointF:
    """Floating-point 2D point matching `QtCore.QPointF`."""

    _x: float
    _y: float

    def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
        self._x = x
        self._y = y

    def x(self) -> float:
        return self._x

    def y(self) -> float:
        return self._y

    def setX(self, x: float) -> None:
        self._x = x

    def setY(self, y: float) -> None:
        self._y = y

    def toPoint(self) -> QPoint:
        return QPoint(int(self._x), int(self._y))

    def __sub__(self, other: QPointF) -> QPointF:
        return QPointF(self._x - other._x, self._y - other._y)

    def __add__(self, other: QPointF) -> QPointF:
        return QPointF(self._x + other._x, self._y + other._y)

    def __mul__(self, factor: float) -> QPointF:
        return QPointF(self._x * factor, self._y * factor)


class QPolygon:
    """Integer vertex list matching `QtGui.QPolygon`."""

    points: list[tuple[int, int]]

    def __init__(self, pts: list[tuple[int, int]] | None = None) -> None:
        self.points = list(pts) if pts is not None else []

    def append(self, pt: tuple[int, int]) -> None:
        self.points.append(pt)

    def size(self) -> int:
        return len(self.points)

    @staticmethod
    def from_points(pts: list[QPoint]) -> QPolygon:
        out: list[tuple[int, int]] = []
        for p in pts:
            out.append((p.x(), p.y()))
        return QPolygon(out)


class QEasingCurve:
    """Easing curve descriptor matching `QtCore.QEasingCurve` constants and API."""

    Linear = 0
    InQuad = 1
    OutQuad = 2
    InOutQuad = 3
    InCubic = 5
    OutCubic = 6
    InOutCubic = 7
    InSine = 13
    OutSine = 14
    InOutSine = 15
    OutBack = 33
    OutElastic = 37

    curve_type: int

    def __init__(self, curve_type: int = 0) -> None:
        self.curve_type = curve_type

    def type(self) -> int:
        return self.curve_type

    def setType(self, curve_type: int) -> None:
        self.curve_type = curve_type


class QRectF:
    """Floating-point 2D rectangle matching `QtCore.QRectF`."""

    _x: float
    _y: float
    _w: float
    _h: float

    def __init__(self, x: float = 0.0, y: float = 0.0, w: float = 0.0, h: float = 0.0) -> None:
        self._x = x
        self._y = y
        self._w = w
        self._h = h

    def x(self) -> float:
        return self._x

    def y(self) -> float:
        return self._y

    def width(self) -> float:
        return self._w

    def height(self) -> float:
        return self._h

    def left(self) -> float:
        return self._x

    def top(self) -> float:
        return self._y

    def topLeft(self) -> QPointF:
        return QPointF(self._x, self._y)

    def bottomRight(self) -> QPointF:
        return QPointF(self._x + self._w, self._y + self._h)

    def center(self) -> QPointF:
        return QPointF(self._x + self._w * 0.5, self._y + self._h * 0.5)

    def toRect(self) -> QRect:
        return QRect(int(self._x), int(self._y), int(self._w), int(self._h))

    def right(self) -> float:
        return self._x + self._w

    def bottom(self) -> float:
        return self._y + self._h

    def contains(self, px: float, py: float) -> bool:
        return self._x <= px <= self._x + self._w and self._y <= py <= self._y + self._h

    def translated(self, dx: float, dy: float) -> QRectF:
        return QRectF(self._x + dx, self._y + dy, self._w, self._h)

    def adjusted(self, x1: float, y1: float, x2: float, y2: float) -> QRectF:
        return QRectF(self._x + x1, self._y + y1, self._w + x2 - x1, self._h + y2 - y1)

    @staticmethod
    def from_points(p1: QPointF, p2: QPointF) -> QRectF:
        return QRectF(p1.x(), p1.y(), p2.x() - p1.x(), p2.y() - p1.y())

    def normalized(self) -> QRectF:
        nx: float = self._x
        ny: float = self._y
        nw: float = self._w
        nh: float = self._h
        if nw < 0.0:
            nx = nx + nw
            nw = -nw
        if nh < 0.0:
            ny = ny + nh
            nh = -nh
        return QRectF(nx, ny, nw, nh)

    def intersected(self, other: QRectF) -> QRectF:
        lx: float = self._x if self._x > other._x else other._x
        ty: float = self._y if self._y > other._y else other._y
        rx1: float = self._x + self._w
        rx2: float = other._x + other._w
        rx: float = rx1 if rx1 < rx2 else rx2
        by1: float = self._y + self._h
        by2: float = other._y + other._h
        by: float = by1 if by1 < by2 else by2
        if rx < lx or by < ty:
            return QRectF(0.0, 0.0, 0.0, 0.0)
        return QRectF(lx, ty, rx - lx, by - ty)


class QBrush:
    """Solid color brush matching common `QtGui.QBrush` API."""

    _color: QColor

    def __init__(self, color: QColor | None = None) -> None:
        self._color = color if color is not None else QColor(0, 0, 0, 255)

    def color(self) -> QColor:
        return self._color

    def setColor(self, color: QColor) -> None:
        self._color = color

    @staticmethod
    def from_gradient(grad: QLinearGradient) -> QBrush:
        _g: QLinearGradient = grad
        return QBrush(QColor(0, 0, 0, 255))

    @staticmethod
    def from_radial_gradient(grad: QRadialGradient) -> QBrush:
        _g: QRadialGradient = grad
        return QBrush(QColor(0, 0, 0, 255))


class QMenuBar(QWidget):
    """Lightweight menu bar container matching `QtWidgets.QMenuBar`."""

    menus: list[str]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent, "menubar")
        self.menus = []

    def addMenu(self, title: str) -> QMenu:
        self.menus.append(title)
        m = QMenu(title, self)
        return m


class QUrlQuery:
    """Key-value URL query builder matching common `QtCore.QUrlQuery` API."""

    items: list[tuple[str, str]]

    def __init__(self, query_str: str = "") -> None:
        self.items = []
        if len(query_str) > 0:
            for pair in query_str.split("&"):
                if len(pair) == 0:
                    continue
                eq: int = pair.find("=")
                if eq >= 0:
                    self.items.append((pair[:eq], pair[eq + 1 :]))
                else:
                    self.items.append((pair, ""))

    def addQueryItem(self, key: str, value: str) -> None:
        self.items.append((key, value))

    def hasQueryItem(self, key: str) -> bool:
        return any(k == key for k, _ in self.items)

    def queryItemValue(self, key: str) -> str:
        for k, v in self.items:
            if k == key:
                return v
        return ""

    def toString(self) -> str:
        parts: list[str] = []
        for k, v in self.items:
            parts.append(k + "=" + v)
        return "&".join(parts)


class QPen:
    """Stroke pen matching common `QtGui.QPen` API."""

    _color: QColor
    _width: int
    _width_f: float
    _style: int
    _cap: int
    _join: int

    def __init__(
        self,
        color: QColor | None = None,
        width: float = 1.0,
        style: int = 1,
        cap: int = 16,
        join: int = 128,
    ) -> None:
        self._color = color if color is not None else QColor(0, 0, 0, 255)
        self._width = int(width)
        self._width_f = width
        self._style = style
        self._cap = cap
        self._join = join

    def color(self) -> QColor:
        return self._color

    def setColor(self, color: QColor) -> None:
        self._color = color

    @staticmethod
    def from_gradient(grad: QLinearGradient) -> QBrush:
        _g: QLinearGradient = grad
        return QBrush(QColor(0, 0, 0, 255))

    def width(self) -> int:
        return self._width

    def setWidth(self, width: int) -> None:
        self._width = width
        self._width_f = float(width)

    def setWidthF(self, width: float) -> None:
        self._width_f = width
        iw: int = int(width)
        self._width = iw if iw >= 1 else 1

    def setCapStyle(self, style: int) -> None:
        self._cap = style

    def setJoinStyle(self, style: int) -> None:
        self._join = style

    def style(self) -> int:
        return self._style

    def setStyle(self, style: int) -> None:
        self._style = style

    def setCosmetic(self, cosmetic: bool) -> None:
        _c: bool = cosmetic


class QPalette:
    """Widget color role table matching common `QtGui.QPalette` API."""

    Window = 10
    WindowText = 0
    Base = 9
    Text = 6
    Button = 1
    ButtonText = 8
    Highlight = 12
    HighlightedText = 13

    _roles: dict[int, QColor]

    def __init__(self) -> None:
        self._roles = {}

    def setColor(self, role: int, color: QColor) -> None:
        self._roles[role] = color

    def color(self, role: int) -> QColor:
        if role in self._roles:
            return self._roles[role]
        return QColor(0, 0, 0, 255)


class QImage:
    """Raster image metadata container matching common `QtGui.QImage` API."""

    Format_Invalid = 0
    Format_RGB32 = 4
    Format_ARGB32 = 5
    Format_RGBA8888 = 17

    _w: int
    _h: int
    _fmt: int
    _fill_color: QColor

    def __init__(self, width: int = 0, height: int = 0, fmt: int = 5) -> None:
        self._w = width if width > 0 else 0
        self._h = height if height > 0 else 0
        self._fmt = fmt
        self._fill_color = QColor(0, 0, 0, 0)

    def width(self) -> int:
        return self._w

    def height(self) -> int:
        return self._h

    def format(self) -> int:
        return self._fmt

    def convertToFormat(self, fmt: int) -> QImage:
        return QImage(self._w, self._h, fmt)

    def bytesPerLine(self) -> int:
        return self._w * 4

    def isNull(self) -> bool:
        return self._w == 0 or self._h == 0

    def fill(self, color: QColor) -> None:
        self._fill_color = color

    def scaled(self, width: int, height: int) -> QImage:
        return QImage(width, height, self._fmt)

    def copy(self) -> QImage:
        return QImage(self._w, self._h, self._fmt)

    def transformed(self, xform: QTransform, mode: int = 1) -> QImage:
        _x: QTransform = xform
        _m: int = mode
        return QImage(self._w, self._h, self._fmt)

    def mirrored(self, horizontal: bool = False, vertical: bool = False) -> QImage:
        _h: bool = horizontal
        _v: bool = vertical
        return QImage(self._w, self._h, self._fmt)

    def save(self, path: str, fmt: str = "") -> bool:
        _p: str = path
        _f: str = fmt
        return False

    @staticmethod
    def from_bytes(data: bytes, width: int, height: int, bpl: int, fmt: int) -> QImage:
        _d: bytes = data
        _b: int = bpl
        return QImage(width, height, fmt)

    def loadFromData(self, data: bytes) -> bool:
        if len(data) >= 24 and data.startswith(b"\x89PNG\r\n\x1a\n"):
            self._w = (data[16] << 24) | (data[17] << 16) | (data[18] << 8) | data[19]
            self._h = (data[20] << 24) | (data[21] << 16) | (data[22] << 8) | data[23]
            return self._w > 0 and self._h > 0
        return False


class QDragEnterEvent:
    """Drag-enter event object matching common `QtGui.QDragEnterEvent` API."""

    _accepted: bool

    def __init__(self) -> None:
        self._accepted = False

    def acceptProposedAction(self) -> None:
        self._accepted = True

    def accept(self) -> None:
        self._accepted = True

    def ignore(self) -> None:
        self._accepted = False

    def isAccepted(self) -> bool:
        return self._accepted

    def mimeData(self) -> _QMimeData:
        return _QMimeData()


class QToolBar(QWidget):
    """Toolbar widget container matching common `QtWidgets.QToolBar` API."""

    bar_actions: list[QAction]
    movable: bool
    _icon_size: QSize

    def __init__(self, title: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent, "toolbar")
        self.text_str = title
        self.bar_actions = []
        self.movable = True
        self._icon_size = QSize(20, 20)

    def addAction(self, action: QAction) -> None:
        self.bar_actions.append(action)

    def addActionText(self, text: str) -> QAction:
        act: QAction = QAction(text)
        self.bar_actions.append(act)
        return act

    def addSeparator(self) -> None:
        self.bar_actions.append(QAction("---"))

    def addWidget(self, w: QWidget) -> None:
        w.parent_w = self
        self.child_widgets.append(w)

    def setChildrenCollapsible(self, enable: bool) -> None:
        _e: bool = enable

    def setMovable(self, val: bool) -> None:
        self.movable = val

    def isMovable(self) -> bool:
        return self.movable

    def setIconSize(self, sz: QSize) -> None:
        self._icon_size = sz

    def iconSize(self) -> QSize:
        return self._icon_size

    def actions(self) -> list[QAction]:
        return self.bar_actions


class QGraphicsDropShadowEffect(QObject):
    """Drop-shadow visual effect parameters matching `QtWidgets.QGraphicsDropShadowEffect`."""

    _blur: float
    _dx: float
    _dy: float
    _color: QColor

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._blur = 8.0
        self._dx = 0.0
        self._dy = 0.0
        self._color = QColor(0, 0, 0, 160)

    def setBlurRadius(self, radius: float) -> None:
        self._blur = radius

    def blurRadius(self) -> float:
        return self._blur

    def setOffset(self, dx: float, dy: float = 0.0) -> None:
        self._dx = dx
        self._dy = dy

    def setXOffset(self, dx: float) -> None:
        self._dx = dx

    def setYOffset(self, dy: float) -> None:
        self._dy = dy

    def xOffset(self) -> float:
        return self._dx

    def yOffset(self) -> float:
        return self._dy

    def setColor(self, color: QColor) -> None:
        self._color = color

    @staticmethod
    def from_gradient(grad: QLinearGradient) -> QBrush:
        _g: QLinearGradient = grad
        return QBrush(QColor(0, 0, 0, 255))

    def color(self) -> QColor:
        return self._color


class QFile:
    """Binary file wrapper matching common `QtCore.QFile` API."""

    ReadOnly = 1
    WriteOnly = 2
    Append = 4
    Truncate = 8
    Text = 16

    _path: str
    _mode: int
    _is_open: bool
    _data: bytes

    def __init__(self, path: str = "") -> None:
        self._path = path
        self._mode = 0
        self._is_open = False
        self._data = b""

    def fileName(self) -> str:
        return self._path

    def setFileName(self, path: str) -> None:
        self._path = path

    def open(self, mode: int) -> bool:
        self._mode = mode
        if (mode & 1) != 0:
            try:
                with open(self._path, "rb") as f:
                    self._data = f.read()
                self._is_open = True
                return True
            except OSError:
                return False
        self._data = b""
        self._is_open = True
        return True

    def isOpen(self) -> bool:
        return self._is_open

    def readAll(self) -> QByteArray:
        return QByteArray(self._data)

    def write(self, data: bytes) -> int:
        if not self._is_open or (self._mode & 2) == 0:
            return -1
        with open(self._path, "wb") as f:
            f.write(data)
        self._data = data
        return len(data)

    def close(self) -> None:
        self._is_open = False
        self._data = b""


class QFontDatabase:
    """Font lookup metadata helper matching common `QtGui.QFontDatabase` API."""

    GeneralFont = 0
    FixedFont = 1
    TitleFont = 2
    SmallestReadableFont = 3

    @staticmethod
    def families() -> list[str]:
        return ["Segoe UI", "Consolas", "Arial"]

    @staticmethod
    def addApplicationFont(path: str) -> int:
        _p: str = path
        return 0

    @staticmethod
    def applicationFontFamilies(font_id: int) -> list[str]:
        _fid: int = font_id
        return []


class QDropEvent:
    """Drop event matching common `QtGui.QDropEvent` API."""

    _accepted: bool

    def __init__(self) -> None:
        self._accepted = False

    def acceptProposedAction(self) -> None:
        self._accepted = True

    def accept(self) -> None:
        self._accepted = True

    def ignore(self) -> None:
        self._accepted = False

    def isAccepted(self) -> bool:
        return self._accepted

    def mimeData(self) -> _QMimeData:
        return _QMimeData()


class QPainterPath:
    """Vector path builder matching common `QtGui.QPainterPath` API."""

    _pts: list[tuple[float, float]]

    def __init__(self) -> None:
        self._pts = []

    def moveTo(self, x: float, y: float) -> None:
        self._pts.append((x, y))

    def lineTo(self, x: float, y: float) -> None:
        self._pts.append((x, y))

    def quadTo(self, cx: float, cy: float, ex: float, ey: float) -> None:
        self._pts.append((cx, cy))
        self._pts.append((ex, ey))

    def cubicTo(
        self, c1x: float, c1y: float, c2x: float, c2y: float, ex: float, ey: float
    ) -> None:
        self._pts.append((c1x, c1y))
        self._pts.append((c2x, c2y))
        self._pts.append((ex, ey))

    def closeSubpath(self) -> None:
        if len(self._pts) > 0:
            self._pts.append(self._pts[0])

    def addRect(self, x: float, y: float, w: float, h: float) -> None:
        self._pts.append((x, y))
        self._pts.append((x + w, y))
        self._pts.append((x + w, y + h))
        self._pts.append((x, y + h))

    def addRoundedRect(
        self, x: float, y: float, w: float, h: float, rx: float, ry: float
    ) -> None:
        _rx: float = rx
        _ry: float = ry
        self.addRect(x, y, w, h)

    def addRoundedRectF(self, rect: QRectF, rx: float, ry: float) -> None:
        _rx: float = rx
        _ry: float = ry
        self.addRect(rect.x(), rect.y(), rect.width(), rect.height())

    def addEllipse(self, x: float, y: float, w: float, h: float) -> None:
        self.addRect(x, y, w, h)

    def addEllipseP(self, center: QPointF, rx: float, ry: float) -> None:
        self.addRect(center.x() - rx, center.y() - ry, rx * 2.0, ry * 2.0)

    def subtracted(self, other: QPainterPath) -> QPainterPath:
        _o: QPainterPath = other
        res: QPainterPath = QPainterPath()
        for pt in self._pts:
            res._pts.append(pt)
        return res

    def isEmpty(self) -> bool:
        return len(self._pts) == 0

    def elementCount(self) -> int:
        return len(self._pts)


class QSizePolicy:
    """Widget resize policy matching common `QtWidgets.QSizePolicy` API."""

    Fixed = 0
    Minimum = 1
    Maximum = 4
    Preferred = 5
    Expanding = 7
    MinimumExpanding = 3
    Ignored = 13

    _h_policy: int
    _v_policy: int
    _h_stretch: int
    _v_stretch: int

    def __init__(self, horizontal: int = 5, vertical: int = 5) -> None:
        self._h_policy = horizontal
        self._v_policy = vertical
        self._h_stretch = 0
        self._v_stretch = 0

    def horizontalPolicy(self) -> int:
        return self._h_policy

    def verticalPolicy(self) -> int:
        return self._v_policy

    def setHorizontalStretch(self, stretch: int) -> None:
        self._h_stretch = stretch

    def setVerticalStretch(self, stretch: int) -> None:
        self._v_stretch = stretch

    def horizontalStretch(self) -> int:
        return self._h_stretch

    def verticalStretch(self) -> int:
        return self._v_stretch


class QLayoutItem:
    """Layout entry wrapper matching common `QtWidgets.QLayoutItem` API."""

    _widget: QWidget | None

    def __init__(self, widget: QWidget | None = None) -> None:
        self._widget = widget

    def widget(self) -> QWidget | None:
        return self._widget

    def isEmpty(self) -> bool:
        return self._widget is None


_NEXT_GI_ID: list[int] = [1]


class QGraphicsItem:
    """Minimal base class shared by `QGraphicsPixmapItem` and `QGraphicsRectItem`."""

    _item_id: int
    _x: float
    _y: float
    _visible: bool

    def __init__(self) -> None:
        self._item_id = _NEXT_GI_ID[0]
        _NEXT_GI_ID[0] = _NEXT_GI_ID[0] + 1
        self._x = 0.0
        self._y = 0.0
        self._visible = True

    def setPos(self, x: float, y: float) -> None:
        self._x = x
        self._y = y

    def x(self) -> float:
        return self._x

    def y(self) -> float:
        return self._y

    def setVisible(self, visible: bool) -> None:
        self._visible = visible

    def isVisible(self) -> bool:
        return self._visible

    def boundingRect(self) -> QRectF:
        return QRectF(0.0, 0.0, 0.0, 0.0)


class QGraphicsPixmapItem(QGraphicsItem):
    """Graphics-scene pixmap item matching common `QtWidgets.QGraphicsPixmapItem` API."""

    _pixmap: QPixmap
    _opacity: float

    def __init__(self, pixmap: QPixmap | None = None) -> None:
        super().__init__()
        self._pixmap = pixmap if pixmap is not None else QPixmap(0, 0)
        self._opacity = 1.0

    def pixmap(self) -> QPixmap:
        return self._pixmap

    def setPixmap(self, pixmap: QPixmap) -> None:
        self._pixmap = pixmap

    def setOpacity(self, opacity: float) -> None:
        self._opacity = opacity

    def opacity(self) -> float:
        return self._opacity

    def boundingRect(self) -> QRectF:
        return self._pixmap.rect()


class QLinearGradient:
    """Linear color gradient matching common `QtGui.QLinearGradient` API."""

    _x1: float
    _y1: float
    _x2: float
    _y2: float
    _stops: list[tuple[float, QColor]]

    def __init__(
        self, x1: float = 0.0, y1: float = 0.0, x2: float = 0.0, y2: float = 0.0
    ) -> None:
        self._x1 = x1
        self._y1 = y1
        self._x2 = x2
        self._y2 = y2
        self._stops = []

    def setColorAt(self, pos: float, color: QColor) -> None:
        self._stops.append((pos, color))

    def stops(self) -> list[tuple[float, QColor]]:
        return self._stops

    def start(self) -> QPointF:
        return QPointF(self._x1, self._y1)

    def finalStop(self) -> QPointF:
        return QPointF(self._x2, self._y2)

    @staticmethod
    def from_points(p1: QPointF, p2: QPointF) -> QLinearGradient:
        return QLinearGradient(p1.x(), p1.y(), p2.x(), p2.y())


class QTextBrowser(QTextEdit):
    """Rich text browser widget matching common `QtWidgets.QTextBrowser` API."""

    _open_ext: bool
    _source: str

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("", parent)
        self._open_ext = False
        self._source = ""

    def setOpenExternalLinks(self, val: bool) -> None:
        self._open_ext = val

    def openExternalLinks(self) -> bool:
        return self._open_ext

    def setHtml(self, html: str) -> None:
        self.text_str = html

    def toHtml(self) -> str:
        return self.text_str

    def setSource(self, url: QUrl) -> None:
        self._source = url.toString()

    def source(self) -> str:
        return self._source


class QGraphicsScene(QObject):
    """2D graphics scene container matching common `QtWidgets.QGraphicsScene` API."""

    _items: list[QGraphicsItem]
    _rect: QRectF

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._items = []
        self._rect = QRectF(0.0, 0.0, 0.0, 0.0)

    def addItem(self, item: QGraphicsItem) -> None:
        self._items.append(item)

    def removeItem(self, item: QGraphicsItem) -> None:
        kept: list[QGraphicsItem] = []
        target_id: int = item._item_id
        for it in self._items:
            if it._item_id != target_id:
                kept.append(it)
        self._items = kept

    def addPixmap(self, pixmap: QPixmap) -> QGraphicsPixmapItem:
        it: QGraphicsPixmapItem = QGraphicsPixmapItem(pixmap)
        self._items.append(it)
        return it

    def items(self) -> list[QGraphicsItem]:
        return self._items

    def clear(self) -> None:
        self._items = []

    def setSceneRect(self, x: float, y: float, w: float, h: float) -> None:
        self._rect = QRectF(x, y, w, h)

    def setSceneRectF(self, rect: QRectF) -> None:
        self._rect = rect

    def sceneRect(self) -> QRectF:
        return self._rect


class QDialogButtonBox(QWidget):
    """Standard dialog button container matching common `QtWidgets.QDialogButtonBox` API."""

    NoButton = 0
    Ok = 1024
    Cancel = 4194304
    Yes = 16384
    No = 65536
    Save = 2048
    Apply = 33554432
    Close = 2097152

    _buttons: int
    accepted: _QSignal
    rejected: _QSignal

    def __init__(self, buttons: int = 0, parent: QWidget | None = None) -> None:
        super().__init__(parent, "buttonbox")
        self._buttons = buttons
        self.accepted = _QSignal()
        self.rejected = _QSignal()

    def standardButtons(self) -> int:
        return self._buttons

    def setStandardButtons(self, buttons: int) -> None:
        self._buttons = buttons


class QSystemTrayIcon(QObject):
    """System tray icon controller matching common `QtWidgets.QSystemTrayIcon` API."""

    NoIcon = 0
    Information = 1
    Warning = 2
    Critical = 3
    Unknown = 0
    Context = 1
    DoubleClick = 2
    Trigger = 3
    MiddleClick = 4

    _visible: bool
    _tooltip: str
    _icon: QIcon
    _menu: QMenu | None
    activated: _QSignal

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._visible = False
        self._tooltip = ""
        self._icon = QIcon()
        self._menu = None
        self.activated = _QSignal()

    def setIcon(self, icon: QIcon) -> None:
        self._icon = icon

    def icon(self) -> QIcon:
        return self._icon

    def setToolTip(self, tip: str) -> None:
        self._tooltip = tip

    def toolTip(self) -> str:
        return self._tooltip

    def setContextMenu(self, menu: QMenu) -> None:
        self._menu = menu

    def contextMenu(self) -> QMenu | None:
        return self._menu

    def show(self) -> None:
        self._visible = True

    def hide(self) -> None:
        self._visible = False

    def isVisible(self) -> bool:
        return self._visible

    def showMessage(
        self, title: str, msg: str, icon: int = 1, msecs: int = 10000
    ) -> None:
        _t: str = title
        _m: str = msg
        _i: int = icon
        _ms: int = msecs
        return

    @staticmethod
    def isSystemTrayAvailable() -> bool:
        return False

    @staticmethod
    def from_icon(icon: QIcon, parent: QObject | None = None) -> QSystemTrayIcon:
        tr: QSystemTrayIcon = QSystemTrayIcon(parent)
        tr.setIcon(icon)
        return tr


class _QTransform:
    _sx: float
    _sy: float

    def __init__(self, sx: float = 1.0, sy: float = 1.0) -> None:
        self._sx = sx
        self._sy = sy

    def m11(self) -> float:
        return self._sx

    def m22(self) -> float:
        return self._sy


class QGraphicsView(QWidget):
    """Viewport widget for `QGraphicsScene` matching common `QtWidgets.QGraphicsView` API."""

    NoDrag = 0
    ScrollHandDrag = 1
    AnchorUnderMouse = 1

    _scene: QGraphicsScene | None
    _scale_x: float
    _scale_y: float
    _drag_mode: int
    _anchor: int
    _frame_shape: int

    def __init__(self, scene: QGraphicsScene | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent, "graphicsview")
        self._scene = scene
        self._scale_x = 1.0
        self._scale_y = 1.0
        self._drag_mode = 0
        self._anchor = 0
        self._frame_shape = 0

    def setScene(self, scene: QGraphicsScene) -> None:
        self._scene = scene

    def scene(self) -> QGraphicsScene | None:
        return self._scene

    def scale(self, sx: float, sy: float) -> None:
        self._scale_x = self._scale_x * sx
        self._scale_y = self._scale_y * sy

    def resetTransform(self) -> None:
        self._scale_x = 1.0
        self._scale_y = 1.0

    def setRenderHint(self, hint: int, on: bool = True) -> None:
        _h: int = hint
        _o: bool = on

    def setRenderHints(self, hints: int, on: bool = True) -> None:
        _h: int = hints
        _o: bool = on

    def setDragMode(self, mode: int) -> None:
        self._drag_mode = mode

    def setTransformationAnchor(self, anchor: int) -> None:
        self._anchor = anchor

    def setBackgroundBrush(self, color: int) -> None:
        _c: int = color

    def setFrameShape(self, shape: int) -> None:
        self._frame_shape = shape

    def fitInView(self, item: QGraphicsItem, mode: int = 1) -> None:
        _it: QGraphicsItem = item
        _m: int = mode

    def transform(self) -> _QTransform:
        return _QTransform(self._scale_x, self._scale_y)

    def mapToScene(self, pt: QPoint) -> QPointF:
        return QPointF(float(pt.x()), float(pt.y()))


class QGraphicsRectItem(QGraphicsItem):
    """Rectangle graphics item matching common `QtWidgets.QGraphicsRectItem` API."""

    _rect: QRectF
    _brush: QBrush
    _pen: QPen

    def __init__(self, x: float = 0.0, y: float = 0.0, w: float = 0.0, h: float = 0.0) -> None:
        super().__init__()
        self._rect = QRectF(x, y, w, h)
        self._brush = QBrush()
        self._pen = QPen()

    @staticmethod
    def from_rect(rect: QRectF) -> QGraphicsRectItem:
        return QGraphicsRectItem(rect.x(), rect.y(), rect.width(), rect.height())

    def rect(self) -> QRectF:
        return self._rect

    def boundingRect(self) -> QRectF:
        return self._rect

    def setRect(self, x: float, y: float, w: float, h: float) -> None:
        self._rect = QRectF(x, y, w, h)

    def setRectF(self, rect: QRectF) -> None:
        self._rect = rect

    def setBrush(self, brush: QBrush) -> None:
        self._brush = brush

    def brush(self) -> QBrush:
        return self._brush

    def setPen(self, pen: QPen) -> None:
        self._pen = pen

    def pen(self) -> QPen:
        return self._pen


class QRunnable:
    """Task base class matching common `QtCore.QRunnable` API."""

    _auto_delete: bool

    def __init__(self) -> None:
        self._auto_delete = True

    def run(self) -> None:
        return

    def autoDelete(self) -> bool:
        return self._auto_delete

    def setAutoDelete(self, auto_delete: bool) -> None:
        self._auto_delete = auto_delete


class QThreadPool(QObject):
    """Single-threaded synchronous task runner facade matching `QtCore.QThreadPool`."""

    _max_threads: int

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._max_threads = 1

    def start(self, runnable: QRunnable) -> None:
        runnable.run()

    def maxThreadCount(self) -> int:
        return self._max_threads

    def setMaxThreadCount(self, count: int) -> None:
        self._max_threads = count if count >= 1 else 1

    def waitForDone(self, msecs: int = -1) -> bool:
        _m: int = msecs
        return True

    @staticmethod
    def globalInstance() -> QThreadPool:
        return QThreadPool()


class QKeyEvent(QEvent):
    """Keyboard event matching common `QtGui.QKeyEvent` API."""

    _key: int
    _text: str
    _mods: int

    def __init__(self, ev_type: int = 6, key: int = 0, mods: int = 0, text: str = "") -> None:
        super().__init__(ev_type)
        self._key = key
        self._mods = mods
        self._text = text

    def key(self) -> int:
        return self._key

    def text(self) -> str:
        return self._text

    def modifiers(self) -> int:
        return self._mods


class QAudioOutput(QObject):
    """Audio output control facade matching common `QtMultimedia.QAudioOutput` API."""

    _volume: float
    _muted: bool

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._volume = 1.0
        self._muted = False

    def volume(self) -> float:
        return self._volume

    def setVolume(self, volume: float) -> None:
        v: float = volume
        if v < 0.0:
            v = 0.0
        elif v > 1.0:
            v = 1.0
        self._volume = v

    def isMuted(self) -> bool:
        return self._muted

    def setMuted(self, muted: bool) -> None:
        self._muted = muted


class QMediaMetaData:
    """Media metadata map facade matching common `QtMultimedia.QMediaMetaData` API."""

    Title = 0
    ContributingArtist = 1
    AlbumArtist = 2
    AlbumTitle = 3
    CoverArtImage = 4
    ThumbnailImage = 5

    _vals: dict[int, str]

    def __init__(self) -> None:
        self._vals = {}

    def stringValue(self, key: int) -> str:
        if key in self._vals:
            return self._vals[key]
        return ""

    def value(self, key: int) -> QImage | None:
        _k: int = key
        return None

    def insert(self, key: int, value: str) -> None:
        self._vals[key] = value


class QSettings(QObject):
    """In-memory key-value settings facade matching common `QtCore.QSettings` API."""

    _org: str
    _app: str
    _store: dict[str, str]
    _bytes_store: dict[str, bytes]

    def __init__(self, org: str = "", app: str = "", parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._org = org
        self._app = app
        self._store = {}
        self._bytes_store = {}

    def value(self, key: str, default: str = "") -> str:
        if key in self._store:
            return self._store[key]
        return default

    def value_bool(self, key: str, default: bool = False) -> bool:
        if key in self._store:
            raw: str = self._store[key].lower()
            return raw == "true" or raw == "1"
        return default

    def value_int(self, key: str, default: int = 0) -> int:
        if key in self._store:
            return _parse_int(self._store[key], default)
        return default

    def value_bytes(self, key: str) -> bytes:
        if key in self._bytes_store:
            return self._bytes_store[key]
        return b""

    def setValue(self, key: str, val: str) -> None:
        self._store[key] = val

    def setValueBytes(self, key: str, val: bytes) -> None:
        self._bytes_store[key] = val


class QFontMetrics:
    """Approximate font metrics helper matching common `QtGui.QFontMetrics` API."""

    _pt: int

    def __init__(self, font: QFont) -> None:
        self._pt = font.pt_size if font.pt_size > 0 else 12

    def horizontalAdvance(self, text: str) -> int:
        return len(text) * ((self._pt * 6) // 10)

    def elidedText(self, text: str, mode: int, width: int) -> str:
        _m: int = mode
        if self.horizontalAdvance(text) <= width:
            return text
        return text


class QImageReader:
    """Image reader descriptor matching common `QtGui.QImageReader` API."""

    _path: str

    def __init__(self, path: str = "") -> None:
        self._path = path

    def setAutoTransform(self, enabled: bool) -> None:
        _e: bool = enabled

    def setScaledSize(self, size: QSize) -> None:
        _s: QSize = size

    def read(self) -> QImage:
        return QImage(0, 0, 5)

    def size(self) -> QSize:
        return QSize(0, 0)

    def transformation(self) -> int:
        return 0

    def format(self) -> bytes:
        return b""


class QMovie(QObject):
    """Animated image facade matching common `QtGui.QMovie` API."""

    _path: str
    _running: bool
    frameChanged: _QSignal

    def __init__(self, path: str = "", parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._path = path
        self._running = False
        self.frameChanged = _QSignal()

    def frameCount(self) -> int:
        return 0

    def currentImage(self) -> QImage:
        return QImage(0, 0, 5)

    def start(self) -> None:
        self._running = True

    def stop(self) -> None:
        self._running = False

    def isValid(self) -> bool:
        return len(self._path) > 0


class QRadialGradient:
    """Radial color gradient matching common `QtGui.QRadialGradient` API."""

    _cx: float
    _cy: float
    _rad: float
    _stops: list[tuple[float, QColor]]

    def __init__(self, cx: float = 0.0, cy: float = 0.0, radius: float = 1.0) -> None:
        self._cx = cx
        self._cy = cy
        self._rad = radius
        self._stops = []

    def setColorAt(self, pos: float, color: QColor) -> None:
        self._stops.append((pos, color))

    def stops(self) -> list[tuple[float, QColor]]:
        return self._stops

    @staticmethod
    def from_point(center: QPointF, radius: float) -> QRadialGradient:
        return QRadialGradient(center.x(), center.y(), radius)


class QStyle(_QStyle):
    """Widget style constants matching common `QtWidgets.QStyle` API."""

    SP_MediaPlay = 61
    SP_MediaPause = 62
    SP_MediaStop = 63
    SP_MediaSkipForward = 64
    SP_MediaSkipBackward = 65
    SP_MediaVolume = 66
    SP_MediaVolumeMuted = 67
    SP_DirOpenIcon = 22
    SP_FileIcon = 25
    SP_TrashIcon = 30
    SP_ArrowUp = 48
    SP_ArrowDown = 49
    SP_BrowserReload = 58
    SP_DialogCloseButton = 13


class QVideoWidget(QWidget):
    """Video surface widget facade matching common `QtMultimediaWidgets.QVideoWidget` API."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent, "videowidget")
        self.bg_rgb = (0, 0, 0)
        self.has_bg = True


class QTransform:
    """2D affine transform facade matching common `QtGui.QTransform` API."""

    _sx: float
    _sy: float
    _rot: float

    def __init__(self, sx: float = 1.0, sy: float = 1.0) -> None:
        self._sx = sx
        self._sy = sy
        self._rot = 0.0

    def m11(self) -> float:
        return self._sx

    def m22(self) -> float:
        return self._sy

    def rotate(self, angle: float) -> QTransform:
        self._rot = self._rot + angle
        return self

    def scale(self, sx: float, sy: float) -> QTransform:
        self._sx = self._sx * sx
        self._sy = self._sy * sy
        return self


class QMediaPlayer(QObject):
    """State-machine media player facade matching common `QtMultimedia.QMediaPlayer` API.

    Pure-FASM zero-DLL builds do not decode HTTP MP3/AAC/HLS audio streams natively.
    """

    StoppedState = 0
    PlayingState = 1
    PausedState = 2

    NoMedia = 0
    LoadingMedia = 1
    LoadedMedia = 2
    StalledMedia = 3
    BufferingMedia = 4
    BufferedMedia = 5
    EndOfMedia = 6
    InvalidMedia = 7
    NoError = 0

    _state: int
    _status: int
    _source: QUrl
    _audio_out: QAudioOutput | None
    _meta: QMediaMetaData
    _pos_ms: int
    _dur_ms: int
    _rate: float
    playbackStateChanged: _QSignal
    mediaStatusChanged: _QSignal
    metaDataChanged: _QSignal
    errorOccurred: _QSignal
    positionChanged: _QSignal
    durationChanged: _QSignal
    hasVideoChanged: _QSignal

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._state = 0
        self._status = 0
        self._source = QUrl("")
        self._audio_out = None
        self._meta = QMediaMetaData()
        self._pos_ms = 0
        self._dur_ms = 0
        self._rate = 1.0
        self.playbackStateChanged = _QSignal()
        self.mediaStatusChanged = _QSignal()
        self.metaDataChanged = _QSignal()
        self.errorOccurred = _QSignal()
        self.positionChanged = _QSignal()
        self.durationChanged = _QSignal()
        self.hasVideoChanged = _QSignal()

    def position(self) -> int:
        return self._pos_ms

    def duration(self) -> int:
        return self._dur_ms

    def setPosition(self, pos: int) -> None:
        self._pos_ms = pos if pos >= 0 else 0

    def setPlaybackRate(self, rate: float) -> None:
        self._rate = rate

    def setAudioOutput(self, output: QAudioOutput | None) -> None:
        self._audio_out = output

    def setVideoOutput(self, output: QObject | None) -> None:
        _o: QObject | None = output

    def audioOutput(self) -> QAudioOutput | None:
        return self._audio_out

    def setSource(self, source: QUrl) -> None:
        self._source = source
        self._status = 1 if not source.isEmpty() else 0

    def source(self) -> QUrl:
        return self._source

    def playbackState(self) -> int:
        return self._state

    def mediaStatus(self) -> int:
        return self._status

    def metaData(self) -> QMediaMetaData:
        return self._meta

    def play(self) -> None:
        if not self._source.isEmpty():
            self._state = 1
            self._status = 5

    def pause(self) -> None:
        if self._state == 1:
            self._state = 2

    def stop(self) -> None:
        self._state = 0
        self._status = 0

    def errorString(self) -> str:
        return ""
