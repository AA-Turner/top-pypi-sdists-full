"""Pure-FASM compiled `customtkinter` GUI engine (Win32/GDI32, zero Tcl/Tk/Python)."""

from __future__ import annotations

import math

from _pyfasmc_native import (
    clipboard_get,
    clipboard_set,
    os_getenv,
    pg_key_down,
    pg_set_caption,
    pg_surf_free,
)
from _tk_event import Event as Event
from matplotlib.figure import Figure, parse_hex_color
from PIL.ImageTk import PhotoImage, _TkInterp
from pygame._core import (
    CHAR_EV,
    K_BACKSPACE,
    K_DELETE,
    K_DOWN,
    K_END,
    K_ESCAPE,
    K_F1,
    K_F12,
    K_HOME,
    K_LCTRL,
    K_LEFT,
    K_PAGEDOWN,
    K_PAGEUP,
    K_RCTRL,
    K_RETURN,
    K_RIGHT,
    K_SPACE,
    K_TAB,
    K_UP,
    KEYDOWN,
    KEYUP,
    MOUSEBUTTONDOWN,
    MOUSEBUTTONUP,
    MOUSEMOTION,
    MOUSEWHEEL,
    QUIT,
    VIDEORESIZE,
    Font,
    K_a,
    K_c,
    K_v,
    K_x,
    K_z,
    Rect,
    Surface,
    Window,
    chr_utf8,
    delay,
    get_ticks,
)

_appearance_mode: str = "dark"
_NO_COLOR: tuple[str, str] = ("transparent", "transparent")
_TRANSPARENT_RGB: tuple[int, int, int] = (-1, -1, -1)


def set_appearance_mode(mode: str) -> None:
    global _appearance_mode
    lc: str = mode.lower()
    _appearance_mode = "light" if lc == "light" else "dark"


def get_appearance_mode() -> str:
    return _appearance_mode


_color_theme: str = "blue"


def set_default_color_theme(color_string: str) -> None:
    global _color_theme
    _color_theme = color_string.lower()


def _resolve_color(pair: tuple[str, str], mode: str) -> tuple[int, int, int]:
    spec: str = pair[1] if mode == "dark" else pair[0]
    if len(spec) == 0 or spec == "transparent":
        return _TRANSPARENT_RGB
    rgb: tuple[int, int, int] = parse_hex_color(spec)
    return rgb


def _char_from_code(code: int) -> str:
    s: str = chr_utf8(code)
    return s


def _parse_int_str(raw: str, fallback: int) -> int:
    s: str = raw.strip()
    if len(s) == 0:
        return fallback
    val: int = 0
    neg: bool = False
    i: int = 0
    if s[0] == "-":
        neg = True
        i = 1
    while i < len(s):
        ch: str = s[i]
        d: int = -1
        if ch == "0":
            d = 0
        elif ch == "1":
            d = 1
        elif ch == "2":
            d = 2
        elif ch == "3":
            d = 3
        elif ch == "4":
            d = 4
        elif ch == "5":
            d = 5
        elif ch == "6":
            d = 6
        elif ch == "7":
            d = 7
        elif ch == "8":
            d = 8
        elif ch == "9":
            d = 9
        if d < 0:
            return fallback
        val = val * 10 + d
        i += 1
    return -val if neg else val


def _parse_geometry(spec: str) -> tuple[int, int]:
    parts: list[str] = spec.lower().split("x")
    if len(parts) < 2:
        return 800, 600
    w: int = _parse_int_str(parts[0], 800)
    h_part: str = parts[1].split("+")[0]
    h: int = _parse_int_str(h_part, 600)
    return w if w > 100 else 100, h if h > 100 else 100


class CTkFont:
    size: int
    weight: str
    family: str
    slant: str

    def __init__(
        self,
        size: int = 13,
        weight: str = "normal",
        family: str = "Arial",
        slant: str = "roman",
    ) -> None:
        self.size = size
        self.weight = weight
        self.family = family
        self.slant = slant

    def cget(self, key: str) -> str:
        if key == "family":
            return self.family
        if key == "weight":
            return self.weight
        if key == "slant":
            return self.slant
        return ""

    def cget_int(self, key: str) -> int:
        if key == "size":
            return self.size
        return 0

    def to_font(self) -> Font:
        eff_fam: str = "Arial" if self.family == "Segoe UI" else self.family
        eff_sz: int = -self.size if self.size < 0 else self.size + 3
        return Font(eff_fam, eff_sz, self.weight == "bold")


class CTkCallbackOwner:
    """Polymorphic dispatch target for both widget subclasses and controller classes."""

    def _tk_ev_type_anchor(self) -> Event | None:
        return None

    def _dispatch_cb(self, cb_id: int, arg: str) -> None:
        _c: int = cb_id
        _a: str = arg
        return


class VarBase:
    """Polymorphic base class for Tkinter/CTk variables (String/Int/Boolean/Double)."""

    trace_modes: list[str]
    trace_cbs: list[int]
    trace_owners: list[CTkCallbackOwner | None]
    _tracing: bool

    def __init__(self) -> None:
        self.trace_modes = []
        self.trace_cbs = []
        self.trace_owners = []
        self._tracing = False

    def get_str(self) -> str:
        return ""

    def set_from_str(self, val: str) -> None:
        _v: str = val
        return

    def _fire_traces(self) -> None:
        if not self._tracing and len(self.trace_cbs) > 0:
            self._tracing = True
            i: int = 0
            while i < len(self.trace_cbs):
                if self.trace_modes[i] == "write" and self.trace_cbs[i] != 0:
                    own: CTkCallbackOwner | None = self.trace_owners[i]
                    if own is not None:
                        own._dispatch_cb(self.trace_cbs[i], "")
                i += 1
            self._tracing = False

    def trace_add_cb(
        self, mode: str, cb_id: int = 0, trace_owner: CTkCallbackOwner | None = None
    ) -> str:
        self.trace_modes.append(mode)
        self.trace_cbs.append(cb_id)
        self.trace_owners.append(trace_owner)
        return "trace_" + str(len(self.trace_cbs))


class StringVar(VarBase):
    value: str

    def __init__(self, value: str = "") -> None:
        super().__init__()
        self.value = value

    def get(self) -> str:
        return self.value

    def get_str(self) -> str:
        return self.value

    def set(self, value: str) -> None:
        self.value = value
        self._fire_traces()

    def set_from_str(self, val: str) -> None:
        self.set(val)


class BooleanVar(VarBase):
    value: bool

    def __init__(self, value: bool = False) -> None:
        super().__init__()
        self.value = value

    def get(self) -> bool:
        return self.value

    def get_str(self) -> str:
        return "1" if self.value else "0"

    def set(self, value: bool) -> None:
        self.value = value
        self._fire_traces()

    def set_from_str(self, val: str) -> None:
        lv: str = val.strip().lower()
        self.set(lv == "1" or lv == "true" or lv == "yes" or lv == "on")


class IntVar(VarBase):
    value: int

    def __init__(self, value: int = 0) -> None:
        super().__init__()
        self.value = value

    def get(self) -> int:
        return self.value

    def get_str(self) -> str:
        return str(self.value)

    def set(self, value: int) -> None:
        self.value = value
        self._fire_traces()

    def set_from_str(self, val: str) -> None:
        self.set(_parse_int_str(val, self.value))


class DoubleVar(VarBase):
    value: float

    def __init__(self, value: float = 0.0) -> None:
        super().__init__()
        self.value = value

    def get(self) -> float:
        return self.value

    def get_str(self) -> str:
        return str(self.value)

    def set(self, value: float) -> None:
        self.value = value
        self._fire_traces()

    def set_from_str(self, val: str) -> None:
        s: str = val.strip()
        if len(s) > 0:
            self.set(float(s))


class CTkBaseClass(CTkCallbackOwner):
    widget_kind: str
    parent: CTkBaseClass | None
    master: CTkBaseClass | None
    children: list[CTkBaseClass]
    layout_kind: str
    row: int
    column: int
    rowspan: int
    columnspan: int
    sticky: str
    pack_side: str
    pack_fill: str
    pack_expand: bool
    pack_weight: int
    pack_anchor: str
    place_x: int
    place_y: int
    place_w: int
    place_h: int
    fit_parent_w: bool
    wraplength: int
    is_combo: bool
    tv_cols: list[str]
    tv_col_ws: list[int]
    tv_heads: list[str]
    tv_rows: list[list[str]]
    tv_row_tags: list[str]
    tv_tag_bg: dict[str, str]
    tv_tag_fg: dict[str, str]
    tv_row_h: int
    tv_sel_idx: int
    tv_show_headings: bool
    tv_iids: list[str]
    tv_sel_iids: list[str]
    tv_scroll_y: int
    tv_head_cbs: list[int]
    tv_head_args: list[str]
    tv_head_owners: list[CTkCallbackOwner | None]
    list_items: list[str]
    list_sel_idx: int
    list_scroll_y: int
    show_char: str
    state_str: str
    cursor_pos: int
    sel_all: bool
    radio_val: str
    on_val: str
    off_val: str
    indicator_on: bool
    any_var: VarBase | None
    pb_mode: str
    pb_running: bool
    spin_inc: float
    menu_labels: list[str]
    menu_cbs: list[int]
    menu_args: list[str]
    menu_owners: list[CTkCallbackOwner | None]
    bind_seqs: list[str]
    bind_cbs: list[int]
    bind_args: list[str]
    bind_owners: list[CTkCallbackOwner | None]
    pad_l: int
    pad_r: int
    pad_t: int
    pad_b: int
    inner_pad_x: int
    inner_pad_y: int
    req_w: int
    req_h: int
    grid_rows: int
    grid_cols: int
    row_weights: dict[int, int]
    col_weights: dict[int, int]
    col_minsizes: dict[int, int]
    abs_x: int
    abs_y: int
    abs_w: int
    abs_h: int
    meas_w: int
    meas_h: int
    txt_cache_key: str
    txt_cache_w: int
    txt_cache_h: int
    txt_cache_surfs: list[Surface]
    txt_cache_ws: list[int]
    txt_cache_hs: list[int]
    txt_cache_tot_h: int
    txt_render_key: str
    txt_pad_x: int
    txt_pad_y: int
    fg_color: tuple[str, str]
    border_color: tuple[str, str]
    border_width: int
    corner_radius: int
    text_color: tuple[str, str]
    hover_color: tuple[str, str]
    selected_color: tuple[str, str]
    selected_hover_color: tuple[str, str]
    unselected_color: tuple[str, str]
    unselected_hover_color: tuple[str, str]
    text: str
    textvariable: StringVar | None
    font: CTkFont
    anchor: str
    justify: str
    cb_id: int
    cb_arg: str
    cb_owner: CTkCallbackOwner | None
    bind_owner: CTkCallbackOwner | None
    bind_return_cb: int
    hovered: bool
    hover_seg: int
    focused: bool
    values: list[str]
    seg_value: str
    fig: Figure | None
    canvas_surf: Surface | None
    canvas_w: int
    canvas_h: int
    canvas_dirty: bool
    destroyed: bool
    checked: bool
    num_val: float
    num_min: float
    num_max: float
    dragging: bool
    menu_open: bool
    bind_escape_cb: int
    bind_button1_cb: int
    bind_tv_select_cb: int
    bind_configure_cb: int
    last_cfg_w: int
    last_cfg_h: int
    _in_cfg: bool
    cv_ids: list[int]
    cv_kinds: list[str]
    cv_coords: list[list[float]]
    cv_fills: list[str]
    cv_outlines: list[str]
    cv_widths: list[float]
    cv_texts: list[str]
    cv_anchors: list[str]
    cv_fonts: list[CTkFont | None]
    win_hwnd: int
    entry_text: str
    placeholder_text: str
    placeholder_text_color: tuple[str, str]
    clip_buf: str
    image: PhotoImage | None
    compound: str
    icon_surf: Surface | None
    icon_src_id: int
    window_title: str
    visible: bool
    overrideredirect: bool
    close_cb: int
    close_owner: CTkCallbackOwner | None
    scroll_y: int
    scroll_max: int
    tk: _TkInterp

    def __init__(self, master: CTkBaseClass | None = None, kind: str = "frame") -> None:
        self.widget_kind = kind
        self.parent = master
        self.master = master
        self.tk = _TkInterp()
        self.children = []
        self.layout_kind = ""
        self.row = 0
        self.column = 0
        self.rowspan = 1
        self.columnspan = 1
        self.sticky = ""
        self.pack_side = "top"
        self.pack_fill = ""
        self.pack_expand = False
        self.pack_weight = 1
        self.pack_anchor = "center"
        self.place_x = 0
        self.place_y = 0
        self.place_w = 0
        self.place_h = 0
        self.fit_parent_w = False
        self.wraplength = 0
        self.is_combo = False
        self.tv_cols = []
        self.tv_col_ws = []
        self.tv_heads = []
        self.tv_rows = []
        self.tv_row_tags = []
        self.tv_tag_bg = {}
        self.tv_tag_fg = {}
        self.tv_row_h = 24
        self.tv_sel_idx = -1
        self.tv_show_headings = True
        self.tv_iids = []
        self.tv_sel_iids = []
        self.tv_scroll_y = 0
        self.tv_head_cbs = []
        self.tv_head_args = []
        self.tv_head_owners = []
        self.list_items = []
        self.list_sel_idx = -1
        self.list_scroll_y = 0
        self.show_char = ""
        self.state_str = "normal"
        self.cursor_pos = 0
        self.sel_all = False
        self.radio_val = ""
        self.on_val = "1"
        self.off_val = "0"
        self.indicator_on = True
        self.any_var = None
        self.pb_mode = "determinate"
        self.pb_running = False
        self.spin_inc = 1.0
        self.menu_labels = []
        self.menu_cbs = []
        self.menu_args = []
        self.menu_owners = []
        self.bind_seqs = []
        self.bind_cbs = []
        self.bind_args = []
        self.bind_owners = []
        self.pad_l = 0
        self.pad_r = 0
        self.pad_t = 0
        self.pad_b = 0
        self.inner_pad_x = 0
        self.inner_pad_y = 0
        self.req_w = 0
        self.req_h = 0
        self.grid_rows = 0
        self.grid_cols = 0
        self.row_weights = {}
        self.col_weights = {}
        self.col_minsizes = {}
        self.abs_x = 0
        self.abs_y = 0
        self.abs_w = 0
        self.abs_h = 0
        self.meas_w = 0
        self.meas_h = 0
        self.txt_cache_key = "\x01"
        self.txt_cache_w = 0
        self.txt_cache_h = 0
        self.txt_cache_surfs = []
        self.txt_cache_ws = []
        self.txt_cache_hs = []
        self.txt_cache_tot_h = 0
        self.txt_render_key = "\x01"
        self.txt_pad_x = 10
        self.txt_pad_y = 8
        self.fg_color = _NO_COLOR
        self.border_color = ("#CBD5E1", "#334155")
        self.border_width = 0
        self.corner_radius = 0
        self.text_color = ("#0F172A", "#F8FAFC")
        self.hover_color = ("#CBD5E1", "#334155")
        self.selected_color = ("#FFFFFF", "#111827")
        self.selected_hover_color = ("#F8FAFC", "#1E293B")
        self.unselected_color = ("#E2E8F0", "#1E293B")
        self.unselected_hover_color = ("#CBD5E1", "#334155")
        self.text = ""
        self.textvariable = None
        self.font = CTkFont(13, "normal")
        self.anchor = "center"
        self.justify = "left"
        self.cb_id = 0
        self.cb_arg = ""
        self.cb_owner = None
        self.bind_owner = None
        self.bind_return_cb = 0
        self.hovered = False
        self.hover_seg = -1
        self.focused = False
        self.values = []
        self.seg_value = ""
        self.fig = None
        self.canvas_surf = None
        self.canvas_w = 0
        self.canvas_h = 0
        self.canvas_dirty = True
        self.image = None
        self.compound = ""
        self.icon_surf = None
        self.icon_src_id = 0
        self.destroyed = False
        self.checked = False
        self.num_val = 0.0
        self.num_min = 0.0
        self.num_max = 1.0
        self.dragging = False
        self.menu_open = False
        self.bind_escape_cb = 0
        self.bind_button1_cb = 0
        self.bind_tv_select_cb = 0
        self.bind_configure_cb = 0
        self.last_cfg_w = -1
        self.last_cfg_h = -1
        self._in_cfg = False
        self.cv_ids = []
        self.cv_kinds = []
        self.cv_coords = []
        self.cv_fills = []
        self.cv_outlines = []
        self.cv_widths = []
        self.cv_texts = []
        self.cv_anchors = []
        self.cv_fonts = []
        self.win_hwnd = 0
        self.entry_text = ""
        self.placeholder_text = ""
        self.placeholder_text_color = ("#94A3B8", "#64748B")
        self.clip_buf = ""
        self.window_title = ""
        self.visible = True
        self.overrideredirect = False
        self.close_cb = 0
        self.close_owner = None
        self.scroll_y = 0
        self.scroll_max = 0
        if master is not None:
            master.children.append(self)

    def grid_rowconfigure(self, index: int, weight: int = 0, uniform: str = "") -> None:
        _u: str = uniform
        self.row_weights[index] = weight
        if index + 1 > self.grid_rows:
            self.grid_rows = index + 1

    def grid_columnconfigure(
        self, index: int, weight: int = 0, minsize: int = 0, uniform: str = ""
    ) -> None:
        _u: str = uniform
        self.col_weights[index] = weight
        if minsize > 0:
            self.col_minsizes[index] = minsize
        if index + 1 > self.grid_cols:
            self.grid_cols = index + 1

    def rowconfigure(self, index: int, weight: int = 0, uniform: str = "") -> None:
        self.grid_rowconfigure(index, weight, uniform)

    def columnconfigure(
        self, index: int, weight: int = 0, minsize: int = 0, uniform: str = ""
    ) -> None:
        self.grid_columnconfigure(index, weight, minsize, uniform)

    def grid(
        self,
        row: int = 0,
        column: int = 0,
        rowspan: int = 1,
        columnspan: int = 1,
        sticky: str = "",
        padx: tuple[int, int] = (0, 0),
        pady: tuple[int, int] = (0, 0),
        ipadx: int = 0,
        ipady: int = 0,
    ) -> None:
        self.layout_kind = "grid"
        self.row = row
        self.column = column
        self.rowspan = rowspan if rowspan >= 1 else 1
        self.columnspan = columnspan if columnspan >= 1 else 1
        self.sticky = sticky
        self.pad_l = padx[0]
        self.pad_r = padx[1]
        self.pad_t = pady[0]
        if ipadx > 0:
            self.req_w = self.req_w + 2 * ipadx
        if ipady > 0:
            self.req_h = self.req_h + 2 * ipady
        self.pad_b = pady[1]
        if self.parent is not None:
            if row + self.rowspan > self.parent.grid_rows:
                self.parent.grid_rows = row + self.rowspan
            if column + self.columnspan > self.parent.grid_cols:
                self.parent.grid_cols = column + self.columnspan

    def pack(
        self,
        padx: tuple[int, int] = (0, 0),
        pady: tuple[int, int] = (0, 0),
        fill: str = "",
        expand: bool = False,
        side: str = "",
        anchor: str = "",
        before: CTkBaseClass | None = None,
        after: CTkBaseClass | None = None,
        ipadx: int = 0,
        ipady: int = 0,
    ) -> None:
        _bf: CTkBaseClass | None = before
        _af: CTkBaseClass | None = after
        self.layout_kind = "pack"
        self.pad_l = padx[0]
        self.pad_r = padx[1]
        self.pad_t = pady[0]
        self.pad_b = pady[1]
        if ipadx > 0:
            self.req_w = self.req_w + 2 * ipadx
        if ipady > 0:
            self.req_h = self.req_h + 2 * ipady
        sd: str = side.lower()
        if sd == "left" or sd == "right" or sd == "bottom" or sd == "top":
            self.pack_side = sd
        else:
            self.pack_side = "top"
        fl: str = fill.lower()
        if fl == "x" or fl == "y" or fl == "both":
            self.pack_fill = fl
        else:
            self.pack_fill = ""
        self.pack_expand = expand
        an: str = anchor.lower()
        if len(an) > 0:
            self.pack_anchor = an
        else:
            self.pack_anchor = "center"

    def pack_configure(
        self,
        padx: tuple[int, int] = (0, 0),
        pady: tuple[int, int] = (0, 0),
        fill: str = "",
        expand: bool = False,
        side: str = "",
        anchor: str = "",
        before: CTkBaseClass | None = None,
        after: CTkBaseClass | None = None,
    ) -> None:
        self.pack(padx, pady, fill, expand, side, anchor, before, after)

    def pack_forget(self) -> None:
        self.layout_kind = ""

    def place(
        self,
        x: int = 0,
        y: int = 0,
        width: int = 0,
        height: int = 0,
        relx: float = 0.0,
        rely: float = 0.0,
        relwidth: float = 0.0,
        relheight: float = 0.0,
        anchor: str = "",
    ) -> None:
        _rx: float = relx
        _ry: float = rely
        _rw: float = relwidth
        _rh: float = relheight
        _an: str = anchor
        self.layout_kind = "place"
        self.place_x = x
        self.place_y = y
        self.place_w = width
        self.place_h = height
        if width > 0:
            self.req_w = width
            self.abs_w = width
        if height > 0:
            self.req_h = height
            self.abs_h = height

    def place_forget(self) -> None:
        self.layout_kind = ""
        self.abs_w = 0
        self.abs_h = 0

    def pack_propagate(self, flag: bool = True) -> None:
        _fl: bool = flag
        return

    def grid_propagate(self, flag: bool = True) -> None:
        _fl: bool = flag
        return

    def winfo_exists(self) -> bool:
        return not self.destroyed

    def winfo_ismapped(self) -> bool:
        return not self.destroyed and len(self.layout_kind) > 0

    def winfo_width(self) -> int:
        return self.abs_w if self.abs_w > 0 else self.req_w

    def winfo_height(self) -> int:
        return self.abs_h if self.abs_h > 0 else self.req_h

    def winfo_reqwidth(self) -> int:
        return self.req_w if self.req_w > 0 else self.abs_w

    def winfo_reqheight(self) -> int:
        return self.req_h if self.req_h > 0 else self.abs_h

    def winfo_x(self) -> int:
        return self.abs_x

    def winfo_y(self) -> int:
        return self.abs_y

    def winfo_rootx(self) -> int:
        return self.abs_x

    def winfo_rooty(self) -> int:
        return self.abs_y

    def winfo_screenwidth(self) -> int:
        return 1920

    def winfo_screenheight(self) -> int:
        return 1080

    def winfo_fpixels(self, number: str) -> float:
        s: str = number.strip()
        if len(s) == 0:
            return 0.0
        unit: str = s[len(s) - 1]
        num_s: str = s[: len(s) - 1] if unit in ("i", "c", "m", "p") else s
        val: float = float(num_s) if len(num_s) > 0 else 0.0
        if unit == "i":
            return val * 96.0
        if unit == "c":
            return val * (96.0 / 2.54)
        if unit == "m":
            return val * (96.0 / 25.4)
        if unit == "p":
            return val * (96.0 / 72.0)
        return val

    def winfo_toplevel(self) -> CTkBaseClass:
        cur: CTkBaseClass = self
        while cur.parent is not None:
            p: CTkBaseClass | None = cur.parent
            if p is None:
                break
            cur = p
        return cur

    def _root(self) -> CTkBaseClass:
        return self.winfo_toplevel()

    def winfo_containing(self, rootx: int, rooty: int) -> CTkBaseClass | None:
        _rx: int = rootx
        _ry: int = rooty
        return None

    def update(self) -> None:
        return

    def update_idletasks(self) -> None:
        return

    def focus_set(self) -> None:
        return

    def focus_force(self) -> None:
        return

    def focus(self) -> None:
        return

    def focus_get(self) -> CTkBaseClass | None:
        if self.focused:
            return self
        for ch in self.children:
            hit: CTkBaseClass | None = ch.focus_get()
            if hit is not None:
                return hit
        return None

    def _is_entry_focused(self) -> bool:
        hit: CTkBaseClass | None = self.focus_get()
        return hit is not None and hit.widget_kind == "entry" and not hit.is_combo

    def lift(self) -> None:
        return

    def unbind(self, sequence: str) -> None:
        _sq: str = sequence
        return

    def iconbitmap(self, bitmap: str = "", default: str = "") -> None:
        _bm: str = bitmap
        _df: str = default
        return

    def iconphoto(self, default: bool = False, image: PhotoImage | None = None) -> None:
        _d: bool = default
        _i: PhotoImage | None = image
        return

    def wm_iconphoto(self, default: bool = False, image: PhotoImage | None = None) -> None:
        _d: bool = default
        _i: PhotoImage | None = image
        return

    def yview_scroll(self, number: int, what: str = "units") -> None:
        _n: int = number
        _w: str = what
        return

    def xview_scroll(self, number: int, what: str = "units") -> None:
        _n: int = number
        _w: str = what
        return

    def yview_moveto(self, fraction: float) -> None:
        _f: float = fraction
        return

    def xview_moveto(self, fraction: float) -> None:
        _f: float = fraction
        return

    def _is_destroyed(self) -> bool:
        return self.destroyed

    def destroy(self) -> None:
        self.destroyed = True
        p: CTkBaseClass | None = self.parent
        if p is not None:
            kept: list[CTkBaseClass] = []
            for ch in p.children:
                if not ch.destroyed:
                    kept.append(ch)
            p.children = kept

    def configure(
        self,
        fg_color: tuple[str, str] | None = None,
        border_color: tuple[str, str] | None = None,
        border_width: int = -1,
        hover_color: tuple[str, str] | None = None,
        text: str | None = None,
        text_color: tuple[str, str] | None = None,
        bg: str | None = None,
        fg: str | None = None,
        foreground: str | None = None,
        background: str | None = None,
        activebackground: str | None = None,
        activeforeground: str | None = None,
        anchor: str | None = None,
        height: int = -1,
        state: str | None = None,
        wrap: str | None = None,
        selectbackground: str | None = None,
        selectforeground: str | None = None,
        highlightthickness: int = 0,
        cursor: str | None = None,
        cb_id: int = -1,
        cb_arg: str | None = None,
        scrollregion: tuple[int, int, int, int] | None = None,
        style: str | None = None,
        bootstyle: str | None = None,
        menu: CTkBaseClass | None = None,
        bd: int = -1,
        borderwidth: int = -1,
        relief: str | None = None,
        highlightbackground: str | None = None,
        insertbackground: str | None = None,
        padx: int = -1,
        pady: int = -1,
        spacing1: int = -1,
        spacing2: int = -1,
        spacing3: int = -1,
        image: PhotoImage | None = None,
        clear_image: bool = False,
        highlightcolor: str | None = None,
        disabledbackground: str | None = None,
        disabledforeground: str | None = None,
        readonlybackground: str | None = None,
        show: str | None = None,
        values: list[str] | None = None,
        wraplength: int = -1,
        cb_owner: CTkCallbackOwner | None = None,
    ) -> None:
        _ht: int = highlightthickness
        _cur: str | None = cursor
        _ab: str | None = activebackground
        _af: str | None = activeforeground
        if anchor is not None:
            self.anchor = anchor
        if state is not None:
            self.state_str = state
        _wr: str | None = wrap
        _sb: str | None = selectbackground
        _sf: str | None = selectforeground
        _sr: tuple[int, int, int, int] | None = scrollregion
        _sty: str | None = style
        _bs: str | None = bootstyle
        _mn: CTkBaseClass | None = menu
        _rl: str | None = relief
        _hb: str | None = highlightbackground
        _hc: str | None = highlightcolor
        _ib: str | None = insertbackground
        _dbg: str | None = disabledbackground
        _dfg: str | None = disabledforeground
        _rbg: str | None = readonlybackground
        if show is not None:
            self.show_char = show
        if wraplength >= 0:
            self.wraplength = wraplength
        _s1: int = spacing1
        _s2: int = spacing2
        _s3: int = spacing3
        if border_width >= 0:
            self.border_width = border_width
        if bd >= 0:
            self.border_width = bd
        if borderwidth >= 0:
            self.border_width = borderwidth
        if padx >= 0:
            self.pad_l = padx
            self.pad_r = padx
        if pady >= 0:
            self.pad_t = pady
            self.pad_b = pady
        if hover_color is not None:
            self.hover_color = hover_color
        if height >= 0:
            self.req_h = height
        if fg is not None and len(fg) > 0:
            self.text_color = (fg, fg)
        if foreground is not None and len(foreground) > 0:
            self.text_color = (foreground, foreground)
        if cb_id >= 0:
            self.cb_id = cb_id
        if cb_arg is not None:
            self.cb_arg = cb_arg
        if cb_owner is not None:
            self.cb_owner = cb_owner
        if fg_color is not None:
            self.fg_color = fg_color
        if border_color is not None:
            self.border_color = border_color
        if text is not None:
            self.text = text
        if text_color is not None:
            self.text_color = text_color
        if values is not None:
            self.values = list(values)
        if bg is not None and len(bg) > 0:
            self.fg_color = (bg, bg)
        if background is not None and len(background) > 0:
            self.fg_color = (background, background)
        if clear_image:
            self.image = None
            self.icon_src_id = 0
        elif image is not None:
            self.image = image
            self.icon_src_id = 0

    def config(
        self,
        fg_color: tuple[str, str] | None = None,
        border_color: tuple[str, str] | None = None,
        border_width: int = -1,
        hover_color: tuple[str, str] | None = None,
        text: str | None = None,
        text_color: tuple[str, str] | None = None,
        bg: str | None = None,
        fg: str | None = None,
        foreground: str | None = None,
        background: str | None = None,
        activebackground: str | None = None,
        activeforeground: str | None = None,
        anchor: str | None = None,
        height: int = -1,
        state: str | None = None,
        wrap: str | None = None,
        selectbackground: str | None = None,
        selectforeground: str | None = None,
        highlightthickness: int = 0,
        cursor: str | None = None,
        cb_id: int = -1,
        cb_arg: str | None = None,
        scrollregion: tuple[int, int, int, int] | None = None,
        style: str | None = None,
        bootstyle: str | None = None,
        menu: CTkBaseClass | None = None,
        bd: int = -1,
        borderwidth: int = -1,
        relief: str | None = None,
        highlightbackground: str | None = None,
        insertbackground: str | None = None,
        padx: int = -1,
        pady: int = -1,
        spacing1: int = -1,
        spacing2: int = -1,
        spacing3: int = -1,
        image: PhotoImage | None = None,
        clear_image: bool = False,
        highlightcolor: str | None = None,
        disabledbackground: str | None = None,
        disabledforeground: str | None = None,
        readonlybackground: str | None = None,
        show: str | None = None,
        values: list[str] | None = None,
        wraplength: int = -1,
        cb_owner: CTkCallbackOwner | None = None,
    ) -> None:
        self.configure(
            fg_color,
            border_color,
            border_width,
            hover_color,
            text,
            text_color,
            bg,
            fg,
            foreground,
            background,
            activebackground,
            activeforeground,
            anchor,
            height,
            state,
            wrap,
            selectbackground,
            selectforeground,
            highlightthickness,
            cursor,
            cb_id,
            cb_arg,
            scrollregion,
            style,
            bootstyle,
            menu,
            bd,
            borderwidth,
            relief,
            highlightbackground,
            insertbackground,
            padx,
            pady,
            spacing1,
            spacing2,
            spacing3,
            image,
            clear_image,
            highlightcolor,
            disabledbackground,
            disabledforeground,
            readonlybackground,
            show,
            values,
            wraplength,
            cb_owner,
        )

    def cget(self, key: str) -> str:
        if key == "bg" or key == "background":
            return self.fg_color[0]
        if key == "fg" or key == "foreground":
            return self.text_color[0]
        if key == "text":
            return self.text
        if key == "anchor":
            return self.anchor
        if key == "justify":
            return self.justify
        return ""

    def cget_int(self, key: str) -> int:
        if key == "height":
            return int(self.req_h)
        if key == "width":
            return int(self.req_w)
        if key == "bd" or key == "borderwidth":
            return int(self.border_width)
        return 0

    def bind_cb(
        self,
        event_name: str,
        cb_id: int,
        cb_arg: str = "",
        add: str = "",
        bind_owner: CTkCallbackOwner | None = None,
    ) -> None:
        norm: str = _norm_bind_seq(event_name)
        if bind_owner is not None:
            self.bind_owner = bind_owner
        if norm == "<Return>":
            self.bind_return_cb = cb_id
        elif norm == "<Escape>":
            self.bind_escape_cb = cb_id
        elif norm == "<Button-1>":
            self.bind_button1_cb = cb_id
        elif norm == "<<TreeviewSelect>>":
            self.bind_tv_select_cb = cb_id
        elif norm == "<Configure>":
            self.bind_configure_cb = cb_id
        if cb_id == 0:
            return
        if add != "+":
            kept_s: list[str] = []
            kept_c: list[int] = []
            kept_a: list[str] = []
            kept_o: list[CTkCallbackOwner | None] = []
            bi: int = 0
            while bi < len(self.bind_seqs):
                if self.bind_seqs[bi] != norm:
                    kept_s.append(self.bind_seqs[bi])
                    kept_c.append(self.bind_cbs[bi])
                    kept_a.append(self.bind_args[bi])
                    kept_o.append(self.bind_owners[bi])
                bi += 1
            self.bind_seqs = kept_s
            self.bind_cbs = kept_c
            self.bind_args = kept_a
            self.bind_owners = kept_o
        self.bind_seqs.append(norm)
        self.bind_cbs.append(cb_id)
        self.bind_args.append(cb_arg)
        self.bind_owners.append(bind_owner)

    def bind_all_cb(
        self,
        event_name: str,
        cb_id: int,
        cb_arg: str = "",
        add: str = "",
        bind_owner: CTkCallbackOwner | None = None,
    ) -> None:
        top: CTkBaseClass = self.winfo_toplevel()
        top.bind_cb(event_name, cb_id, cb_arg, add, bind_owner)

    def unbind_all(self, event_name: str) -> None:
        norm: str = _norm_bind_seq(event_name)
        top: CTkBaseClass = self.winfo_toplevel()
        kept_s: list[str] = []
        kept_c: list[int] = []
        kept_a: list[str] = []
        kept_o: list[CTkCallbackOwner | None] = []
        bi: int = 0
        while bi < len(top.bind_seqs):
            if top.bind_seqs[bi] != norm:
                kept_s.append(top.bind_seqs[bi])
                kept_c.append(top.bind_cbs[bi])
                kept_a.append(top.bind_args[bi])
                kept_o.append(top.bind_owners[bi])
            bi += 1
        top.bind_seqs = kept_s
        top.bind_cbs = kept_c
        top.bind_args = kept_a
        top.bind_owners = kept_o

    def tag_bind_cb(
        self,
        tag_name: str,
        event_name: str,
        cb_id: int,
        cb_arg: str = "",
        bind_owner: CTkCallbackOwner | None = None,
    ) -> None:
        _t: str = tag_name
        self.bind_cb(event_name, cb_id, cb_arg, "+", bind_owner)

    def protocol_cb(
        self, name: str, cb_id: int, cb_owner: CTkCallbackOwner | None = None
    ) -> None:
        if name == "WM_DELETE_WINDOW":
            self.close_cb = cb_id
            self.close_owner = cb_owner

    def after_cb(
        self,
        ms: int,
        cb_id: int,
        cb_arg: str = "",
        cb_owner: CTkCallbackOwner | None = None,
    ) -> str:
        top: CTkBaseClass = self.winfo_toplevel()
        if id(top) != id(self):
            return top.after_cb(ms, cb_id, cb_arg, cb_owner)
        _m: int = ms
        _c: int = cb_id
        _a: str = cb_arg
        _o: CTkCallbackOwner | None = cb_owner
        return "0"

    def after_cancel(self, job_id: str) -> None:
        top: CTkBaseClass = self.winfo_toplevel()
        if id(top) != id(self):
            top.after_cancel(job_id)
            return
        _j: str = job_id
        return

    def attributes(self, option: str, value: bool = False) -> None:
        _o: str = option
        _v: bool = value
        return

    def mark_dirty(self) -> None:
        self.canvas_dirty = True

    def winfo_children(self) -> list[CTkBaseClass]:
        return list(self.children)

    def clipboard_clear(self) -> None:
        self.clip_buf = ""

    def clipboard_append(self, text: str) -> None:
        self.clip_buf = self.clip_buf + text
        clipboard_set(self.clip_buf)

    def clipboard_get(self) -> str:
        if os_getenv("PYFASMC_HEADLESS_DIALOG", "") == "1":
            return self.clip_buf
        raw: str = clipboard_get()
        if len(raw) > 0:
            self.clip_buf = raw
        return self.clip_buf


class CTkFrame(CTkBaseClass):
    def __init__(
        self,
        master: CTkBaseClass,
        fg_color: tuple[str, str] = _NO_COLOR,
        corner_radius: int = 0,
        border_width: int = 0,
        border_color: tuple[str, str] = ("#CBD5E1", "#334155"),
        width: int = 0,
        height: int = 0,
        cursor: str = "",
    ) -> None:
        super().__init__(master, "frame")
        _cur: str = cursor
        self.fg_color = fg_color
        self.corner_radius = corner_radius
        self.border_width = border_width
        self.border_color = border_color
        self.req_w = width
        self.req_h = height


class CTkLabel(CTkBaseClass):
    def __init__(
        self,
        master: CTkBaseClass,
        text: str = "",
        textvariable: StringVar | None = None,
        font: CTkFont | None = None,
        text_color: tuple[str, str] = ("#0F172A", "#F8FAFC"),
        fg_color: tuple[str, str] = _NO_COLOR,
        corner_radius: int = 0,
        width: int = 0,
        height: int = 0,
        anchor: str = "center",
        justify: str = "left",
        wraplength: int = 0,
    ) -> None:
        super().__init__(master, "label")
        self.wraplength = wraplength if wraplength > 0 else 0
        self.text = text
        self.textvariable = textvariable
        self.font = font if font is not None else CTkFont(13, "normal")
        self.text_color = text_color
        self.fg_color = fg_color
        self.corner_radius = corner_radius
        self.req_w = width
        self.req_h = height
        self.anchor = anchor
        self.justify = justify


class CTkButton(CTkBaseClass):
    def __init__(
        self,
        master: CTkBaseClass,
        text: str = "",
        cb_id: int = 0,
        cb_arg: str = "",
        height: int = 30,
        width: int = 0,
        corner_radius: int = 8,
        fg_color: tuple[str, str] = ("#2563EB", "#3B82F6"),
        hover_color: tuple[str, str] = ("#1D4ED8", "#2563EB"),
        text_color: tuple[str, str] = ("#FFFFFF", "#FFFFFF"),
        border_color: tuple[str, str] = ("#CBD5E1", "#334155"),
        border_width: int = 0,
        font: CTkFont | None = None,
        cb_owner: CTkCallbackOwner | None = None,
    ) -> None:
        super().__init__(master, "button")
        self.text = text
        self.cb_id = cb_id
        self.cb_arg = cb_arg
        self.cb_owner = cb_owner
        self.req_w = width
        self.req_h = height
        self.corner_radius = corner_radius
        self.fg_color = fg_color
        self.hover_color = hover_color
        self.text_color = text_color
        self.border_color = border_color
        self.border_width = border_width
        self.font = font if font is not None else CTkFont(13, "bold")


class CTkEntry(CTkBaseClass):
    def __init__(
        self,
        master: CTkBaseClass,
        textvariable: StringVar | None = None,
        height: int = 34,
        width: int = 0,
        corner_radius: int = 8,
        fg_color: tuple[str, str] = ("#FFFFFF", "#111827"),
        border_color: tuple[str, str] = ("#CBD5E1", "#334155"),
        border_width: int = 1,
        text_color: tuple[str, str] = ("#0F172A", "#F8FAFC"),
        placeholder_text: str = "",
        font: CTkFont | None = None,
        justify: str = "left",
        placeholder_text_color: tuple[str, str] = ("#94A3B8", "#64748B"),
    ) -> None:
        super().__init__(master, "entry")
        self.placeholder_text = placeholder_text
        self.placeholder_text_color = placeholder_text_color
        self.textvariable = textvariable
        self.req_w = width
        self.req_h = height
        self.corner_radius = corner_radius
        self.fg_color = fg_color
        self.border_color = border_color
        self.border_width = border_width
        self.text_color = text_color
        self.font = font if font is not None else CTkFont(13, "normal")
        self.justify = justify

    def get(self) -> str:
        if self.textvariable is not None:
            return self.textvariable.get()
        return self.entry_text

    def insert(self, index: int, text: str) -> None:
        _idx: int = index
        cur: str = self.get()
        nxt: str = cur + text
        if self.textvariable is not None:
            self.textvariable.set(nxt)
        else:
            self.entry_text = nxt

    def delete(self, first: int, last: int = -1) -> None:
        cur: str = self.get()
        n: int = len(cur)
        a: int = first if first >= 0 else 0
        b: int = n if last < 0 or last > n else last
        if a > n:
            a = n
        nxt: str = cur[:a] + cur[b:]
        if self.textvariable is not None:
            self.textvariable.set(nxt)
        else:
            self.entry_text = nxt

    def select_range(self, start: int, end: str = "end") -> None:
        _s: int = start
        _e: str = end
        return

    def icursor(self, index: int) -> None:
        _idx: int = index
        return

    def selection_clear(self) -> None:
        return


class CTkCheckBox(CTkBaseClass):
    def __init__(
        self,
        master: CTkBaseClass,
        text: str = "",
        cb_id: int = 0,
        checked: bool = False,
        font: CTkFont | None = None,
        text_color: tuple[str, str] = ("#0F172A", "#F8FAFC"),
        fg_color: tuple[str, str] = ("#2563EB", "#3B82F6"),
        cb_owner: CTkCallbackOwner | None = None,
    ) -> None:
        super().__init__(master, "checkbox")
        self.text = text
        self.cb_id = cb_id
        self.cb_owner = cb_owner
        self.checked = checked
        self.font = font if font is not None else CTkFont(13, "normal")
        self.text_color = text_color
        self.fg_color = fg_color
        self.req_h = 26

    def get(self) -> int:
        return 1 if self.checked else 0

    def select(self) -> None:
        self.checked = True

    def deselect(self) -> None:
        self.checked = False


class CTkSwitch(CTkBaseClass):
    def __init__(
        self,
        master: CTkBaseClass,
        text: str = "",
        cb_id: int = 0,
        checked: bool = False,
        font: CTkFont | None = None,
        text_color: tuple[str, str] = ("#0F172A", "#F8FAFC"),
        fg_color: tuple[str, str] = ("#2563EB", "#3B82F6"),
        cb_owner: CTkCallbackOwner | None = None,
    ) -> None:
        super().__init__(master, "switch")
        self.text = text
        self.cb_id = cb_id
        self.cb_owner = cb_owner
        self.checked = checked
        self.font = font if font is not None else CTkFont(13, "normal")
        self.text_color = text_color
        self.fg_color = fg_color
        self.req_h = 26

    def get(self) -> int:
        return 1 if self.checked else 0

    def select(self) -> None:
        self.checked = True

    def deselect(self) -> None:
        self.checked = False


class CTkSlider(CTkBaseClass):
    def __init__(
        self,
        master: CTkBaseClass,
        from_: float = 0.0,
        to: float = 1.0,
        value: float = 0.0,
        cb_id: int = 0,
        width: int = 180,
        height: int = 20,
        fg_color: tuple[str, str] = ("#CBD5E1", "#334155"),
        progress_color: tuple[str, str] = ("#2563EB", "#3B82F6"),
        cb_owner: CTkCallbackOwner | None = None,
    ) -> None:
        super().__init__(master, "slider")
        self.num_min = from_
        self.num_max = to if to > from_ else from_ + 1.0
        self.num_val = value
        if self.num_val < self.num_min:
            self.num_val = self.num_min
        elif self.num_val > self.num_max:
            self.num_val = self.num_max
        self.cb_id = cb_id
        self.cb_owner = cb_owner
        self.req_w = width
        self.req_h = height
        self.fg_color = fg_color
        self.selected_color = progress_color

    def get(self) -> float:
        return self.num_val

    def set(self, val: float) -> None:
        v: float = val
        if v < self.num_min:
            v = self.num_min
        elif v > self.num_max:
            v = self.num_max
        self.num_val = v


class CTkProgressBar(CTkBaseClass):
    def __init__(
        self,
        master: CTkBaseClass,
        width: int = 180,
        height: int = 12,
        fg_color: tuple[str, str] = ("#CBD5E1", "#334155"),
        progress_color: tuple[str, str] = ("#2563EB", "#3B82F6"),
    ) -> None:
        super().__init__(master, "progressbar")
        self.num_min = 0.0
        self.num_max = 1.0
        self.num_val = 0.0
        self.req_w = width
        self.req_h = height
        self.corner_radius = 6
        self.fg_color = fg_color
        self.selected_color = progress_color

    def get(self) -> float:
        return self.num_val

    def set(self, val: float) -> None:
        v: float = val
        if v < 0.0:
            v = 0.0
        elif v > 1.0:
            v = 1.0
        self.num_val = v


class CTkOptionMenu(CTkBaseClass):
    def __init__(
        self,
        master: CTkBaseClass,
        values: list[str],
        cb_id: int = 0,
        width: int = 140,
        height: int = 30,
        fg_color: tuple[str, str] = ("#2563EB", "#3B82F6"),
        button_color: tuple[str, str] = ("#1D4ED8", "#2563EB"),
        button_hover_color: tuple[str, str] = ("#1E40AF", "#1D4ED8"),
        dropdown_fg_color: tuple[str, str] = ("#FFFFFF", "#1E293B"),
        dropdown_text_color: tuple[str, str] = ("#0F172A", "#F8FAFC"),
        dropdown_font: CTkFont | None = None,
        text_color: tuple[str, str] = ("#FFFFFF", "#FFFFFF"),
        corner_radius: int = 8,
        font: CTkFont | None = None,
        cb_owner: CTkCallbackOwner | None = None,
    ) -> None:
        super().__init__(master, "optionmenu")
        _bc: tuple[str, str] = button_color
        _bhc: tuple[str, str] = button_hover_color
        _dfg: tuple[str, str] = dropdown_fg_color
        _dtc: tuple[str, str] = dropdown_text_color
        _df: CTkFont | None = dropdown_font
        self.values = list(values)
        self.cb_id = cb_id
        self.cb_owner = cb_owner
        self.req_w = width
        self.req_h = height
        self.corner_radius = corner_radius
        self.fg_color = fg_color
        self.text_color = text_color
        self.font = font if font is not None else CTkFont(13, "normal")
        if self.values:
            self.seg_value = self.values[0]

    def get(self) -> str:
        return self.seg_value

    def set(self, value: str) -> None:
        self.seg_value = value


class CTkTextbox(CTkBaseClass):
    def __init__(
        self,
        master: CTkBaseClass,
        width: int = 240,
        height: int = 100,
        corner_radius: int = 8,
        fg_color: tuple[str, str] = ("#FFFFFF", "#111827"),
        border_color: tuple[str, str] = ("#CBD5E1", "#334155"),
        text_color: tuple[str, str] = ("#0F172A", "#F8FAFC"),
        font: CTkFont | None = None,
    ) -> None:
        super().__init__(master, "textbox")
        self.req_w = width
        self.req_h = height
        self.corner_radius = corner_radius
        self.fg_color = fg_color
        self.border_color = border_color
        self.border_width = 1
        self.text_color = text_color
        self.font = font if font is not None else CTkFont(13, "normal")

    def get(self, start: str = "1.0", end: str = "end") -> str:
        _s: str = start
        _e: str = end
        return self.entry_text

    def insert(self, index: str, text: str, tags: str = "") -> None:
        _i: str = index
        _tg: str = tags
        self.entry_text = self.entry_text + text

    def delete(self, start: str = "1.0", end: str = "end") -> None:
        _s: str = start
        _e: str = end
        self.entry_text = ""


class CTkSegmentedButton(CTkBaseClass):
    def __init__(
        self,
        master: CTkBaseClass,
        values: list[str],
        cb_id: int = 0,
        width: int = 108,
        height: int = 28,
        fg_color: tuple[str, str] = ("#E2E8F0", "#1E293B"),
        selected_color: tuple[str, str] = ("#FFFFFF", "#111827"),
        selected_hover_color: tuple[str, str] = ("#F8FAFC", "#1E293B"),
        unselected_color: tuple[str, str] = ("#E2E8F0", "#1E293B"),
        unselected_hover_color: tuple[str, str] = ("#CBD5E1", "#334155"),
        text_color: tuple[str, str] = ("#0F172A", "#F8FAFC"),
        font: CTkFont | None = None,
        cb_owner: CTkCallbackOwner | None = None,
    ) -> None:
        super().__init__(master, "segmented")
        self.values = list(values)
        self.cb_id = cb_id
        self.cb_owner = cb_owner
        self.req_w = width
        self.req_h = height
        self.corner_radius = 8
        self.fg_color = fg_color
        self.selected_color = selected_color
        self.selected_hover_color = selected_hover_color
        self.unselected_color = unselected_color
        self.unselected_hover_color = unselected_hover_color
        self.text_color = text_color
        self.font = font if font is not None else CTkFont(12, "bold")
        if self.values:
            self.seg_value = self.values[0]

    def set(self, value: str) -> None:
        self.seg_value = value

    def get(self) -> str:
        return self.seg_value


class CTkCanvasWidget(CTkBaseClass):
    def __init__(self, master: CTkBaseClass, fig: Figure) -> None:
        super().__init__(master, "canvas")
        self.fig = fig
        self.canvas_dirty = True


class CTkScrollbar(CTkBaseClass):
    """Lightweight scrollbar widget (`vertical` or `horizontal`)."""

    orientation: str

    def __init__(
        self,
        master: CTkBaseClass,
        orientation: str = "vertical",
        width: int = 12,
        height: int = 120,
        fg_color: tuple[str, str] = ("#E2E8F0", "#1E293B"),
        button_color: tuple[str, str] = ("#94A3B8", "#475569"),
        cb_id: int = 0,
    ) -> None:
        super().__init__(master, "scrollbar")
        self.orientation = orientation
        self.cb_id = cb_id
        self.req_w = width if orientation == "vertical" else 120
        self.req_h = height if orientation == "vertical" else 12
        self.fg_color = fg_color
        self.selected_color = button_color
        self.num_min = 0.0
        self.num_max = 0.4
        self.corner_radius = 6

    def set(self, first: float, last: float) -> None:
        lo: float = 0.0 if first < 0.0 else (1.0 if first > 1.0 else first)
        hi: float = 0.0 if last < 0.0 else (1.0 if last > 1.0 else last)
        if hi < lo:
            hi = lo
        self.num_min = lo
        self.num_max = hi


class CTkScrollableFrame(CTkFrame):
    """Scrollable container frame with a subtle integrated scrollbar indicator."""

    scroll_y: int

    def __init__(
        self,
        master: CTkBaseClass,
        width: int = 240,
        height: int = 200,
        corner_radius: int = 6,
        fg_color: tuple[str, str] = ("#F8FAFC", "#0F172A"),
    ) -> None:
        super().__init__(master, fg_color, corner_radius, 0, ("#CBD5E1", "#334155"), width, height)
        self.widget_kind = "scrollable_frame"
        self.scroll_y = 0


class CTkTabview(CTkBaseClass):
    """Tabbed container managing named `CTkFrame` pages."""

    tab_frames: list[CTkFrame]

    def __init__(
        self,
        master: CTkBaseClass,
        width: int = 320,
        height: int = 240,
        corner_radius: int = 8,
        fg_color: tuple[str, str] = ("#F1F5F9", "#0F172A"),
        segmented_button_fg_color: tuple[str, str] = ("#E2E8F0", "#1E293B"),
        segmented_button_selected_color: tuple[str, str] = ("#2563EB", "#3B82F6"),
        segmented_button_selected_hover_color: tuple[str, str] = ("#1D4ED8", "#2563EB"),
        segmented_button_unselected_color: tuple[str, str] = ("#E2E8F0", "#1E293B"),
        segmented_button_unselected_hover_color: tuple[str, str] = ("#CBD5E1", "#334155"),
        text_color: tuple[str, str] = ("#0F172A", "#F8FAFC"),
        cb_id: int = 0,
    ) -> None:
        super().__init__(master, "tabview")
        _sfg: tuple[str, str] = segmented_button_fg_color
        _ssh: tuple[str, str] = segmented_button_selected_hover_color
        _su: tuple[str, str] = segmented_button_unselected_color
        _suh: tuple[str, str] = segmented_button_unselected_hover_color
        self.req_w = width
        self.req_h = height
        self.corner_radius = corner_radius
        self.fg_color = fg_color
        self.selected_color = segmented_button_selected_color
        self.text_color = text_color
        self.cb_id = cb_id
        self.tab_frames = []
        self.values = []
        self.seg_value = ""

    def add(self, name: str) -> CTkFrame:
        fr: CTkFrame = CTkFrame(
            self, _NO_COLOR, 6, 0, ("#CBD5E1", "#334155"), self.req_w - 8, self.req_h - 40
        )
        self.values.append(name)
        self.tab_frames.append(fr)
        if len(self.seg_value) == 0:
            self.seg_value = name
        return fr

    def tab(self, name: str) -> CTkFrame:
        i: int = 0
        while i < len(self.values):
            if self.values[i] == name:
                return self.tab_frames[i]
            i += 1
        return self.add(name)

    def get(self) -> str:
        return self.seg_value

    def set(self, name: str) -> None:
        for nm in self.values:
            if nm == name:
                self.seg_value = name
                return

    def delete(self, name: str) -> None:
        new_vals: list[str] = []
        new_frs: list[CTkFrame] = []
        new_ch: list[CTkBaseClass] = []
        i: int = 0
        while i < len(self.values):
            if self.values[i] != name:
                new_vals.append(self.values[i])
                new_frs.append(self.tab_frames[i])
                new_ch.append(self.children[i])
            i += 1
        self.values = new_vals
        self.tab_frames = new_frs
        self.children = new_ch
        if self.seg_value == name:
            self.seg_value = self.values[0] if len(self.values) > 0 else ""


def _display_text(node: CTkBaseClass) -> str:
    if node.textvariable is not None:
        return node.textvariable.get()
    if node.widget_kind == "entry" or node.widget_kind == "textbox":
        return node.entry_text
    return node.text


def _measure_text_cached(node: CTkBaseClass, text: str) -> tuple[int, int]:
    eff_fsz: int = -node.font.size if node.font.size < 0 else node.font.size
    if len(text) == 0:
        return 0, eff_fsz + 6
    key: str = (
        text + "|" + str(node.font.size) + "|" + node.font.weight + "|" + str(node.wraplength)
    )
    if key == node.txt_cache_key:
        return node.txt_cache_w, node.txt_cache_h
    lines: list[str] = text.split("\n")
    f: Font = node.font.to_font()
    max_w: int = 0
    total_h: int = 0
    for ln in lines:
        if len(ln) == 0:
            total_h += eff_fsz + 5
        elif node.wraplength > 0:
            wrapped: list[str] = _wrap_line_pixels(f, ln, node.wraplength)
            for wl_s in wrapped:
                lw_w, lh_w = f.size_of(wl_s)
                if lw_w > max_w:
                    max_w = lw_w
                total_h += lh_w + 2
        else:
            lw, lh = f.size_of(ln)
            if lw > max_w:
                max_w = lw
            total_h += lh + 2
    node.txt_cache_key = key
    node.txt_cache_w = max_w
    node.txt_cache_h = total_h
    return max_w, total_h


def _pack_req(packed: list[CTkBaseClass], start: int) -> tuple[int, int]:
    rw: int = 0
    rh: int = 0
    i: int = len(packed) - 1
    while i >= start:
        ch: CTkBaseClass = packed[i]
        cw: int = ch.meas_w + ch.pad_l + ch.pad_r
        ch_h: int = ch.meas_h + ch.pad_t + ch.pad_b
        if ch.pack_side == "left" or ch.pack_side == "right":
            rw += cw
            if ch_h > rh:
                rh = ch_h
        else:
            rh += ch_h
            if cw > rw:
                rw = cw
        i -= 1
    return rw, rh


def _tabview_tab_width(node: CTkBaseClass) -> int:
    nt: int = len(node.values)
    if nt <= 0:
        return 0
    w: int = node.abs_w // nt
    if w > 140:
        return 140
    if w < 64 and node.abs_w >= 64 * nt:
        return 64
    return w


def _photo_size(node: CTkBaseClass) -> tuple[int, int]:
    if node.image is None:
        return 0, 0
    if node.image.image is not None:
        return node.image.image.width, node.image.image.height
    return node.image.width, node.image.height


def _measure_tree(node: CTkBaseClass) -> None:
    if node.widget_kind == "label":
        tw, th = _measure_text_cached(node, _display_text(node))
        iw, ih = _photo_size(node)
        cw: int = tw + (iw + 4 if iw > 0 and tw > 0 else iw)
        ch_m: int = th if th > ih else ih
        node.meas_w = node.req_w if node.req_w > cw else cw
        node.meas_h = node.req_h if node.req_h > ch_m else ch_m
        return
    if node.widget_kind == "button":
        tw, th = _measure_text_cached(node, node.text)
        iw_b, ih_b = _photo_size(node)
        if node.compound == "top" and iw_b > 0 and tw > 0:
            bw_need: int = (iw_b if iw_b > tw else tw) + 8
            bh_need: int = ih_b + th + 8
        elif iw_b > 0 and tw > 0:
            bw_need = iw_b + tw + 12
            bh_need = (ih_b if ih_b > th else th) + 8
        elif iw_b > 0:
            bw_need = iw_b + 10
            bh_need = ih_b + 8
        else:
            min_bw: int = tw + 8 if tw > 0 else 20
            bw_need = min_bw
            bh_need = th + 8
        node.meas_w = node.req_w if node.req_w > bw_need else bw_need
        node.meas_h = node.req_h if node.req_h > bh_need else bh_need
        return
    if node.widget_kind == "entry":
        node.meas_w = node.req_w if node.req_w > 60 else 60
        node.meas_h = node.req_h if node.req_h > 28 else 28
        return
    if node.widget_kind == "textbox":
        for ch_tm in node.children:
            _measure_tree(ch_tm)
        node.meas_w = node.req_w if node.req_w > 100 else 100
        node.meas_h = node.req_h if node.req_h > 60 else 60
        return
    if node.widget_kind == "checkbox":
        tw_c, th_c = _measure_text_cached(node, node.text)
        node.meas_w = node.req_w if node.req_w > tw_c + 30 else tw_c + 30
        node.meas_h = node.req_h if node.req_h > th_c + 4 else th_c + 4
        return
    if node.widget_kind == "radiobutton":
        tw_r, th_r = _measure_text_cached(node, node.text)
        node.meas_w = node.req_w if node.req_w > tw_r + 30 else tw_r + 30
        node.meas_h = node.req_h if node.req_h > th_r + 6 else th_r + 6
        return
    if node.widget_kind == "listbox":
        node.meas_w = node.req_w if node.req_w > 120 else 120
        node.meas_h = node.req_h if node.req_h > 80 else 80
        return
    if node.widget_kind == "spinbox":
        node.meas_w = node.req_w if node.req_w > 88 else 88
        node.meas_h = node.req_h if node.req_h > 28 else 28
        return
    if node.widget_kind == "switch":
        tw_s, th_s = _measure_text_cached(node, node.text)
        node.meas_w = node.req_w if node.req_w > tw_s + 52 else tw_s + 52
        node.meas_h = node.req_h if node.req_h > th_s + 4 else th_s + 4
        return
    if node.widget_kind == "slider":
        node.meas_w = node.req_w if node.req_w > 80 else 80
        node.meas_h = node.req_h if node.req_h > 20 else 20
        return
    if node.widget_kind == "progressbar":
        node.meas_w = node.req_w if node.req_w > 80 else 80
        node.meas_h = node.req_h if node.req_h > 10 else 10
        return
    if node.widget_kind == "optionmenu":
        node.meas_w = node.req_w if node.req_w > 100 else 100
        node.meas_h = node.req_h if node.req_h > 28 else 28
        return
    if node.widget_kind == "segmented":
        node.meas_w = node.req_w if node.req_w > 80 else 80
        node.meas_h = node.req_h if node.req_h > 24 else 24
        return
    if node.widget_kind == "canvas":
        node.meas_w = node.req_w if node.req_w > 240 else 240
        node.meas_h = node.req_h if node.req_h > 200 else 200
        return
    if node.widget_kind == "treeview":
        node.meas_w = node.req_w if node.req_w > 240 else 240
        node.meas_h = node.req_h if node.req_h > 160 else 160
        return
    if node.widget_kind == "scrollbar":
        node.meas_w = node.req_w if node.req_w > 10 else 10
        node.meas_h = node.req_h if node.req_h > 10 else 10
        return
    if node.widget_kind == "tabview":
        max_tw: int = 0
        max_th: int = 0
        for tch in node.children:
            _measure_tree(tch)
            if tch.meas_w > max_tw:
                max_tw = tch.meas_w
            if tch.meas_h > max_th:
                max_th = tch.meas_h
        need_tv_w: int = max_tw + 8 if max_tw + 8 > 160 else 160
        need_tv_h: int = max_th + 38 if max_th + 38 > 80 else 80
        node.meas_w = node.req_w if node.req_w > need_tv_w else need_tv_w
        node.meas_h = node.req_h if node.req_h > need_tv_h else need_tv_h
        return
    if node.widget_kind == "scrollable_frame":
        for ch_sf in node.children:
            if ch_sf.widget_kind != "toplevel":
                _measure_tree(ch_sf)
        node.meas_w = node.req_w if node.req_w > 120 else 120
        node.meas_h = node.req_h if node.req_h > 80 else 80
        return
    for ch in node.children:
        if ch.widget_kind != "toplevel":
            _measure_tree(ch)
    if not node.children:
        node.meas_w = node.req_w
        node.meas_h = node.req_h
        return
    packed: list[CTkBaseClass] = []
    gridded: list[CTkBaseClass] = []
    for ch_p in node.children:
        if ch_p.widget_kind == "toplevel":
            continue
        if ch_p.layout_kind == "pack":
            packed.append(ch_p)
        elif ch_p.layout_kind == "grid":
            gridded.append(ch_p)
    if packed and not gridded:
        pw_req, ph_req = _pack_req(packed, 0)
        if node.widget_kind == "frame" and len(node.text) > 0:
            ph_req += 20
        pw_req += node.inner_pad_x * 2
        ph_req += node.inner_pad_y * 2
        node.meas_w = node.req_w if node.req_w > pw_req else pw_req
        node.meas_h = node.req_h if node.req_h > ph_req else ph_req
        return
    if not packed and not gridded:
        node.meas_w = node.req_w
        node.meas_h = node.req_h
        return
    nrows: int = node.grid_rows if node.grid_rows > 0 else 1
    ncols: int = node.grid_cols if node.grid_cols > 0 else 1
    col_w: list[int] = [0] * ncols
    row_h: list[int] = [0] * nrows
    c_i: int = 0
    while c_i < ncols:
        ms: int = node.col_minsizes.get(c_i, 0)
        if ms > col_w[c_i]:
            col_w[c_i] = ms
        c_i += 1
    for ch in node.children:
        if ch.columnspan == 1 and ch.column < ncols:
            need_w: int = ch.meas_w + ch.pad_l + ch.pad_r
            if need_w > col_w[ch.column]:
                col_w[ch.column] = need_w
        if ch.rowspan == 1 and ch.row < nrows:
            need_h: int = ch.meas_h + ch.pad_t + ch.pad_b
            if need_h > row_h[ch.row]:
                row_h[ch.row] = need_h
    tot_cw: int = 0
    for v in col_w:
        tot_cw += v
    tot_rh: int = 0
    for v in row_h:
        tot_rh += v
    tot_cw += node.inner_pad_x * 2
    tot_rh += node.inner_pad_y * 2
    node.meas_w = node.req_w if node.req_w > tot_cw else tot_cw
    node.meas_h = node.req_h if node.req_h > tot_rh else tot_rh


def _layout_pack(packed: list[CTkBaseClass], cx: int, cy: int, cw: int, ch: int) -> None:
    i: int = 0
    n: int = len(packed)
    while i < n:
        w: CTkBaseClass = packed[i]
        side: str = w.pack_side
        px: int = cx
        py: int = cy
        pw: int = cw
        ph: int = ch
        if side == "left" or side == "right":
            req_w, _req_h = _pack_req(packed, i)
            slack_w: int = cw - req_w
            pw = w.meas_w + w.pad_l + w.pad_r
            if w.pack_expand and slack_w > 0:
                exp_h: int = 0
                j: int = i
                while j < n:
                    sj: str = packed[j].pack_side
                    if packed[j].pack_expand and (sj == "left" or sj == "right"):
                        wt_h: int = packed[j].pack_weight
                        exp_h += wt_h if wt_h > 0 else 1
                    j += 1
                my_wt_h: int = w.pack_weight if w.pack_weight > 0 else 1
                if exp_h > 0:
                    pw += (slack_w * my_wt_h) // exp_h
            if pw < 0:
                pw = 0
            if (
                (w.pack_expand or w.widget_kind == "checkbox")
                and i + 1 < n
            ):
                lat_w, _lat_h0 = _pack_req(packed, i + 1)
                if w.pack_expand and slack_w < 0:
                    rem_exp_wt: int = 0
                    je: int = i
                    while je < n:
                        se: str = packed[je].pack_side
                        if packed[je].pack_expand and (se == "left" or se == "right"):
                            wte: int = packed[je].pack_weight
                            rem_exp_wt += wte if wte > 0 else 1
                        je += 1
                    my_ew: int = w.pack_weight if w.pack_weight > 0 else 1
                    if rem_exp_wt > my_ew:
                        pw = (cw * my_ew) // rem_exp_wt
                    else:
                        max_pw_o: int = cw - lat_w
                        if max_pw_o < 0:
                            max_pw_o = 0
                        if pw > max_pw_o:
                            pw = max_pw_o
                else:
                    max_pw: int = cw - lat_w
                    min_pw: int = 80 if not w.pack_expand and cw >= 80 else 0
                    if max_pw < min_pw:
                        max_pw = min_pw
                    if pw > max_pw:
                        pw = max_pw
            if pw > cw:
                pw = cw
            if side == "left":
                px = cx
                cx += pw
            else:
                px = cx + cw - pw
            cw -= pw
            ph = ch
            py = cy
        else:
            _req_w2, req_h = _pack_req(packed, i)
            slack_h: int = ch - req_h
            ph = w.meas_h + w.pad_t + w.pad_b
            if w.pack_expand and slack_h > 0:
                exp_v: int = 0
                jv: int = i
                while jv < n:
                    sv: str = packed[jv].pack_side
                    if packed[jv].pack_expand and (sv == "top" or sv == "bottom"):
                        wt_v: int = packed[jv].pack_weight
                        exp_v += wt_v if wt_v > 0 else 1
                    jv += 1
                my_wt_v: int = w.pack_weight if w.pack_weight > 0 else 1
                if exp_v > 0:
                    ph += (slack_h * my_wt_v) // exp_v
            if ph < 0:
                ph = 0
            if w.pack_expand and i + 1 < n:
                _lat_w0, lat_h = _pack_req(packed, i + 1)
                max_ph: int = ch - lat_h
                if max_ph < 0:
                    max_ph = 0
                if ph > max_ph:
                    ph = max_ph
            if ph > ch:
                ph = ch
            if side == "top":
                py = cy
                cy += ph
            else:
                py = cy + ch - ph
            ch -= ph
            pw = cw
            px = cx
        ix: int = px + w.pad_l
        iy: int = py + w.pad_t
        iw: int = pw - w.pad_l - w.pad_r
        ih: int = ph - w.pad_t - w.pad_b
        if iw < 0:
            iw = 0
        if ih < 0:
            ih = 0
        if w.pack_fill == "x" or w.pack_fill == "both":
            aw: int = iw
        else:
            aw = w.meas_w if w.meas_w < iw else iw
        if w.pack_fill == "y" or w.pack_fill == "both":
            ah: int = ih
        else:
            ah = w.meas_h if w.meas_h < ih else ih
        an: str = w.pack_anchor
        if an == "w" or an == "nw" or an == "sw":
            ax: int = ix
        elif an == "e" or an == "ne" or an == "se":
            ax = ix + iw - aw
        else:
            ax = ix + (iw - aw) // 2
        if an == "n" or an == "nw" or an == "ne":
            ay: int = iy
        elif an == "s" or an == "sw" or an == "se":
            ay = iy + ih - ah
        else:
            ay = iy + (ih - ah) // 2
        w.abs_x = ax
        w.abs_y = ay
        w.abs_w = aw
        w.abs_h = ah
        _layout_children(w)
        i += 1


def _layout_children(node: CTkBaseClass) -> None:
    if not node.children:
        return
    if node.widget_kind == "tabview":
        ti: int = 0
        while ti < len(node.children):
            pg: CTkBaseClass = node.children[ti]
            pg.abs_x = node.abs_x + 4
            pg.abs_y = node.abs_y + 34
            pg.abs_w = node.abs_w - 8 if node.abs_w > 8 else 0
            pg.abs_h = node.abs_h - 38 if node.abs_h > 38 else 0
            if ti < len(node.values) and node.values[ti] == node.seg_value:
                _layout_children(pg)
            ti += 1
        return
    packed: list[CTkBaseClass] = []
    gridded: list[CTkBaseClass] = []
    placed: list[CTkBaseClass] = []
    for ch_l in node.children:
        if ch_l.widget_kind == "toplevel":
            continue
        if ch_l.layout_kind == "pack":
            packed.append(ch_l)
        elif ch_l.layout_kind == "grid":
            gridded.append(ch_l)
        elif ch_l.layout_kind == "place":
            placed.append(ch_l)
    if node.widget_kind == "scrollable_frame":
        sf_w: int = node.abs_w - 10 if node.abs_w > 10 else node.abs_w
        _pw_sf, ph_sf = _pack_req(packed, 0) if packed else (0, 0)
        max_sc: int = ph_sf - node.abs_h if ph_sf > node.abs_h else 0
        node.scroll_max = max_sc
        if node.scroll_y > max_sc:
            node.scroll_y = max_sc
        if node.scroll_y < 0:
            node.scroll_y = 0
        lay_h: int = ph_sf if ph_sf > node.abs_h else node.abs_h
        if packed:
            _layout_pack(packed, node.abs_x, node.abs_y - node.scroll_y, sf_w, lay_h)
        return
    if node.widget_kind == "canvas" and placed:
        max_ch_cv: int = 0
        for cp_c in placed:
            ch_h_c: int = cp_c.meas_h if cp_c.meas_h > 0 else cp_c.req_h
            if cp_c.place_y + ch_h_c > max_ch_cv:
                max_ch_cv = cp_c.place_y + ch_h_c
        max_sc_cv: int = max_ch_cv - node.abs_h if max_ch_cv > node.abs_h else 0
        node.scroll_max = max_sc_cv
        if node.scroll_y > max_sc_cv:
            node.scroll_y = max_sc_cv
        if node.scroll_y < 0:
            node.scroll_y = 0
        for cp_c2 in placed:
            cp_c2.abs_x = node.abs_x + cp_c2.place_x
            cp_c2.abs_y = node.abs_y + cp_c2.place_y - node.scroll_y
            cp_c2.abs_w = (
                node.abs_w
                if cp_c2.fit_parent_w
                else (cp_c2.place_w if cp_c2.place_w > 0 else cp_c2.meas_w)
            )
            cp_c2.abs_h = cp_c2.place_h if cp_c2.place_h > 0 else cp_c2.meas_h
            _layout_children(cp_c2)
        return
    ly_off: int = 18 if node.widget_kind == "frame" and len(node.text) > 0 else 0
    lay_ch_h: int = node.abs_h - ly_off - (2 if ly_off > 0 else 0)
    if lay_ch_h < 0:
        lay_ch_h = 0
    in_x: int = node.abs_x + node.inner_pad_x
    in_y: int = node.abs_y + ly_off + node.inner_pad_y
    in_w: int = node.abs_w - node.inner_pad_x * 2
    in_h: int = lay_ch_h - node.inner_pad_y * 2
    if in_w < 0:
        in_w = 0
    if in_h < 0:
        in_h = 0
    if packed:
        _layout_pack(packed, in_x, in_y, in_w, in_h)
    if node.widget_kind == "textbox" and len(placed) > 1:
        prev_pl_list: list[CTkBaseClass] = []
        for pl in placed:
            px_a: int = node.abs_x + pl.place_x
            py_a: int = node.abs_y + pl.place_y
            pw_a: int = pl.place_w if pl.place_w > 0 else pl.meas_w
            ph_a: int = pl.place_h if pl.place_h > 0 else pl.meas_h
            for prv in prev_pl_list:
                if px_a < prv.abs_x + prv.abs_w and px_a + pw_a > prv.abs_x:
                    min_y: int = prv.abs_y + prv.abs_h + 12
                    if py_a < min_y:
                        py_a = min_y
            pl.abs_x = px_a
            pl.abs_y = py_a
            pl.abs_w = pw_a
            pl.abs_h = ph_a
            _layout_children(pl)
            prev_pl_list.append(pl)
    else:
        for pl in placed:
            pl.abs_x = node.abs_x + pl.place_x
            pl.abs_y = node.abs_y + pl.place_y
            if pl.fit_parent_w and node.abs_w > 0:
                pl.abs_w = node.abs_w
            else:
                pl.abs_w = pl.place_w if pl.place_w > 0 else pl.meas_w
            pl.abs_h = pl.place_h if pl.place_h > 0 else pl.meas_h
            _layout_children(pl)
    if not gridded:
        return

    nrows: int = node.grid_rows if node.grid_rows > 0 else 1
    ncols: int = node.grid_cols if node.grid_cols > 0 else 1
    col_w: list[int] = [0] * ncols
    row_h: list[int] = [0] * nrows
    c_i: int = 0
    while c_i < ncols:
        ms: int = node.col_minsizes.get(c_i, 0)
        if ms > col_w[c_i]:
            col_w[c_i] = ms
        c_i += 1
    for ch in node.children:
        if ch.columnspan == 1 and ch.column < ncols:
            need_w: int = ch.meas_w + ch.pad_l + ch.pad_r
            if need_w > col_w[ch.column]:
                col_w[ch.column] = need_w
        if ch.rowspan == 1 and ch.row < nrows:
            need_h: int = ch.meas_h + ch.pad_t + ch.pad_b
            if need_h > row_h[ch.row]:
                row_h[ch.row] = need_h

    # Distribute extra width (or shrink overflow proportionally) across columns.
    sum_cw: int = 0
    for v in col_w:
        sum_cw += v
    extra_w: int = in_w - sum_cw
    if extra_w < 0 and sum_cw > 0:
        shrunk_tot: int = 0
        c_i = 0
        while c_i < ncols:
            nw: int = (col_w[c_i] * in_w) // sum_cw
            col_w[c_i] = nw
            shrunk_tot += nw
            c_i += 1
        if ncols > 0 and in_w > shrunk_tot:
            col_w[ncols - 1] += in_w - shrunk_tot
        extra_w = 0
    tot_cw_wt: int = 0
    c_i = 0
    while c_i < ncols:
        tot_cw_wt += node.col_weights.get(c_i, 0)
        c_i += 1
    if extra_w > 0 and tot_cw_wt > 0:
        given_w: int = 0
        last_wc: int = -1
        c_i = 0
        while c_i < ncols:
            wt: int = node.col_weights.get(c_i, 0)
            if wt > 0:
                add_w: int = (extra_w * wt) // tot_cw_wt
                col_w[c_i] += add_w
                given_w += add_w
                last_wc = c_i
            c_i += 1
        if last_wc >= 0 and extra_w > given_w:
            col_w[last_wc] += extra_w - given_w

    # Distribute extra height across weighted rows.
    sum_rh: int = 0
    for v in row_h:
        sum_rh += v
    extra_h: int = in_h - sum_rh
    tot_rh_wt: int = 0
    r_i: int = 0
    while r_i < nrows:
        tot_rh_wt += node.row_weights.get(r_i, 0)
        r_i += 1
    if extra_h > 0 and tot_rh_wt > 0:
        given_h: int = 0
        last_wr: int = -1
        r_i = 0
        while r_i < nrows:
            wtr: int = node.row_weights.get(r_i, 0)
            if wtr > 0:
                add_h: int = (extra_h * wtr) // tot_rh_wt
                row_h[r_i] += add_h
                given_h += add_h
                last_wr = r_i
            r_i += 1
        if last_wr >= 0 and extra_h > given_h:
            row_h[last_wr] += extra_h - given_h

    col_x: list[int] = [in_x]
    c_i = 0
    while c_i < ncols:
        col_x.append(col_x[c_i] + col_w[c_i])
        c_i += 1
    row_y: list[int] = [in_y]
    r_i = 0
    while r_i < nrows:
        row_y.append(row_y[r_i] + row_h[r_i])
        r_i += 1

    for ch in node.children:
        c0: int = ch.column if ch.column < ncols else ncols - 1
        c1: int = c0 + ch.columnspan
        if c1 > ncols:
            c1 = ncols
        r0: int = ch.row if ch.row < nrows else nrows - 1
        r1: int = r0 + ch.rowspan
        if r1 > nrows:
            r1 = nrows
        cell_x: int = col_x[c0] + ch.pad_l
        cell_y: int = row_y[r0] + ch.pad_t
        cell_w: int = col_x[c1] - col_x[c0] - ch.pad_l - ch.pad_r
        cell_h: int = row_y[r1] - row_y[r0] - ch.pad_t - ch.pad_b
        if cell_w < 0:
            cell_w = 0
        if cell_h < 0:
            cell_h = 0
        mw: int = ch.meas_w
        mh: int = ch.meas_h
        has_w: bool = "w" in ch.sticky
        has_e: bool = "e" in ch.sticky
        has_n: bool = "n" in ch.sticky
        has_s: bool = "s" in ch.sticky
        if has_w and has_e:
            ch.abs_x = cell_x
            ch.abs_w = cell_w
        else:
            ch.abs_w = mw if mw < cell_w else cell_w
            if has_w:
                ch.abs_x = cell_x
            elif has_e:
                ch.abs_x = cell_x + cell_w - ch.abs_w
            else:
                ch.abs_x = cell_x + (cell_w - ch.abs_w) // 2
        if has_n and has_s:
            ch.abs_y = cell_y
            ch.abs_h = cell_h
        else:
            ch.abs_h = mh if mh < cell_h else cell_h
            if has_n:
                ch.abs_y = cell_y
            elif has_s:
                ch.abs_y = cell_y + cell_h - ch.abs_h
            else:
                ch.abs_y = cell_y + (cell_h - ch.abs_h) // 2
        _layout_children(ch)


def _wrap_line_pixels(f: Font, ln: str, max_w: int) -> list[str]:
    words: list[str] = ln.split(" ")
    if len(words) <= 1:
        return [ln]
    out: list[str] = []
    cur: str = ""
    wi: int = 0
    while wi < len(words):
        wd: str = words[wi]
        cand: str = wd if len(cur) == 0 else cur + " " + wd
        if len(cand) == 0:
            wi += 1
            continue
        cs: Surface = f.render(cand, 0, 0, 0)
        cw_px: int = cs.width
        pg_surf_free(cs.handle)
        if cw_px <= max_w or len(cur) == 0:
            cur = cand
        else:
            out.append(cur)
            cur = wd
        wi += 1
    if len(cur) > 0:
        out.append(cur)
    return out if len(out) > 0 else [ln]


def _render_multiline_cached(
    surf: Surface,
    node: CTkBaseClass,
    text: str,
    x: int,
    y: int,
    w: int,
    h: int,
    rgb: tuple[int, int, int],
    anchor: str,
    justify: str,
) -> None:
    if len(text) == 0:
        return
    do_wrap: bool = (node.widget_kind == "textbox" or node.wraplength > 0) and w > 40
    wrap_lim: int = node.wraplength if (node.wraplength > 0 and node.wraplength < w) else w
    wrap_tag: str = str(wrap_lim) if do_wrap else "0"
    rkey: str = (
        text
        + "|"
        + str(rgb[0])
        + ","
        + str(rgb[1])
        + ","
        + str(rgb[2])
        + "|"
        + str(node.font.size)
        + "|"
        + node.font.weight
        + "|"
        + wrap_tag
    )
    if rkey != node.txt_render_key:
        for old_s in node.txt_cache_surfs:
            pg_surf_free(old_s.handle)
        f: Font = node.font.to_font()
        lines: list[str] = text.split("\n")
        surfs: list[Surface] = []
        ws: list[int] = []
        hs: list[int] = []
        total_h: int = 0
        eff_fsz: int = -node.font.size if node.font.size < 0 else node.font.size
        for ln in lines:
            if len(ln) == 0:
                surfs.append(Surface(1, 1))
                ws.append(0)
                hs.append(eff_fsz + 4)
                total_h += eff_fsz + 4
            else:
                ls: Surface = f.render(ln, rgb[0], rgb[1], rgb[2])
                if do_wrap and ls.width > wrap_lim:
                    pg_surf_free(ls.handle)
                    wrapped: list[str] = _wrap_line_pixels(f, ln, wrap_lim)
                    for wl in wrapped:
                        wls: Surface = f.render(wl, rgb[0], rgb[1], rgb[2])
                        surfs.append(wls)
                        ws.append(wls.width)
                        hs.append(wls.height + 2)
                        total_h += wls.height + 2
                else:
                    surfs.append(ls)
                    ws.append(ls.width)
                    hs.append(ls.height + 2)
                    total_h += ls.height + 2
        node.txt_cache_surfs = surfs
        node.txt_cache_ws = ws
        node.txt_cache_hs = hs
        node.txt_cache_tot_h = total_h
        node.txt_render_key = rkey
    cy: int = y
    if anchor == "n" or anchor == "nw" or anchor == "ne":
        cy = y
    elif anchor == "s" or anchor == "sw" or anchor == "se":
        cy = y + h - node.txt_cache_tot_h
    else:
        cy = y + (h - node.txt_cache_tot_h) // 2
    i: int = 0
    while i < len(node.txt_cache_surfs):
        if node.txt_cache_ws[i] > 0:
            lx: int = x
            if justify == "right" or anchor == "e" or anchor == "ne" or anchor == "se":
                lx = x + w - node.txt_cache_ws[i]
            elif anchor == "w" or anchor == "nw" or anchor == "sw" or (
                justify == "left" and node.wraplength > 0
            ):
                lx = x
            else:
                lx = x + (w - node.txt_cache_ws[i]) // 2
            surf.blit(node.txt_cache_surfs[i], lx, cy)
        cy += node.txt_cache_hs[i]
        i += 1


def _render_multiline(
    surf: Surface,
    text: str,
    x: int,
    y: int,
    w: int,
    h: int,
    font: CTkFont,
    rgb: tuple[int, int, int],
    anchor: str,
    justify: str,
) -> None:
    if len(text) == 0:
        return
    f: Font = font.to_font()
    ls: Surface = f.render(text, rgb[0], rgb[1], rgb[2])
    lx: int = x + (w - ls.width) // 2
    ly: int = y + (h - ls.height) // 2
    if anchor == "w" or anchor == "nw" or anchor == "sw":
        lx = x
    elif justify == "right" or anchor == "e" or anchor == "ne" or anchor == "se":
        lx = x + w - ls.width
    if anchor == "n" or anchor == "nw" or anchor == "ne":
        ly = y
    elif anchor == "s" or anchor == "sw" or anchor == "se":
        ly = y + h - ls.height
    surf.blit(ls, lx, ly)


def _ensure_icon_surf(node: CTkBaseClass) -> Surface | None:
    if node.image is None or node.image.image is None:
        return None
    img_id: int = id(node.image.image)
    if node.icon_surf is not None and node.icon_src_id == img_id:
        return node.icon_surf
    if node.icon_surf is not None:
        pg_surf_free(node.icon_surf.handle)
        node.icon_surf = None
    im = node.image.image
    if im.width <= 0 or im.height <= 0:
        return None
    s: Surface = Surface(im.width, im.height)
    s.fill_rgba(0, 0, 0, 0)
    y: int = 0
    while y < im.height:
        row: int = y * im.width
        x: int = 0
        while x < im.width:
            px: int = im.pixels[row + x]
            aa: int = (px >> 24) & 255
            if aa > 0:
                s.set_at_rgba(x, y, (px >> 16) & 255, (px >> 8) & 255, px & 255, aa)
            x += 1
        y += 1
    if len(im.text_ops) > 0:
        for op_t in im.text_ops:
            if len(op_t[2]) > 0:
                ft_o: Font = Font("Lucida Sans Unicode", op_t[7], False)
                ts_o: Surface = ft_o.render(op_t[2], op_t[3], op_t[4], op_t[5])
                s.blit(ts_o, op_t[0], op_t[1])
                pg_surf_free(ts_o.handle)
    node.icon_surf = s
    node.icon_src_id = img_id
    return s


def _render_treeview(surf: Surface, node: CTkBaseClass, mode: str) -> None:
    is_dark: bool = mode == "dark"
    bg_even: tuple[int, int, int] = parse_hex_color("#0F172A" if is_dark else "#FFFFFF")
    bg_odd: tuple[int, int, int] = parse_hex_color("#131C31" if is_dark else "#F8FAFC")
    hdr_bg: tuple[int, int, int] = parse_hex_color("#1E293B" if is_dark else "#E2E8F0")
    sel_bg: tuple[int, int, int] = parse_hex_color("#1E3A5F" if is_dark else "#DBEAFE")
    grid_c: tuple[int, int, int] = parse_hex_color("#263348" if is_dark else "#CBD5E1")
    txt_c: tuple[int, int, int] = parse_hex_color("#E2E8F0" if is_dark else "#0F172A")
    hdr_c: tuple[int, int, int] = parse_hex_color("#F8FAFC" if is_dark else "#1E293B")
    surf.rect_ex(
        node.abs_x, node.abs_y, node.abs_w, node.abs_h,
        bg_even[0], bg_even[1], bg_even[2], 255, 0, 0,
    )
    surf.rect_ex(
        node.abs_x, node.abs_y, node.abs_w, node.abs_h,
        grid_c[0], grid_c[1], grid_c[2], 255, 1, 0,
    )
    rh_sc: int = node.tv_row_h if node.tv_row_h >= 16 else 24
    hdr_h_sc: int = rh_sc if node.tv_show_headings else 0
    vis_h_sc: int = node.abs_h - hdr_h_sc
    if vis_h_sc < 0:
        vis_h_sc = 0
    tot_h_sc: int = len(node.tv_rows) * rh_sc
    max_sc_tv: int = tot_h_sc - vis_h_sc if tot_h_sc > vis_h_sc else 0
    node.scroll_max = max_sc_tv
    if node.tv_scroll_y > max_sc_tv:
        node.tv_scroll_y = max_sc_tv
    if node.tv_scroll_y < 0:
        node.tv_scroll_y = 0
    start_row: int = node.tv_scroll_y // rh_sc if rh_sc > 0 else 0
    ncols: int = len(node.tv_cols)
    if ncols == 0:
        if node.tv_show_headings or len(node.tv_rows) == 0:
            return
        rh_t: int = rh_sc
        f_tree: Font = Font("Lucida Sans Unicode", 13, False)
        ty_t: int = node.abs_y + 1
        max_yt: int = node.abs_y + node.abs_h - 1
        rti: int = start_row
        while rti < len(node.tv_rows) and ty_t < max_yt:
            row_ht: int = rh_t if ty_t + rh_t <= max_yt else max_yt - ty_t
            ri_iid_t: str = node.tv_iids[rti] if rti < len(node.tv_iids) else ""
            is_sel_t: bool = (rti == node.tv_sel_idx) or (
                len(ri_iid_t) > 0 and ri_iid_t in node.tv_sel_iids
            )
            if is_sel_t:
                rbg_t: tuple[int, int, int] = sel_bg
            elif (rti % 2) == 1:
                rbg_t = bg_odd
            else:
                rbg_t = bg_even
            surf.rect_ex(
                node.abs_x + 1, ty_t, node.abs_w - 2, row_ht,
                rbg_t[0], rbg_t[1], rbg_t[2], 255, 0, 0,
            )
            tvals: list[str] = node.tv_rows[rti]
            tlabel: str = tvals[0] if len(tvals) > 0 else ""
            if len(tlabel) > 0 and node.abs_w > 12:
                surf.set_clip(Rect(node.abs_x + 4, ty_t, node.abs_w - 8, row_ht))
                ts_tr: Surface = f_tree.render(tlabel, txt_c[0], txt_c[1], txt_c[2])
                surf.blit(ts_tr, node.abs_x + 8, ty_t + (row_ht - ts_tr.height) // 2)
                pg_surf_free(ts_tr.handle)
                surf.set_clip(None)
            ty_t += rh_t
            rti += 1
        return
    rh: int = rh_sc
    f_hdr: Font = Font("Lucida Sans Unicode", 13, True)
    f_cell: Font = Font("Lucida Sans Unicode", 13, False)
    cur_y: int = node.abs_y
    if node.tv_show_headings:
        surf.rect_ex(
            node.abs_x, cur_y, node.abs_w, rh, hdr_bg[0], hdr_bg[1], hdr_bg[2], 255, 0, 0
        )
        cx_h: int = node.abs_x
        ci: int = 0
        while ci < ncols and cx_h < node.abs_x + node.abs_w:
            cw_h: int = node.tv_col_ws[ci] if ci < len(node.tv_col_ws) else 88
            if cw_h < 24:
                cw_h = 24
            vis_w_h: int = cw_h
            if cx_h + vis_w_h > node.abs_x + node.abs_w:
                vis_w_h = node.abs_x + node.abs_w - cx_h
            htxt: str = node.tv_heads[ci] if ci < len(node.tv_heads) else node.tv_cols[ci]
            if len(htxt) > 0 and vis_w_h > 4:
                surf.set_clip(Rect(cx_h + 1, cur_y + 1, vis_w_h - 2, rh - 2))
                hs_s: Surface = f_hdr.render(htxt, hdr_c[0], hdr_c[1], hdr_c[2])
                hx_t: int = cx_h + (cw_h - hs_s.width) // 2
                if hx_t < cx_h + 3:
                    hx_t = cx_h + 3
                surf.blit(hs_s, hx_t, cur_y + (rh - hs_s.height) // 2)
                pg_surf_free(hs_s.handle)
                surf.set_clip(None)
            cx_h += cw_h
            if cx_h < node.abs_x + node.abs_w:
                surf.line(
                    cx_h, cur_y, cx_h, node.abs_y + node.abs_h, grid_c[0], grid_c[1], grid_c[2]
                )
            ci += 1
        cur_y += rh
        surf.line(
            node.abs_x, cur_y, node.abs_x + node.abs_w, cur_y, grid_c[0], grid_c[1], grid_c[2]
        )
    max_y: int = node.abs_y + node.abs_h
    ri: int = start_row
    while cur_y < max_y:
        row_h: int = rh if cur_y + rh <= max_y else max_y - cur_y
        rtag: str = node.tv_row_tags[ri] if ri < len(node.tv_row_tags) else ""
        has_fg: bool = False
        rfg: tuple[int, int, int] = txt_c
        ri_iid: str = node.tv_iids[ri] if ri < len(node.tv_iids) else ""
        is_sel_row: bool = (ri == node.tv_sel_idx) or (
            len(ri_iid) > 0 and ri_iid in node.tv_sel_iids
        )
        if len(rtag) > 0 and rtag in node.tv_tag_fg:
            fg_spec: str = node.tv_tag_fg[rtag]
            if fg_spec.startswith("#") and (len(fg_spec) == 7 or len(fg_spec) == 4):
                rfg = parse_hex_color(fg_spec)
                has_fg = True
        if is_sel_row:
            rbg: tuple[int, int, int] = sel_bg
            rfg = txt_c
        elif len(rtag) > 0 and rtag in node.tv_tag_bg:
            bg_spec: str = node.tv_tag_bg[rtag]
            if bg_spec.startswith("#") and (len(bg_spec) == 7 or len(bg_spec) == 4):
                rbg = parse_hex_color(bg_spec)
            elif (ri % 2) == 1:
                rbg = bg_odd
            else:
                rbg = bg_even
        elif (ri % 2) == 1:
            rbg = bg_odd
        else:
            rbg = bg_even
        if not is_sel_row:
            bg_lum: int = (rbg[0] * 299 + rbg[1] * 587 + rbg[2] * 114) // 1000
            if not has_fg:
                rfg = parse_hex_color("#0F172A" if bg_lum >= 150 else "#F8FAFC")
            else:
                fg_lum: int = (rfg[0] * 299 + rfg[1] * 587 + rfg[2] * 114) // 1000
                lum_diff: int = bg_lum - fg_lum if bg_lum >= fg_lum else fg_lum - bg_lum
                if lum_diff < 55:
                    rfg = parse_hex_color("#0F172A" if bg_lum >= 150 else "#F8FAFC")
        surf.rect_ex(
            node.abs_x + 1, cur_y, node.abs_w - 2, row_h, rbg[0], rbg[1], rbg[2], 255, 0, 0
        )
        if ri < len(node.tv_rows):
            vals: list[str] = node.tv_rows[ri]
            cx_r: int = node.abs_x
            ci_r: int = 0
            while ci_r < ncols and cx_r < node.abs_x + node.abs_w:
                cw_r: int = node.tv_col_ws[ci_r] if ci_r < len(node.tv_col_ws) else 88
                if cw_r < 24:
                    cw_r = 24
                if ci_r == 0:
                    surf.rect_ex(
                        cx_r + 1, cur_y, cw_r - 1, row_h, hdr_bg[0], hdr_bg[1], hdr_bg[2], 255, 0, 0
                    )
                vis_w_r: int = cw_r
                if cx_r + vis_w_r > node.abs_x + node.abs_w:
                    vis_w_r = node.abs_x + node.abs_w - cx_r
                if ci_r < len(vals) and len(vals[ci_r]) > 0 and vis_w_r > 6:
                    surf.set_clip(Rect(cx_r + 2, cur_y + 1, vis_w_r - 4, row_h - 1))
                    row_tc: tuple[int, int, int] = txt_c if ci_r == 0 else rfg
                    cs_s: Surface = f_cell.render(vals[ci_r], row_tc[0], row_tc[1], row_tc[2])
                    tx_c: int = cx_r + ((cw_r - cs_s.width) // 2 if ci_r == 0 else 6)
                    surf.blit(cs_s, tx_c, cur_y + (row_h - cs_s.height) // 2)
                    pg_surf_free(cs_s.handle)
                    surf.set_clip(None)
                cx_r += cw_r
                if cx_r < node.abs_x + node.abs_w:
                    surf.line(
                        cx_r, cur_y, cx_r, cur_y + row_h, grid_c[0], grid_c[1], grid_c[2]
                    )
                ci_r += 1
        else:
            cw0: int = node.tv_col_ws[0] if len(node.tv_col_ws) > 0 else 48
            if cw0 < 24:
                cw0 = 24
            surf.rect_ex(
                node.abs_x + 1, cur_y, cw0 - 1, row_h, hdr_bg[0], hdr_bg[1], hdr_bg[2], 255, 0, 0
            )
            cx_e: int = node.abs_x + cw0
            ci_e: int = 1
            while ci_e < ncols and cx_e < node.abs_x + node.abs_w:
                surf.line(cx_e, cur_y, cx_e, cur_y + row_h, grid_c[0], grid_c[1], grid_c[2])
                cw_e: int = node.tv_col_ws[ci_e] if ci_e < len(node.tv_col_ws) else 88
                if cw_e < 24:
                    cw_e = 24
                cx_e += cw_e
                ci_e += 1
        cur_y += row_h
        if cur_y < max_y:
            surf.line(
                node.abs_x, cur_y, node.abs_x + node.abs_w, cur_y, grid_c[0], grid_c[1], grid_c[2]
            )
        ri += 1
    if max_sc_tv > 0 and vis_h_sc > 20:
        trk_ht: int = vis_h_sc - 6
        th_tv: int = (trk_ht * vis_h_sc) // tot_h_sc
        if th_tv < 22:
            th_tv = 22
        if th_tv > trk_ht:
            th_tv = trk_ht
        ty_tv: int = node.abs_y + hdr_h_sc + 3 + ((trk_ht - th_tv) * node.tv_scroll_y) // max_sc_tv
        surf.rect_ex(
            node.abs_x + node.abs_w - 7, ty_tv, 5, th_tv, 148, 163, 184, 210, 0, 3
        )


def _push_clip(surf: Surface, r: Rect) -> Rect:
    prev: Rect = surf.get_clip()
    x1: int = r.x if r.x > prev.x else prev.x
    y1: int = r.y if r.y > prev.y else prev.y
    rx2: int = r.x + r.w
    px2: int = prev.x + prev.w
    ry2: int = r.y + r.h
    py2: int = prev.y + prev.h
    x2: int = rx2 if rx2 < px2 else px2
    y2: int = ry2 if ry2 < py2 else py2
    nw: int = x2 - x1 if x2 > x1 else 0
    nh: int = y2 - y1 if y2 > y1 else 0
    surf.set_clip(Rect(x1, y1, nw, nh))
    return prev


def _render_node(
    surf: Surface, node: CTkBaseClass, mode: str, cursor_on: bool
) -> None:
    if node.abs_w <= 0 or node.abs_h <= 0:
        return
    bg: tuple[int, int, int] = _resolve_color(node.fg_color, mode)
    if node.widget_kind == "button":
        if node.hovered:
            bg = _resolve_color(node.hover_color, mode)
        if bg[0] >= 0:
            surf.rect_ex(
                node.abs_x,
                node.abs_y,
                node.abs_w,
                node.abs_h,
                bg[0],
                bg[1],
                bg[2],
                255,
                0,
                node.corner_radius,
            )
        tc: tuple[int, int, int] = _resolve_color(node.text_color, mode)
        prev_cb: Rect = _push_clip(surf, Rect(node.abs_x, node.abs_y, node.abs_w, node.abs_h))
        ico_s: Surface | None = _ensure_icon_surf(node)
        has_txt: bool = len(node.text) > 0
        if ico_s is not None:
            if not has_txt:
                ix_b: int = node.abs_x + (node.abs_w - ico_s.width) // 2
                iy_b: int = node.abs_y + (node.abs_h - ico_s.height) // 2
                surf.blit(ico_s, ix_b, iy_b)
                surf.set_clip(prev_cb)
                return
            if node.compound == "top":
                _tw_b, th_b = _measure_text_cached(node, node.text)
                tot_h_b: int = ico_s.height + 2 + th_b
                top_y: int = node.abs_y + (node.abs_h - tot_h_b) // 2
                surf.blit(ico_s, node.abs_x + (node.abs_w - ico_s.width) // 2, top_y)
                _render_multiline_cached(
                    surf,
                    node,
                    node.text,
                    node.abs_x,
                    top_y + ico_s.height + 2,
                    node.abs_w,
                    th_b,
                    tc,
                    "center",
                    "center",
                )
                surf.set_clip(prev_cb)
                return
            tw_l, _th_l = _measure_text_cached(node, node.text)
            tot_w_l: int = ico_s.width + 4 + tw_l
            left_x: int = node.abs_x + (node.abs_w - tot_w_l) // 2
            surf.blit(ico_s, left_x, node.abs_y + (node.abs_h - ico_s.height) // 2)
            _render_multiline_cached(
                surf,
                node,
                node.text,
                left_x + ico_s.width + 4,
                node.abs_y,
                tw_l,
                node.abs_h,
                tc,
                "w",
                "left",
            )
            surf.set_clip(prev_cb)
            return
        _render_multiline_cached(
            surf,
            node,
            node.text,
            node.abs_x,
            node.abs_y,
            node.abs_w,
            node.abs_h,
            tc,
            "center",
            "center",
        )
        surf.set_clip(prev_cb)
        return

    if node.widget_kind == "entry":
        if bg[0] >= 0:
            surf.rect_ex(
                node.abs_x,
                node.abs_y,
                node.abs_w,
                node.abs_h,
                bg[0],
                bg[1],
                bg[2],
                255,
                0,
                node.corner_radius,
            )
        bc: tuple[int, int, int] = (
            parse_hex_color("#3B82F6" if mode == "dark" else "#2563EB")
            if node.focused
            else _resolve_color(node.border_color, mode)
        )
        bw: int = 2 if node.focused else node.border_width
        if bw > 0:
            surf.rect_ex(
                node.abs_x,
                node.abs_y,
                node.abs_w,
                node.abs_h,
                bc[0],
                bc[1],
                bc[2],
                255,
                bw,
                node.corner_radius,
            )
        val_txt: str = _display_text(node)
        if len(node.show_char) > 0 and len(val_txt) > 0 and not node.is_combo:
            val_txt = node.show_char[0] * len(val_txt)
        tc_e: tuple[int, int, int] = _resolve_color(node.text_color, mode)
        f_e: Font = node.font.to_font()
        tx: int = node.abs_x + (6 if node.is_combo else 11)
        pad_right: int = 22 if node.is_combo else 6
        if len(val_txt) > 0 and node.abs_w > pad_right + 8:
            prev_ce: Rect = _push_clip(
                surf,
                Rect(node.abs_x + 2, node.abs_y + 1, node.abs_w - pad_right, node.abs_h - 2),
            )
            if node.sel_all and node.focused:
                ts_sa: Surface = f_e.render(val_txt, 255, 255, 255)
                surf.rect_ex(
                    tx, node.abs_y + 5, ts_sa.width + 2, node.abs_h - 10,
                    59, 130, 246, 180, 0, 2,
                )
                ty_sa: int = node.abs_y + (node.abs_h - ts_sa.height) // 2
                surf.blit(ts_sa, tx, ty_sa)
                pg_surf_free(ts_sa.handle)
                tx += ts_sa.width
            else:
                ts_e: Surface = f_e.render(val_txt, tc_e[0], tc_e[1], tc_e[2])
                ty: int = node.abs_y + (node.abs_h - ts_e.height) // 2
                surf.blit(ts_e, tx, ty)
                pg_surf_free(ts_e.handle)
                tx += ts_e.width
            surf.set_clip(prev_ce)
        elif (
            len(val_txt) == 0
            and len(node.placeholder_text) > 0
            and not node.focused
            and node.abs_w > pad_right + 8
        ):
            pc_e: tuple[int, int, int] = _resolve_color(node.placeholder_text_color, mode)
            prev_cp: Rect = _push_clip(
                surf,
                Rect(node.abs_x + 2, node.abs_y + 1, node.abs_w - pad_right, node.abs_h - 2),
            )
            ts_ph: Surface = f_e.render(node.placeholder_text, pc_e[0], pc_e[1], pc_e[2])
            ty_ph: int = node.abs_y + (node.abs_h - ts_ph.height) // 2
            surf.blit(ts_ph, tx, ty_ph)
            pg_surf_free(ts_ph.handle)
            surf.set_clip(prev_cp)
        if node.is_combo and node.abs_w >= 24:
            cx_arr: int = node.abs_x + node.abs_w - 11
            cy_arr: int = node.abs_y + node.abs_h // 2 - 2
            surf.line(cx_arr - 3, cy_arr, cx_arr, cy_arr + 4, tc_e[0], tc_e[1], tc_e[2])
            surf.line(cx_arr, cy_arr + 4, cx_arr + 3, cy_arr, tc_e[0], tc_e[1], tc_e[2])
        if node.focused and cursor_on and not node.is_combo:
            surf.line(
                tx + 1,
                node.abs_y + 8,
                tx + 1,
                node.abs_y + node.abs_h - 8,
                tc_e[0],
                tc_e[1],
                tc_e[2],
            )
        return

    if node.widget_kind == "segmented":
        if bg[0] >= 0:
            surf.rect_ex(
                node.abs_x,
                node.abs_y,
                node.abs_w,
                node.abs_h,
                bg[0],
                bg[1],
                bg[2],
                255,
                0,
                node.corner_radius,
            )
        n_seg: int = len(node.values)
        if n_seg > 0:
            seg_w: int = (node.abs_w - 4) // n_seg
            tc_s: tuple[int, int, int] = _resolve_color(node.text_color, mode)
            si: int = 0
            while si < n_seg:
                lbl: str = node.values[si]
                sx: int = node.abs_x + 2 + si * seg_w
                sw: int = seg_w if si + 1 < n_seg else (node.abs_x + node.abs_w - 2 - sx)
                is_sel: bool = lbl == node.seg_value
                is_hov: bool = node.hover_seg == si
                if is_sel:
                    sc: tuple[int, int, int] = _resolve_color(
                        node.selected_hover_color if is_hov else node.selected_color, mode
                    )
                else:
                    sc = _resolve_color(
                        node.unselected_hover_color if is_hov else node.unselected_color, mode
                    )
                if sc[0] >= 0:
                    surf.rect_ex(
                        sx, node.abs_y + 2, sw, node.abs_h - 4, sc[0], sc[1], sc[2], 255, 0, 6
                    )
                _render_multiline(
                    surf,
                    lbl,
                    sx,
                    node.abs_y + 2,
                    sw,
                    node.abs_h - 4,
                    node.font,
                    tc_s,
                    "center",
                    "center",
                )
                si += 1
        return

    if node.widget_kind == "label":
        if bg[0] >= 0:
            surf.rect_ex(
                node.abs_x,
                node.abs_y,
                node.abs_w,
                node.abs_h,
                bg[0],
                bg[1],
                bg[2],
                255,
                0,
                node.corner_radius,
            )
        tc_l: tuple[int, int, int] = _resolve_color(node.text_color, mode)
        prev_cl: Rect = _push_clip(surf, Rect(node.abs_x, node.abs_y, node.abs_w, node.abs_h))
        ico_l: Surface | None = _ensure_icon_surf(node)
        disp_l: str = _display_text(node)
        if ico_l is not None:
            ix_l: int = node.abs_x
            if len(disp_l) == 0 and node.anchor == "center" and node.abs_w > ico_l.width:
                ix_l = node.abs_x + (node.abs_w - ico_l.width) // 2
            surf.blit(ico_l, ix_l, node.abs_y + (node.abs_h - ico_l.height) // 2)
            if len(disp_l) > 0:
                _render_multiline_cached(
                    surf,
                    node,
                    disp_l,
                    node.abs_x + ico_l.width + 4,
                    node.abs_y,
                    node.abs_w - ico_l.width - 4,
                    node.abs_h,
                    tc_l,
                    node.anchor,
                    node.justify,
                )
            surf.set_clip(prev_cl)
            return
        _render_multiline_cached(
            surf,
            node,
            disp_l,
            node.abs_x,
            node.abs_y,
            node.abs_w,
            node.abs_h,
            tc_l,
            node.anchor,
            node.justify,
        )
        surf.set_clip(prev_cl)
        return

    if node.widget_kind == "checkbox":
        if node.any_var is not None:
            v_str_cb: str = node.any_var.get_str()
            node.checked = (
                (v_str_cb == node.on_val) or (v_str_cb.lower() == "true") or (v_str_cb == "1")
            )
        bsz: int = 18
        by: int = node.abs_y + (node.abs_h - bsz) // 2
        acc_cb: tuple[int, int, int] = (
            parse_hex_color("#3B82F6" if mode == "dark" else "#2563EB")
            if bg[0] < 0
            else bg
        )
        if node.checked:
            surf.rect_ex(node.abs_x, by, bsz, bsz, acc_cb[0], acc_cb[1], acc_cb[2], 255, 0, 4)
            surf.line(node.abs_x + 4, by + 9, node.abs_x + 8, by + 13, 255, 255, 255)
            surf.line(node.abs_x + 8, by + 13, node.abs_x + 14, by + 5, 255, 255, 255)
        else:
            bc_cb: tuple[int, int, int] = _resolve_color(node.border_color, mode)
            if bc_cb[0] < 0:
                bc_cb = parse_hex_color("#64748B")
            surf.rect_ex(node.abs_x, by, bsz, bsz, bc_cb[0], bc_cb[1], bc_cb[2], 255, 2, 4)
        tc_cb: tuple[int, int, int] = _resolve_color(node.text_color, mode)
        if node.abs_w > 26:
            prev_ccb: Rect = _push_clip(
                surf, Rect(node.abs_x + 24, node.abs_y, node.abs_w - 24, node.abs_h)
            )
            _render_multiline_cached(
                surf, node, node.text, node.abs_x + 26, node.abs_y, node.abs_w - 26, node.abs_h,
                tc_cb, "w", "left",
            )
            surf.set_clip(prev_ccb)
        return

    if node.widget_kind == "radiobutton":
        is_sel_rb: bool = node.checked
        if node.any_var is not None:
            is_sel_rb = node.any_var.get_str() == node.radio_val
            node.checked = is_sel_rb
        acc_rb: tuple[int, int, int] = parse_hex_color("#3B82F6" if mode == "dark" else "#2563EB")
        tc_rb: tuple[int, int, int] = _resolve_color(node.text_color, mode)
        if not node.indicator_on:
            rb_bg: tuple[int, int, int] = acc_rb if is_sel_rb else (
                bg if bg[0] >= 0 else parse_hex_color("#1E293B" if mode == "dark" else "#E2E8F0")
            )
            surf.rect_ex(
                node.abs_x, node.abs_y, node.abs_w, node.abs_h,
                rb_bg[0], rb_bg[1], rb_bg[2], 255, 0, 6,
            )
            _render_multiline_cached(
                surf, node, node.text, node.abs_x + 4, node.abs_y, node.abs_w - 8, node.abs_h,
                (255, 255, 255) if is_sel_rb else tc_rb, "center", "center",
            )
            return
        cy_rb: int = node.abs_y + node.abs_h // 2
        ring_c: tuple[int, int, int] = (
            acc_rb if is_sel_rb else _resolve_color(node.border_color, mode)
        )
        if ring_c[0] < 0:
            ring_c = parse_hex_color("#64748B")
        surf.circle_ex(node.abs_x + 9, cy_rb, 8, ring_c[0], ring_c[1], ring_c[2], 255, 2)
        if is_sel_rb:
            surf.circle_ex(node.abs_x + 9, cy_rb, 4, acc_rb[0], acc_rb[1], acc_rb[2], 255, 0)
        if node.abs_w > 26:
            prev_crb: Rect = _push_clip(
                surf, Rect(node.abs_x + 24, node.abs_y, node.abs_w - 24, node.abs_h)
            )
            _render_multiline_cached(
                surf, node, node.text, node.abs_x + 26, node.abs_y, node.abs_w - 26, node.abs_h,
                tc_rb, "w", "left",
            )
            surf.set_clip(prev_crb)
        return

    if node.widget_kind == "listbox":
        lb_bg: tuple[int, int, int] = (
            bg if bg[0] >= 0 else parse_hex_color("#0F172A" if mode == "dark" else "#FFFFFF")
        )
        lb_bd: tuple[int, int, int] = _resolve_color(node.border_color, mode)
        if lb_bd[0] < 0:
            lb_bd = parse_hex_color("#334155" if mode == "dark" else "#CBD5E1")
        surf.rect_ex(
            node.abs_x, node.abs_y, node.abs_w, node.abs_h,
            lb_bg[0], lb_bg[1], lb_bg[2], 255, 0, 4,
        )
        surf.rect_ex(
            node.abs_x, node.abs_y, node.abs_w, node.abs_h,
            lb_bd[0], lb_bd[1], lb_bd[2], 255, 1, 4,
        )
        rh_lb: int = 24
        tot_lb: int = len(node.list_items) * rh_lb
        node.scroll_max = tot_lb - (node.abs_h - 4) if tot_lb > (node.abs_h - 4) else 0
        if node.list_scroll_y > node.scroll_max:
            node.list_scroll_y = node.scroll_max
        if node.list_scroll_y < 0:
            node.list_scroll_y = 0
        f_lb: Font = node.font.to_font()
        tc_lb: tuple[int, int, int] = _resolve_color(node.text_color, mode)
        sel_lb: tuple[int, int, int] = parse_hex_color("#1E3A5F" if mode == "dark" else "#DBEAFE")
        prev_lb: Rect = _push_clip(
            surf, Rect(node.abs_x + 2, node.abs_y + 2, node.abs_w - 4, node.abs_h - 4)
        )
        li: int = node.list_scroll_y // rh_lb
        while li < len(node.list_items):
            ry_lb: int = node.abs_y + 2 + li * rh_lb - node.list_scroll_y
            if ry_lb >= node.abs_y + node.abs_h - 2:
                break
            if li == node.list_sel_idx:
                surf.rect_ex(
                    node.abs_x + 2, ry_lb, node.abs_w - 4, rh_lb,
                    sel_lb[0], sel_lb[1], sel_lb[2], 255, 0, 2,
                )
            s_lb: Surface = f_lb.render(node.list_items[li], tc_lb[0], tc_lb[1], tc_lb[2])
            surf.blit(s_lb, node.abs_x + 8, ry_lb + (rh_lb - s_lb.height) // 2)
            pg_surf_free(s_lb.handle)
            li += 1
        surf.set_clip(prev_lb)
        return

    if node.widget_kind == "spinbox":
        sb_bg: tuple[int, int, int] = (
            bg if bg[0] >= 0 else parse_hex_color("#111827" if mode == "dark" else "#FFFFFF")
        )
        sb_bd: tuple[int, int, int] = _resolve_color(node.border_color, mode)
        if sb_bd[0] < 0:
            sb_bd = parse_hex_color("#334155" if mode == "dark" else "#CBD5E1")
        surf.rect_ex(
            node.abs_x, node.abs_y, node.abs_w, node.abs_h,
            sb_bg[0], sb_bg[1], sb_bg[2], 255, 0, 4,
        )
        surf.rect_ex(
            node.abs_x, node.abs_y, node.abs_w, node.abs_h,
            sb_bd[0], sb_bd[1], sb_bd[2], 255, 1, 4,
        )
        tc_sp: tuple[int, int, int] = _resolve_color(node.text_color, mode)
        btn_bg_sp: tuple[int, int, int] = parse_hex_color(
            "#1E293B" if mode == "dark" else "#E2E8F0"
        )
        surf.rect_ex(
            node.abs_x + 1, node.abs_y + 1, 24, node.abs_h - 2,
            btn_bg_sp[0], btn_bg_sp[1], btn_bg_sp[2], 255, 0, 3,
        )
        surf.rect_ex(
            node.abs_x + node.abs_w - 25, node.abs_y + 1, 24, node.abs_h - 2,
            btn_bg_sp[0], btn_bg_sp[1], btn_bg_sp[2], 255, 0, 3,
        )
        _render_multiline(
            surf, "-", node.abs_x + 1, node.abs_y, 24, node.abs_h,
            node.font, tc_sp, "center", "center",
        )
        _render_multiline(
            surf, "+", node.abs_x + node.abs_w - 25, node.abs_y, 24, node.abs_h,
            node.font, tc_sp, "center", "center",
        )
        sp_txt: str = node.entry_text if len(node.entry_text) > 0 else str(int(node.num_val))
        _render_multiline(
            surf, sp_txt, node.abs_x + 25, node.abs_y, node.abs_w - 50, node.abs_h,
            node.font, tc_sp, "center", "center",
        )
        return

    if node.widget_kind == "switch":
        sw_w: int = 40
        sw_h: int = 20
        sy: int = node.abs_y + (node.abs_h - sw_h) // 2
        track: tuple[int, int, int] = bg if node.checked else parse_hex_color("#64748B")
        surf.rect_ex(node.abs_x, sy, sw_w, sw_h, track[0], track[1], track[2], 255, 0, 10)
        knob_x: int = node.abs_x + (sw_w - 10) if node.checked else node.abs_x + 10
        surf.circle_ex(knob_x, sy + 10, 7, 255, 255, 255, 255, 0)
        tc_sw: tuple[int, int, int] = _resolve_color(node.text_color, mode)
        _render_multiline_cached(
            surf, node, node.text, node.abs_x + 48, node.abs_y, node.abs_w - 48, node.abs_h,
            tc_sw, "w", "left",
        )
        return

    if node.widget_kind == "slider":
        mid_y: int = node.abs_y + node.abs_h // 2
        trk_c: tuple[int, int, int] = bg if bg[0] >= 0 else parse_hex_color("#334155")
        fill_c: tuple[int, int, int] = _resolve_color(node.selected_color, mode)
        surf.rect_ex(node.abs_x, mid_y - 3, node.abs_w, 6, trk_c[0], trk_c[1], trk_c[2], 255, 0, 3)
        span_v: float = node.num_max - node.num_min
        frac: float = (node.num_val - node.num_min) / span_v if span_v > 0.0 else 0.0
        if frac < 0.0:
            frac = 0.0
        elif frac > 1.0:
            frac = 1.0
        fw: int = int(node.abs_w * frac)
        if fw > 0:
            surf.rect_ex(node.abs_x, mid_y - 3, fw, 6, fill_c[0], fill_c[1], fill_c[2], 255, 0, 3)
        surf.circle_ex(node.abs_x + fw, mid_y, 8, fill_c[0], fill_c[1], fill_c[2], 255, 0)
        return

    if node.widget_kind == "progressbar":
        trk_p: tuple[int, int, int] = bg if bg[0] >= 0 else parse_hex_color("#334155")
        fill_p: tuple[int, int, int] = _resolve_color(node.selected_color, mode)
        if fill_p[0] < 0:
            fill_p = parse_hex_color("#3B82F6" if mode == "dark" else "#2563EB")
        surf.rect_ex(
            node.abs_x, node.abs_y, node.abs_w, node.abs_h,
            trk_p[0], trk_p[1], trk_p[2], 255, 0, node.corner_radius,
        )
        if node.pb_mode == "indeterminate" and node.pb_running and node.abs_w > 40:
            seg_pw: int = node.abs_w // 4
            if seg_pw < 24:
                seg_pw = 24
            travel: int = node.abs_w - seg_pw
            pos_px: int = (get_ticks() // 6) % (travel * 2 if travel > 0 else 1)
            if pos_px > travel:
                pos_px = travel * 2 - pos_px
            surf.rect_ex(
                node.abs_x + pos_px, node.abs_y, seg_pw, node.abs_h,
                fill_p[0], fill_p[1], fill_p[2], 255, 0, node.corner_radius,
            )
        else:
            frac_pb: float = node.num_val
            if node.num_max > 0.0 and frac_pb > 1.0:
                frac_pb = frac_pb / node.num_max
            if frac_pb < 0.0:
                frac_pb = 0.0
            elif frac_pb > 1.0:
                frac_pb = 1.0
            fw_p: int = int(node.abs_w * frac_pb)
            if fw_p > 0:
                surf.rect_ex(
                    node.abs_x, node.abs_y, fw_p, node.abs_h,
                    fill_p[0], fill_p[1], fill_p[2], 255, 0, node.corner_radius,
                )
        return

    if node.widget_kind == "optionmenu":
        surf.rect_ex(
            node.abs_x, node.abs_y, node.abs_w, node.abs_h,
            bg[0], bg[1], bg[2], 255, 0, node.corner_radius,
        )
        tc_o: tuple[int, int, int] = _resolve_color(node.text_color, mode)
        _render_multiline_cached(
            surf, node, node.seg_value + "  v", node.abs_x + 10, node.abs_y,
            node.abs_w - 20, node.abs_h, tc_o, "w", "left",
        )
        return

    if node.widget_kind == "textbox":
        if bg[0] >= 0:
            surf.rect_ex(
                node.abs_x, node.abs_y, node.abs_w, node.abs_h,
                bg[0], bg[1], bg[2], 255, 0, node.corner_radius,
            )
        tb_bw: int = 2 if (node.focused and node.border_width > 0) else node.border_width
        if tb_bw > 0:
            bc_t: tuple[int, int, int] = (
                parse_hex_color("#3B82F6" if mode == "dark" else "#2563EB")
                if node.focused
                else _resolve_color(node.border_color, mode)
            )
            surf.rect_ex(
                node.abs_x, node.abs_y, node.abs_w, node.abs_h,
                bc_t[0], bc_t[1], bc_t[2], 255, tb_bw, node.corner_radius,
            )
        tc_t: tuple[int, int, int] = _resolve_color(node.text_color, mode)
        tpx: int = node.txt_pad_x if node.txt_pad_x > 0 else 10
        tpy: int = node.txt_pad_y if node.txt_pad_y > 0 else 8
        if tpx * 2 >= node.abs_w - 20:
            tpx = 10
        if tpy * 2 >= node.abs_h - 20:
            tpy = 8
        if node.abs_w > 20 and node.abs_h > 16 and len(node.entry_text) > 0:
            prev_ct: Rect = _push_clip(
                surf, Rect(node.abs_x + 4, node.abs_y + 4, node.abs_w - 8, node.abs_h - 8)
            )
            inner_th: int = node.abs_h - tpy * 2
            max_sc_tb: int = (
                node.txt_cache_tot_h - inner_th if node.txt_cache_tot_h > inner_th else 0
            )
            node.scroll_max = max_sc_tb
            if node.scroll_y > max_sc_tb:
                node.scroll_y = max_sc_tb
            if node.scroll_y < 0:
                node.scroll_y = 0
            _render_multiline_cached(
                surf, node, node.entry_text, node.abs_x + tpx, node.abs_y + tpy - node.scroll_y,
                node.abs_w - tpx * 2, inner_th, tc_t, "nw", "left",
            )
            surf.set_clip(prev_ct)
        if node.children:
            prev_ct2: Rect = _push_clip(
                surf, Rect(node.abs_x + 2, node.abs_y + 2, node.abs_w - 4, node.abs_h - 4)
            )
            for ch_tb in node.children:
                if ch_tb.widget_kind != "toplevel" and len(ch_tb.layout_kind) > 0:
                    _render_node(surf, ch_tb, mode, cursor_on)
            surf.set_clip(prev_ct2)
        return

    if node.widget_kind == "scrollbar":
        trk_s: tuple[int, int, int] = bg if bg[0] >= 0 else parse_hex_color("#1E293B")
        btn_s: tuple[int, int, int] = _resolve_color(node.selected_color, mode)
        surf.rect_ex(
            node.abs_x, node.abs_y, node.abs_w, node.abs_h,
            trk_s[0], trk_s[1], trk_s[2], 255, 0, node.corner_radius,
        )
        span_frac: float = node.num_max - node.num_min
        if span_frac < 0.08:
            span_frac = 0.08
        if node.abs_h >= node.abs_w:
            th_s: int = int(node.abs_h * span_frac)
            ty_s: int = node.abs_y + int(node.abs_h * node.num_min)
            surf.rect_ex(
                node.abs_x + 1, ty_s, node.abs_w - 2, th_s,
                btn_s[0], btn_s[1], btn_s[2], 255, 0, 5,
            )
        else:
            tw_s: int = int(node.abs_w * span_frac)
            tx_s: int = node.abs_x + int(node.abs_w * node.num_min)
            surf.rect_ex(
                tx_s, node.abs_y + 1, tw_s, node.abs_h - 2,
                btn_s[0], btn_s[1], btn_s[2], 255, 0, 5,
            )
        return

    if node.widget_kind == "tabview":
        if bg[0] >= 0:
            surf.rect_ex(
                node.abs_x, node.abs_y, node.abs_w, node.abs_h,
                bg[0], bg[1], bg[2], 255, 0, node.corner_radius,
            )
        nt: int = len(node.values)
        if nt > 0:
            tab_w: int = _tabview_tab_width(node)
            f_tv: Font = node.font.to_font()
            sel_c: tuple[int, int, int] = _resolve_color(node.selected_color, mode)
            unsel_c: tuple[int, int, int] = parse_hex_color(
                "#1E293B" if mode == "dark" else "#CBD5E1"
            )
            tc_tv: tuple[int, int, int] = _resolve_color(node.text_color, mode)
            ti_r: int = 0
            while ti_r < nt:
                tx_r: int = node.abs_x + ti_r * tab_w
                is_act: bool = node.values[ti_r] == node.seg_value
                tcol: tuple[int, int, int] = sel_c if is_act else unsel_c
                surf.rect_ex(
                    tx_r + 2, node.abs_y + 2, tab_w - 4, 28,
                    tcol[0], tcol[1], tcol[2], 255, 0, 6,
                )
                prev_tv: Rect = _push_clip(
                    surf, Rect(tx_r + 4, node.abs_y + 2, tab_w - 8, 28)
                )
                lbl_s: Surface = f_tv.render(
                    node.values[ti_r],
                    255 if is_act else tc_tv[0],
                    255 if is_act else tc_tv[1],
                    255 if is_act else tc_tv[2],
                )
                surf.blit(
                    lbl_s,
                    tx_r + (tab_w - lbl_s.width) // 2,
                    node.abs_y + 2 + (28 - lbl_s.height) // 2,
                )
                pg_surf_free(lbl_s.handle)
                surf.set_clip(prev_tv)
                if is_act and ti_r < len(node.children):
                    _render_node(surf, node.children[ti_r], mode, cursor_on)
                ti_r += 1
        return

    if node.widget_kind == "treeview":
        _render_treeview(surf, node, mode)
        for ch_tv in node.children:
            _render_node(surf, ch_tv, mode, cursor_on)
        return

    if node.widget_kind == "canvas":
        if node.fig is not None:
            if (
                node.canvas_dirty
                or node.canvas_surf is None
                or node.canvas_w != node.abs_w
                or node.canvas_h != node.abs_h
            ):
                if node.canvas_surf is not None:
                    pg_surf_free(node.canvas_surf.handle)
                node.canvas_surf = node.fig.render_to_surface(node.abs_w, node.abs_h)
                node.canvas_w = node.abs_w
                node.canvas_h = node.abs_h
                node.canvas_dirty = False
            if node.canvas_surf is not None:
                surf.blit(node.canvas_surf, node.abs_x, node.abs_y)
        if node.children:
            prev_cvc: Rect = _push_clip(surf, Rect(node.abs_x, node.abs_y, node.abs_w, node.abs_h))
            for ch_cv in node.children:
                if ch_cv.widget_kind != "toplevel":
                    _render_node(surf, ch_cv, mode, cursor_on)
            surf.set_clip(prev_cvc)
        return

    # Container ("root" or "frame")
    if bg[0] >= 0:
        surf.rect_ex(
            node.abs_x,
            node.abs_y,
            node.abs_w,
            node.abs_h,
            bg[0],
            bg[1],
            bg[2],
            255,
            0,
            node.corner_radius,
        )
    if node.border_width > 0:
        bc_f: tuple[int, int, int] = _resolve_color(node.border_color, mode)
        if bc_f[0] >= 0:
            surf.rect_ex(
                node.abs_x,
                node.abs_y,
                node.abs_w,
                node.abs_h,
                bc_f[0],
                bc_f[1],
                bc_f[2],
                255,
                node.border_width,
                node.corner_radius,
            )
    if node.widget_kind == "frame" and len(node.text) > 0:
        f_lf: Font = CTkFont(11, "bold").to_font()
        tc_lf: tuple[int, int, int] = parse_hex_color(
            "#38BDF8" if mode == "dark" else "#0369A1"
        )
        prev_lf: Rect = _push_clip(
            surf, Rect(node.abs_x + 4, node.abs_y, node.abs_w - 8, 18)
        )
        ts_lf: Surface = f_lf.render(node.text, tc_lf[0], tc_lf[1], tc_lf[2])
        surf.blit(ts_lf, node.abs_x + 8, node.abs_y + 2)
        pg_surf_free(ts_lf.handle)
        surf.set_clip(prev_lf)
    if len(node.cv_kinds) > 0:
        _render_tk_canvas_items(surf, node)
    if node.widget_kind == "scrollable_frame":
        sf_cw: int = node.abs_w - 10 if node.abs_w > 10 else node.abs_w
        prev_sf: Rect = _push_clip(
            surf, Rect(node.abs_x, node.abs_y, sf_cw, node.abs_h)
        )
        for ch_sf in node.children:
            if ch_sf.widget_kind == "toplevel":
                continue
            if ch_sf.abs_y + ch_sf.abs_h < node.abs_y:
                continue
            if ch_sf.abs_y > node.abs_y + node.abs_h:
                continue
            _render_node(surf, ch_sf, mode, cursor_on)
        surf.set_clip(prev_sf)
        trk_h: int = node.abs_h - 8 if node.abs_h > 8 else 0
        surf.rect_ex(
            node.abs_x + node.abs_w - 8, node.abs_y + 4, 5, trk_h,
            71, 85, 105, 120, 0, 3,
        )
        if node.scroll_max > 0 and trk_h > 12:
            tot_sf: int = node.abs_h + node.scroll_max
            th_sf: int = (trk_h * node.abs_h) // tot_sf
            if th_sf < 24:
                th_sf = 24
            if th_sf > trk_h:
                th_sf = trk_h
            ty_sf: int = node.abs_y + 4 + ((trk_h - th_sf) * node.scroll_y) // node.scroll_max
            surf.rect_ex(
                node.abs_x + node.abs_w - 8, ty_sf, 5, th_sf,
                148, 163, 184, 220, 0, 3,
            )
        return
    for ch in node.children:
        if ch.widget_kind != "toplevel":
            _render_node(surf, ch, mode, cursor_on)


def _point_in(node: CTkBaseClass, px: int, py: int) -> bool:
    return (
        node.abs_x <= px < node.abs_x + node.abs_w
        and node.abs_y <= py < node.abs_y + node.abs_h
    )


def _update_hover(node: CTkBaseClass, mx: int, my: int) -> None:
    inside: bool = _point_in(node, mx, my)
    node.hovered = inside and node.widget_kind == "button"
    if inside and node.widget_kind == "segmented" and len(node.values) > 0:
        rel_x: int = mx - node.abs_x - 2
        seg_w: int = (node.abs_w - 4) // len(node.values)
        idx: int = rel_x // seg_w if seg_w > 0 else -1
        if idx < 0:
            idx = 0
        if idx >= len(node.values):
            idx = len(node.values) - 1
        node.hover_seg = idx
    else:
        node.hover_seg = -1
    for ch in node.children:
        _update_hover(ch, mx, my)


def _clear_focus(node: CTkBaseClass) -> None:
    node.focused = False
    for ch in node.children:
        _clear_focus(ch)


def _find_focused_entry(node: CTkBaseClass) -> CTkBaseClass | None:
    if (node.widget_kind == "entry" or node.widget_kind == "textbox") and node.focused:
        return node
    for ch in node.children:
        got: CTkBaseClass | None = _find_focused_entry(ch)
        if got is not None:
            return got
    return None


def _clear_dragging(node: CTkBaseClass) -> None:
    node.dragging = False
    for ch in node.children:
        _clear_dragging(ch)


def _find_dragging_slider(node: CTkBaseClass) -> CTkBaseClass | None:
    if node.widget_kind == "slider" and node.dragging:
        return node
    for ch in node.children:
        got: CTkBaseClass | None = _find_dragging_slider(ch)
        if got is not None:
            return got
    return None


_ACTIVE_CTK_ROOTS: list[CTk] = []


def _norm_bind_seq(seq: str) -> str:
    if seq == "<ButtonPress-1>" or seq == "<1>":
        return "<Button-1>"
    if seq == "<ButtonPress-3>" or seq == "<3>":
        return "<Button-3>"
    if seq == "<Double-Button-1>":
        return "<Double-1>"
    if seq == "<KP_Enter>" or seq == "<KeyPress-Return>":
        return "<Return>"
    if seq == "<KeyPress-Escape>":
        return "<Escape>"
    if seq == "<KeyPress-Delete>":
        return "<Delete>"
    if seq == "<KeyPress-BackSpace>":
        return "<BackSpace>"
    if seq == "<KeyPress>":
        return "<Key>"
    return seq


def _make_ev_arg(
    x: int, y: int, w: int, h: int, delta: int = 0, num: int = 0, keysym: str = "", char: str = ""
) -> str:
    return (
        str(x)
        + ","
        + str(y)
        + ","
        + str(w)
        + ","
        + str(h)
        + ","
        + str(delta)
        + ","
        + str(num)
        + ","
        + keysym
        + ","
        + char
    )


def _fire_seq_on(
    root: CTkBaseClass, node: CTkBaseClass, seq: str, ev_arg: str
) -> bool:
    norm: str = _norm_bind_seq(seq)
    fired: bool = False
    i: int = 0
    while i < len(node.bind_seqs):
        if node.bind_seqs[i] == norm and node.bind_cbs[i] != 0:
            own: CTkCallbackOwner = root
            bo: CTkCallbackOwner | None = node.bind_owners[i]
            if bo is not None:
                own = bo
            elif node.bind_owner is not None:
                own = node.bind_owner
            elif node.cb_owner is not None:
                own = node.cb_owner
            arg_out: str = node.bind_args[i] if len(node.bind_args[i]) > 0 else ev_arg
            own._dispatch_cb(node.bind_cbs[i], arg_out)
            fired = True
        i += 1
    if not fired and norm == "<Button-1>" and node.bind_button1_cb != 0:
        _dispatch_bind_b1(root, node, node.abs_x, node.abs_y)
        fired = True
    elif not fired and norm == "<Return>" and node.bind_return_cb != 0:
        own_r: CTkCallbackOwner = root
        if node.bind_owner is not None:
            own_r = node.bind_owner
        own_r._dispatch_cb(node.bind_return_cb, ev_arg)
        fired = True
    elif not fired and norm == "<Escape>" and node.bind_escape_cb != 0:
        own_e: CTkCallbackOwner = root
        if node.bind_owner is not None:
            own_e = node.bind_owner
        own_e._dispatch_cb(node.bind_escape_cb, ev_arg)
        fired = True
    elif not fired and norm == "<<TreeviewSelect>>" and node.bind_tv_select_cb != 0:
        own_t: CTkCallbackOwner = root
        if node.bind_owner is not None:
            own_t = node.bind_owner
        elif node.cb_owner is not None:
            own_t = node.cb_owner
        own_t._dispatch_cb(node.bind_tv_select_cb, ev_arg)
        fired = True
    return fired


def _fire_seq_bubble(
    root: CTkBaseClass,
    leaf: CTkBaseClass | None,
    seq: str,
    px: int,
    py: int,
    delta: int = 0,
    num: int = 0,
    keysym: str = "",
    char: str = "",
) -> bool:
    cur: CTkBaseClass | None = leaf
    while cur is not None:
        ev_a: str = _make_ev_arg(
            px - cur.abs_x, py - cur.abs_y, cur.abs_w, cur.abs_h, delta, num, keysym, char
        )
        if _fire_seq_on(root, cur, seq, ev_a):
            return True
        cur = cur.parent
    return False


def _collect_hit_chain(node: CTkBaseClass, px: int, py: int, out: list[CTkBaseClass]) -> None:
    if node.destroyed or not node.visible or not _point_in(node, px, py):
        return
    out.append(node)
    if node.widget_kind == "tabview":
        if py >= node.abs_y + 32:
            ti_c: int = 0
            while ti_c < len(node.children) and ti_c < len(node.values):
                if node.values[ti_c] == node.seg_value:
                    _collect_hit_chain(node.children[ti_c], px, py, out)
                    return
                ti_c += 1
        return
    i: int = len(node.children) - 1
    while i >= 0:
        ch_hc: CTkBaseClass = node.children[i]
        if ch_hc.widget_kind != "toplevel":
            prev_len: int = len(out)
            _collect_hit_chain(ch_hc, px, py, out)
            if len(out) > prev_len:
                return
        i -= 1


def _vk_to_keysym(vk: int) -> str:
    if vk == K_RETURN:
        return "Return"
    if vk == K_ESCAPE:
        return "Escape"
    if vk == K_BACKSPACE:
        return "BackSpace"
    if vk == K_DELETE:
        return "Delete"
    if vk == K_TAB:
        return "Tab"
    if vk == K_SPACE:
        return "space"
    if vk == K_LEFT:
        return "Left"
    if vk == K_RIGHT:
        return "Right"
    if vk == K_UP:
        return "Up"
    if vk == K_DOWN:
        return "Down"
    if vk == K_HOME:
        return "Home"
    if vk == K_END:
        return "End"
    if vk == K_PAGEUP:
        return "Prior"
    if vk == K_PAGEDOWN:
        return "Next"
    if K_F1 <= vk <= K_F12:
        return "F" + str(vk - K_F1 + 1)
    if K_a <= vk <= K_z:
        letters: str = "abcdefghijklmnopqrstuvwxyz"
        return letters[vk - K_a]
    return ""


def _sync_entry_text(node: CTkBaseClass, new_txt: str) -> None:
    if node.widget_kind == "entry" and node.textvariable is not None:
        node.textvariable.set(new_txt)
    elif node.widget_kind == "entry" and node.any_var is not None:
        node.any_var.set_from_str(new_txt)
    else:
        node.entry_text = new_txt


def _get_entry_text(node: CTkBaseClass) -> str:
    if node.widget_kind == "entry" and node.textvariable is not None:
        return node.textvariable.get()
    if node.widget_kind == "entry" and node.any_var is not None:
        return node.any_var.get_str()
    return node.entry_text


def _dispatch_bind_b1(root: CTkBaseClass, hit: CTkBaseClass, px: int, py: int) -> None:
    own_b1: CTkCallbackOwner = root
    if hit.bind_owner is not None:
        own_b1 = hit.bind_owner
    elif hit.cb_owner is not None:
        own_b1 = hit.cb_owner
    ev_xy: str = _make_ev_arg(px - hit.abs_x, py - hit.abs_y, hit.abs_w, hit.abs_h, 0, 1, "", "")
    own_b1._dispatch_cb(hit.bind_button1_cb, ev_xy)


def _hit_interactive(node: CTkBaseClass, px: int, py: int) -> CTkBaseClass | None:
    if node.destroyed or not node.visible or not _point_in(node, px, py):
        return None
    if node.widget_kind == "tabview":
        if py < node.abs_y + 32:
            return node
        ti_h: int = 0
        while ti_h < len(node.children) and ti_h < len(node.values):
            if node.values[ti_h] == node.seg_value:
                return _hit_interactive(node.children[ti_h], px, py)
            ti_h += 1
        return None
    i: int = len(node.children) - 1
    while i >= 0:
        ch_hi: CTkBaseClass = node.children[i]
        if ch_hi.widget_kind != "toplevel":
            got: CTkBaseClass | None = _hit_interactive(ch_hi, px, py)
            if got is not None:
                return got
        i -= 1
    if (
        node.widget_kind
        in (
            "button",
            "entry",
            "textbox",
            "segmented",
            "checkbox",
            "radiobutton",
            "switch",
            "slider",
            "spinbox",
            "optionmenu",
            "treeview",
            "listbox",
        )
        or node.bind_button1_cb != 0
    ):
        return node
    return None


def _parse_cv_color(spec: str) -> tuple[int, int, int]:
    if len(spec) == 0 or spec == "transparent":
        return _TRANSPARENT_RGB
    rgb: tuple[int, int, int] = parse_hex_color(spec)
    return rgb


def _draw_thick_line(
    surf: Surface,
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    r: int,
    g: int,
    b: int,
    w: int,
) -> None:
    surf.line(x0, y0, x1, y1, r, g, b)
    if w < 2:
        return
    dx: int = x1 - x0
    dy: int = y1 - y0
    adx: int = -dx if dx < 0 else dx
    ady: int = -dy if dy < 0 else dy
    half: int = w // 2
    off: int = -half
    while off <= half:
        if off != 0:
            if adx >= ady:
                surf.line(x0, y0 + off, x1, y1 + off, r, g, b)
            else:
                surf.line(x0 + off, y0, x1 + off, y1, r, g, b)
        off += 1


def _draw_cv_oval(
    surf: Surface,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    fill_rgb: tuple[int, int, int],
    out_rgb: tuple[int, int, int],
    w: int,
) -> None:
    lx: float = x1 if x1 <= x2 else x2
    rx_f: float = x2 if x1 <= x2 else x1
    ty: float = y1 if y1 <= y2 else y2
    by_f: float = y2 if y1 <= y2 else y1
    cx: float = (lx + rx_f) * 0.5
    cy: float = (ty + by_f) * 0.5
    rad_x: float = (rx_f - lx) * 0.5
    rad_y: float = (by_f - ty) * 0.5
    if rad_x <= 0.0 or rad_y <= 0.0:
        return
    if fill_rgb[0] >= 0:
        yi: int = int(ty)
        y_end: int = int(by_f)
        while yi <= y_end:
            dy_n: float = (float(yi) + 0.5 - cy) / rad_y
            inside: float = 1.0 - dy_n * dy_n
            if inside >= 0.0:
                span_x: float = rad_x * math.sqrt(inside)
                xs: int = int(cx - span_x)
                xe: int = int(cx + span_x)
                if xe >= xs:
                    surf.line(xs, yi, xe, yi, fill_rgb[0], fill_rgb[1], fill_rgb[2])
            yi += 1
    if out_rgb[0] >= 0:
        segs: int = 36
        pi: int = 0
        px0: int = int(cx + rad_x)
        py0: int = int(cy)
        while pi < segs:
            pi += 1
            ang: float = (2.0 * 3.141592653589793 * float(pi)) / float(segs)
            px1: int = int(cx + rad_x * math.cos(ang))
            py1: int = int(cy + rad_y * math.sin(ang))
            _draw_thick_line(surf, px0, py0, px1, py1, out_rgb[0], out_rgb[1], out_rgb[2], w)
            px0 = px1
            py0 = py1


def _draw_cv_polygon(
    surf: Surface,
    pts: list[float],
    ox: float,
    oy: float,
    fill_rgb: tuple[int, int, int],
    out_rgb: tuple[int, int, int],
    w: int,
) -> None:
    nv: int = len(pts) // 2
    if nv < 2:
        return
    xs: list[float] = []
    ys: list[float] = []
    min_y: float = pts[1] + oy
    max_y: float = min_y
    vi: int = 0
    while vi < nv:
        vx: float = pts[vi * 2] + ox
        vy: float = pts[vi * 2 + 1] + oy
        xs.append(vx)
        ys.append(vy)
        if vy < min_y:
            min_y = vy
        if vy > max_y:
            max_y = vy
        vi += 1
    if fill_rgb[0] >= 0 and nv >= 3:
        yi: int = int(min_y)
        y_end: int = int(max_y)
        while yi <= y_end:
            sy: float = float(yi) + 0.5
            inters: list[float] = []
            ei: int = 0
            while ei < nv:
                ej: int = (ei + 1) % nv
                y0_e: float = ys[ei]
                y1_e: float = ys[ej]
                if (y0_e <= sy < y1_e) or (y1_e <= sy < y0_e):
                    t_e: float = (sy - y0_e) / (y1_e - y0_e)
                    inters.append(xs[ei] + t_e * (xs[ej] - xs[ei]))
                ei += 1
            inters.sort()
            ki: int = 0
            while ki + 1 < len(inters):
                xa: int = int(inters[ki])
                xb: int = int(inters[ki + 1])
                if xb >= xa:
                    surf.line(xa, yi, xb, yi, fill_rgb[0], fill_rgb[1], fill_rgb[2])
                ki += 2
            yi += 1
    if out_rgb[0] >= 0:
        ei2: int = 0
        while ei2 < nv:
            ej2: int = (ei2 + 1) % nv
            _draw_thick_line(
                surf,
                int(xs[ei2]),
                int(ys[ei2]),
                int(xs[ej2]),
                int(ys[ej2]),
                out_rgb[0],
                out_rgb[1],
                out_rgb[2],
                w,
            )
            ei2 += 1


def _draw_cv_arc(
    surf: Surface,
    coords: list[float],
    ox: float,
    oy: float,
    fill_rgb: tuple[int, int, int],
    out_rgb: tuple[int, int, int],
    w: int,
    style: str,
) -> None:
    if len(coords) < 6:
        return
    cx: float = (coords[0] + coords[2]) * 0.5 + ox
    cy: float = (coords[1] + coords[3]) * 0.5 + oy
    rx: float = (coords[2] - coords[0]) * 0.5
    ry: float = (coords[3] - coords[1]) * 0.5
    if rx < 0.0:
        rx = -rx
    if ry < 0.0:
        ry = -ry
    if rx <= 0.0 or ry <= 0.0:
        return
    start_deg: float = coords[4]
    extent_deg: float = coords[5]
    abs_ext: float = -extent_deg if extent_deg < 0.0 else extent_deg
    steps: int = int(abs_ext / 6.0)
    if steps < 8:
        steps = 8
    poly_pts: list[float] = []
    if style == "pieslice" or len(style) == 0:
        poly_pts.append(cx - ox)
        poly_pts.append(cy - oy)
    si: int = 0
    while si <= steps:
        ang_deg: float = start_deg + extent_deg * (float(si) / float(steps))
        rad: float = ang_deg * (3.141592653589793 / 180.0)
        px_l: float = cx - ox + rx * math.cos(rad)
        py_l: float = cy - oy - ry * math.sin(rad)
        poly_pts.append(px_l)
        poly_pts.append(py_l)
        si += 1
    if fill_rgb[0] >= 0 and style != "arc":
        _draw_cv_polygon(surf, poly_pts, ox, oy, fill_rgb, _TRANSPARENT_RGB, 1)
    if out_rgb[0] >= 0:
        if style == "arc":
            ai: int = 0
            while ai + 3 < len(poly_pts):
                _draw_thick_line(
                    surf,
                    int(poly_pts[ai] + ox),
                    int(poly_pts[ai + 1] + oy),
                    int(poly_pts[ai + 2] + ox),
                    int(poly_pts[ai + 3] + oy),
                    out_rgb[0],
                    out_rgb[1],
                    out_rgb[2],
                    w,
                )
                ai += 2
        else:
            _draw_cv_polygon(surf, poly_pts, ox, oy, _TRANSPARENT_RGB, out_rgb, w)


def _render_tk_canvas_items(surf: Surface, node: CTkBaseClass) -> None:
    prev_cv: Rect = _push_clip(surf, Rect(node.abs_x, node.abs_y, node.abs_w, node.abs_h))
    ox: float = float(node.abs_x)
    oy: float = float(node.abs_y)
    n_items: int = len(node.cv_kinds)
    i: int = 0
    while i < n_items:
        kind: str = node.cv_kinds[i]
        coords: list[float] = node.cv_coords[i]
        fill_rgb: tuple[int, int, int] = _parse_cv_color(node.cv_fills[i])
        out_rgb: tuple[int, int, int] = _parse_cv_color(node.cv_outlines[i])
        wf: float = node.cv_widths[i]
        wi: int = int(wf)
        if wi < 1:
            wi = 1
        if kind == "line":
            if fill_rgb[0] >= 0:
                li: int = 0
                while li + 3 < len(coords):
                    _draw_thick_line(
                        surf,
                        int(coords[li] + ox),
                        int(coords[li + 1] + oy),
                        int(coords[li + 2] + ox),
                        int(coords[li + 3] + oy),
                        fill_rgb[0],
                        fill_rgb[1],
                        fill_rgb[2],
                        wi,
                    )
                    li += 2
        elif kind == "rect":
            if len(coords) >= 4:
                rx1: float = coords[0] if coords[0] <= coords[2] else coords[2]
                rx2: float = coords[2] if coords[0] <= coords[2] else coords[0]
                ry1: float = coords[1] if coords[1] <= coords[3] else coords[3]
                ry2: float = coords[3] if coords[1] <= coords[3] else coords[1]
                ix: int = int(rx1 + ox)
                iy: int = int(ry1 + oy)
                iw: int = int(rx2 - rx1)
                ih: int = int(ry2 - ry1)
                if fill_rgb[0] >= 0 and iw > 0 and ih > 0:
                    surf.rect(ix, iy, iw, ih, fill_rgb[0], fill_rgb[1], fill_rgb[2])
                if out_rgb[0] >= 0:
                    surf.rect_ex(
                        ix, iy, iw, ih, out_rgb[0], out_rgb[1], out_rgb[2], 255, wi, 0
                    )
        elif kind == "oval":
            if len(coords) >= 4:
                _draw_cv_oval(
                    surf,
                    coords[0] + ox,
                    coords[1] + oy,
                    coords[2] + ox,
                    coords[3] + oy,
                    fill_rgb,
                    out_rgb,
                    wi,
                )
        elif kind == "arc":
            _draw_cv_arc(surf, coords, ox, oy, fill_rgb, out_rgb, wi, node.cv_anchors[i])
        elif kind == "poly":
            _draw_cv_polygon(surf, coords, ox, oy, fill_rgb, out_rgb, wi)
        elif (
            kind == "text"
            and len(coords) >= 2
            and len(node.cv_texts[i]) > 0
            and fill_rgb[0] >= 0
        ):
            cf_t: CTkFont | None = node.cv_fonts[i]
            ft: Font = cf_t.to_font() if cf_t is not None else CTkFont(12, "normal").to_font()
            ts_cv: Surface = ft.render(
                node.cv_texts[i], fill_rgb[0], fill_rgb[1], fill_rgb[2]
            )
            tx: int = int(coords[0] + ox)
            ty: int = int(coords[1] + oy)
            anc: str = node.cv_anchors[i]
            if anc == "center":
                tx -= ts_cv.width // 2
                ty -= ts_cv.height // 2
            elif anc == "n":
                tx -= ts_cv.width // 2
            elif anc == "ne":
                tx -= ts_cv.width
            elif anc == "w":
                ty -= ts_cv.height // 2
            elif anc == "e":
                tx -= ts_cv.width
                ty -= ts_cv.height // 2
            elif anc == "sw":
                ty -= ts_cv.height
            elif anc == "s":
                tx -= ts_cv.width // 2
                ty -= ts_cv.height
            elif anc == "se":
                tx -= ts_cv.width
                ty -= ts_cv.height
            surf.blit(ts_cv, tx, ty)
            pg_surf_free(ts_cv.handle)
        i += 1
    surf.set_clip(prev_cv)


def _fire_configure_cbs(root: CTkBaseClass, node: CTkBaseClass) -> None:
    if (
        node.bind_configure_cb != 0
        and node.abs_w > 0
        and node.abs_h > 0
        and (node.abs_w != node.last_cfg_w or node.abs_h != node.last_cfg_h)
        and not node._in_cfg
    ):
        node.last_cfg_w = node.abs_w
        node.last_cfg_h = node.abs_h
        node._in_cfg = True
        cfg_arg: str = _make_ev_arg(0, 0, node.abs_w, node.abs_h, 0, 0, "", "")
        _fire_seq_on(root, node, "<Configure>", cfg_arg)
        node._in_cfg = False
    for ch_cfg in node.children:
        _fire_configure_cbs(root, ch_cfg)


def _widget_in_chain(target: CTkBaseClass, chain: list[CTkBaseClass]) -> bool:
    i: int = 0
    tid: int = id(target)
    while i < len(chain):
        if id(chain[i]) == tid:
            return True
        i += 1
    return False


def _collect_toplevels(node: CTkBaseClass, out: list[CTkBaseClass]) -> None:
    for ch in node.children:
        if ch.destroyed:
            continue
        if ch.widget_kind == "toplevel" and ch.visible and not ch.overrideredirect:
            out.append(ch)
        _collect_toplevels(ch, out)


def _hit_scrollable(node: CTkBaseClass, px: int, py: int) -> CTkBaseClass | None:
    if not _point_in(node, px, py):
        return None
    if node.widget_kind == "tabview":
        ti_s: int = 0
        while ti_s < len(node.children) and ti_s < len(node.values):
            if node.values[ti_s] == node.seg_value:
                return _hit_scrollable(node.children[ti_s], px, py)
            ti_s += 1
        return None
    i_s: int = len(node.children) - 1
    while i_s >= 0:
        ch_s: CTkBaseClass = node.children[i_s]
        if ch_s.widget_kind != "toplevel":
            got_s: CTkBaseClass | None = _hit_scrollable(ch_s, px, py)
            if got_s is not None:
                return got_s
        i_s -= 1
    if (
        node.widget_kind in ("scrollable_frame", "treeview", "listbox", "textbox")
        or (node.widget_kind == "canvas" and node.scroll_max > 0)
    ):
        return node
    return None


class CTk(CTkBaseClass):
    win_title: str
    win_w: int
    win_h: int
    min_w: int
    min_h: int
    _has_minsize: bool
    next_job_id: int
    timers: list[tuple[int, int, int, str, CTkCallbackOwner | None]]
    loop_win: Window | None
    _hover_chain: list[CTkBaseClass]
    _last_click_ms: int
    _last_click_x: int
    _last_click_y: int
    _ctrl_down: bool
    _popup_target: CTkBaseClass | None
    _popup_items: list[str]
    _popup_cbs: list[int]
    _popup_args: list[str]
    _popup_owners: list[CTkCallbackOwner | None]
    _popup_x: int
    _popup_y: int
    _popup_w: int
    _popup_row_h: int
    _popup_hover: int

    def __init__(self) -> None:
        super().__init__(None, "root")
        self.loop_win = None
        self.win_title = "CustomTkinter"
        self.win_w = 800
        self.win_h = 600
        self.req_w = 800
        self.req_h = 600
        self.min_w = 320
        self.min_h = 240
        self._has_minsize = False
        self.next_job_id = 1
        self.timers = []
        self._hover_chain = []
        self._last_click_ms = 0
        self._last_click_x = -999
        self._last_click_y = -999
        self._ctrl_down = False
        self._popup_target = None
        self._popup_items = []
        self._popup_cbs = []
        self._popup_args = []
        self._popup_owners = []
        self._popup_x = 0
        self._popup_y = 0
        self._popup_w = 140
        self._popup_row_h = 28
        self._popup_hover = -1
        self.fg_color = ("#F1F5F9", "#0B1120")
        _ACTIVE_CTK_ROOTS.append(self)

    def _open_popup(
        self,
        target: CTkBaseClass | None,
        items: list[str],
        x: int,
        y: int,
        w: int,
        cbs: list[int],
        args: list[str],
        owners: list[CTkCallbackOwner | None],
    ) -> None:
        if len(items) == 0:
            self._close_popup()
            return
        self._popup_target = target
        self._popup_items = list(items)
        self._popup_cbs = list(cbs)
        self._popup_args = list(args)
        self._popup_owners = list(owners)
        pw: int = w if w > 110 else 140
        ph: int = len(items) * 28 + 6
        px: int = x
        py: int = y
        if px + pw > self.win_w - 4:
            px = self.win_w - pw - 4
        if px < 4:
            px = 4
        if py + ph > self.win_h - 4:
            py = y - ph - 30 if y - ph - 30 >= 4 else self.win_h - ph - 4
        self._popup_x = px
        self._popup_y = py
        self._popup_w = pw
        self._popup_row_h = 28
        self._popup_hover = -1

    def _close_popup(self) -> None:
        self._popup_target = None
        self._popup_items = []
        self._popup_cbs = []
        self._popup_args = []
        self._popup_owners = []
        self._popup_hover = -1

    def title(self, text: str) -> None:
        self.win_title = text
        if self.win_hwnd != 0:
            pg_set_caption(self.win_hwnd, text)

    def geometry(self, spec: str) -> None:
        w, h = _parse_geometry(spec)
        if self._has_minsize:
            if w < self.min_w:
                w = self.min_w
            if h < self.min_h:
                h = self.min_h
        self.win_w = w
        self.win_h = h
        self.req_w = w
        self.req_h = h
        self.abs_w = w
        self.abs_h = h

    def minsize(self, w: int, h: int) -> None:
        self.min_w = w
        self.min_h = h
        self._has_minsize = True
        if self.win_w < w:
            self.win_w = w
            self.req_w = w
            if self.abs_w > 0:
                self.abs_w = w
        if self.win_h < h:
            self.win_h = h
            self.req_h = h
            if self.abs_h > 0:
                self.abs_h = h

    def protocol_cb(
        self, name: str, cb_id: int, cb_owner: CTkCallbackOwner | None = None
    ) -> None:
        if name == "WM_DELETE_WINDOW":
            self.close_cb = cb_id
            self.close_owner = cb_owner

    def after_cb(
        self,
        ms: int,
        cb_id: int,
        cb_arg: str = "",
        cb_owner: CTkCallbackOwner | None = None,
    ) -> str:
        jid: int = self.next_job_id
        self.next_job_id += 1
        self.timers.append((get_ticks() + ms, cb_id, jid, cb_arg, cb_owner))
        return str(jid)

    def after_cancel(self, job_id: str) -> None:
        target: int = _parse_int_str(job_id, -1)
        kept: list[tuple[int, int, int, str, CTkCallbackOwner | None]] = []
        for t in self.timers:
            if t[2] != target:
                kept.append(t)
        self.timers = kept

    def wait_window(self, window: CTkBaseClass | None = None) -> None:
        """Run a nested modal event loop until `window` is destroyed (Tk semantics)."""
        if window is None or os_getenv("PYFASMC_HEADLESS_DIALOG", "") == "1":
            return
        lw: Window | None = self.loop_win
        if lw is None or window.destroyed:
            return
        self._run_loop(lw, window)

    def mainloop(self) -> None:
        win: Window = Window(self.win_w, self.win_h, self.win_title)
        self.win_hwnd = win.hwnd
        self.loop_win = win
        self.abs_x = 0
        self.abs_y = 0
        self.abs_w = self.win_w
        self.abs_h = self.win_h
        self._run_loop(win, None)
        self.loop_win = None
        win.close()

    def _run_loop(self, win: Window, until: CTkBaseClass | None) -> None:
        last_mx: int = 0
        last_my: int = 0
        while not self.destroyed:
            if until is not None and until.destroyed:
                break
            tls_ev: list[CTkBaseClass] = []
            _collect_toplevels(self, tls_ev)
            ev_root: CTkBaseClass = self
            if len(tls_ev) > 0:
                ev_root = tls_ev[len(tls_ev) - 1]
            events = win.get_events()
            for ev in events:
                if ev.type == QUIT:
                    if self.close_cb != 0:
                        own_q: CTkCallbackOwner = self
                        if self.close_owner is not None:
                            own_q = self.close_owner
                        own_q._dispatch_cb(self.close_cb, "")
                    else:
                        self.destroyed = True
                elif ev.type == VIDEORESIZE and ev.w >= 100 and ev.h >= 100:
                    if ev.w != self.win_w or ev.h != self.win_h:
                        pg_surf_free(win.surface.handle)
                        win.surface = Surface(ev.w, ev.h)
                        self.win_w = ev.w
                        self.win_h = ev.h
                        self.abs_w = ev.w
                        self.abs_h = ev.h
                        self._close_popup()
                elif ev.type == MOUSEWHEEL:
                    sf_w: CTkBaseClass | None = _hit_scrollable(ev_root, last_mx, last_my)
                    if sf_w is not None and sf_w.scroll_max > 0:
                        if sf_w.widget_kind == "treeview":
                            ny_tv: int = sf_w.tv_scroll_y - ev.button * 48
                            if ny_tv < 0:
                                ny_tv = 0
                            if ny_tv > sf_w.scroll_max:
                                ny_tv = sf_w.scroll_max
                            sf_w.tv_scroll_y = ny_tv
                        elif sf_w.widget_kind == "listbox":
                            ny_lb: int = sf_w.list_scroll_y - ev.button * 48
                            if ny_lb < 0:
                                ny_lb = 0
                            if ny_lb > sf_w.scroll_max:
                                ny_lb = sf_w.scroll_max
                            sf_w.list_scroll_y = ny_lb
                        else:
                            ny: int = sf_w.scroll_y - ev.button * 40
                            if ny < 0:
                                ny = 0
                            if ny > sf_w.scroll_max:
                                ny = sf_w.scroll_max
                            sf_w.scroll_y = ny
                elif ev.type == MOUSEMOTION:
                    last_mx = ev.x
                    last_my = ev.y
                    if len(self._popup_items) > 0:
                        p_tot_h: int = len(self._popup_items) * self._popup_row_h + 6
                        if (
                            self._popup_x <= ev.x < self._popup_x + self._popup_w
                            and self._popup_y <= ev.y < self._popup_y + p_tot_h
                        ):
                            pi_h: int = (ev.y - self._popup_y - 3) // self._popup_row_h
                            if 0 <= pi_h < len(self._popup_items):
                                self._popup_hover = pi_h
                            else:
                                self._popup_hover = -1
                        else:
                            self._popup_hover = -1
                    _update_hover(ev_root, ev.x, ev.y)
                    new_chain: list[CTkBaseClass] = []
                    _collect_hit_chain(ev_root, ev.x, ev.y, new_chain)
                    oi_l: int = len(self._hover_chain) - 1
                    while oi_l >= 0:
                        old_w: CTkBaseClass = self._hover_chain[oi_l]
                        if not old_w.destroyed and not _widget_in_chain(old_w, new_chain):
                            old_w.hovered = False
                            _fire_seq_on(
                                self,
                                old_w,
                                "<Leave>",
                                _make_ev_arg(
                                    ev.x - old_w.abs_x,
                                    ev.y - old_w.abs_y,
                                    old_w.abs_w,
                                    old_w.abs_h,
                                ),
                            )
                        oi_l -= 1
                    ni_e: int = 0
                    while ni_e < len(new_chain):
                        nw_w: CTkBaseClass = new_chain[ni_e]
                        if not _widget_in_chain(nw_w, self._hover_chain):
                            nw_w.hovered = True
                            _fire_seq_on(
                                self,
                                nw_w,
                                "<Enter>",
                                _make_ev_arg(
                                    ev.x - nw_w.abs_x,
                                    ev.y - nw_w.abs_y,
                                    nw_w.abs_w,
                                    nw_w.abs_h,
                                ),
                            )
                        ni_e += 1
                    self._hover_chain = new_chain
                    leaf_m: CTkBaseClass | None = (
                        new_chain[len(new_chain) - 1] if len(new_chain) > 0 else None
                    )
                    if leaf_m is not None:
                        _fire_seq_bubble(self, leaf_m, "<Motion>", ev.x, ev.y)
                    sl_d: CTkBaseClass | None = _find_dragging_slider(ev_root)
                    if sl_d is not None and sl_d.abs_w > 0:
                        frac_d: float = (ev.x - sl_d.abs_x) / sl_d.abs_w
                        if frac_d < 0.0:
                            frac_d = 0.0
                        elif frac_d > 1.0:
                            frac_d = 1.0
                        sl_d.num_val = sl_d.num_min + frac_d * (sl_d.num_max - sl_d.num_min)
                        if sl_d.any_var is not None:
                            sl_d.any_var.set_from_str(str(sl_d.num_val))
                        if sl_d.cb_id != 0:
                            own_sl: CTkCallbackOwner = self
                            if sl_d.cb_owner is not None:
                                own_sl = sl_d.cb_owner
                            own_sl._dispatch_cb(sl_d.cb_id, str(sl_d.num_val))
                elif ev.type == MOUSEBUTTONUP:
                    if ev.button == 1:
                        _clear_dragging(ev_root)
                    up_chain: list[CTkBaseClass] = []
                    _collect_hit_chain(ev_root, ev.x, ev.y, up_chain)
                    up_leaf: CTkBaseClass | None = (
                        up_chain[len(up_chain) - 1] if len(up_chain) > 0 else None
                    )
                    up_seq: str = "<ButtonRelease-1>" if ev.button == 1 else (
                        "<ButtonRelease-3>" if ev.button == 3 else "<ButtonRelease-2>"
                    )
                    _fire_seq_bubble(self, up_leaf, up_seq, ev.x, ev.y, 0, ev.button)
                elif ev.type == MOUSEBUTTONDOWN and ev.button == 3:
                    self._close_popup()
                    rc_chain: list[CTkBaseClass] = []
                    _collect_hit_chain(ev_root, ev.x, ev.y, rc_chain)
                    rc_leaf: CTkBaseClass | None = (
                        rc_chain[len(rc_chain) - 1] if len(rc_chain) > 0 else None
                    )
                    _fire_seq_bubble(self, rc_leaf, "<Button-3>", ev.x, ev.y, 0, 3)
                elif ev.type == MOUSEBUTTONDOWN and ev.button == 1:
                    if len(self._popup_items) > 0:
                        p_tot_h2: int = len(self._popup_items) * self._popup_row_h + 6
                        in_pop: bool = (
                            self._popup_x <= ev.x < self._popup_x + self._popup_w
                            and self._popup_y <= ev.y < self._popup_y + p_tot_h2
                        )
                        if in_pop:
                            pi_c: int = (ev.y - self._popup_y - 3) // self._popup_row_h
                            if 0 <= pi_c < len(self._popup_items):
                                picked_txt: str = self._popup_items[pi_c]
                                p_tgt: CTkBaseClass | None = self._popup_target
                                p_cb: int = (
                                    self._popup_cbs[pi_c] if pi_c < len(self._popup_cbs) else 0
                                )
                                p_arg: str = (
                                    self._popup_args[pi_c]
                                    if pi_c < len(self._popup_args)
                                    else picked_txt
                                )
                                p_own: CTkCallbackOwner | None = (
                                    self._popup_owners[pi_c]
                                    if pi_c < len(self._popup_owners)
                                    else None
                                )
                                self._close_popup()
                                if p_tgt is not None:
                                    if p_tgt.is_combo:
                                        _sync_entry_text(p_tgt, picked_txt)
                                        _fire_seq_on(
                                            self, p_tgt, "<<ComboboxSelected>>", picked_txt
                                        )
                                    elif p_tgt.widget_kind == "optionmenu":
                                        p_tgt.seg_value = picked_txt
                                        if p_tgt.any_var is not None:
                                            p_tgt.any_var.set_from_str(picked_txt)
                                    if p_tgt.cb_id != 0 and p_cb == 0:
                                        own_pt: CTkCallbackOwner = self
                                        if p_tgt.cb_owner is not None:
                                            own_pt = p_tgt.cb_owner
                                        own_pt._dispatch_cb(p_tgt.cb_id, picked_txt)
                                if p_cb != 0:
                                    own_pc: CTkCallbackOwner = self
                                    if p_own is not None:
                                        own_pc = p_own
                                    own_pc._dispatch_cb(p_cb, p_arg)
                            else:
                                self._close_popup()
                            continue
                        self._close_popup()
                    if len(tls_ev) > 0:
                        tl_hit: CTkBaseClass = tls_ev[len(tls_ev) - 1]
                        cx_lo: int = tl_hit.abs_x + tl_hit.abs_w - 28
                        cx_hi: int = tl_hit.abs_x + tl_hit.abs_w - 4
                        cy_lo: int = tl_hit.abs_y - 28
                        cy_hi: int = tl_hit.abs_y - 4
                        if cx_lo <= ev.x <= cx_hi and cy_lo <= ev.y <= cy_hi:
                            if tl_hit.close_cb != 0:
                                own_tlc: CTkCallbackOwner = tl_hit
                                if tl_hit.close_owner is not None:
                                    own_tlc = tl_hit.close_owner
                                own_tlc._dispatch_cb(tl_hit.close_cb, "")
                            else:
                                tl_hit.destroy()
                            continue
                    click_now: int = get_ticks()
                    is_dbl: bool = (
                        click_now - self._last_click_ms <= 400
                        and abs(ev.x - self._last_click_x) <= 6
                        and abs(ev.y - self._last_click_y) <= 6
                    )
                    self._last_click_ms = click_now
                    self._last_click_x = ev.x
                    self._last_click_y = ev.y
                    _clear_focus(ev_root)
                    hit: CTkBaseClass | None = _hit_interactive(ev_root, ev.x, ev.y)
                    if hit is not None:
                        if hit.state_str == "disabled":
                            continue
                        if hit.widget_kind == "button":
                            if hit.cb_id != 0:
                                own_b: CTkCallbackOwner = self
                                if hit.cb_owner is not None:
                                    own_b = hit.cb_owner
                                own_b._dispatch_cb(hit.cb_id, hit.cb_arg)
                        elif hit.widget_kind in ("checkbox", "switch"):
                            hit.checked = not hit.checked
                            if hit.any_var is not None:
                                hit.any_var.set_from_str(hit.on_val if hit.checked else hit.off_val)
                            if hit.cb_id != 0:
                                own_c: CTkCallbackOwner = self
                                if hit.cb_owner is not None:
                                    own_c = hit.cb_owner
                                own_c._dispatch_cb(
                                    hit.cb_id,
                                    hit.cb_arg
                                    if len(hit.cb_arg) > 0
                                    else ("1" if hit.checked else "0"),
                                )
                        elif hit.widget_kind == "radiobutton":
                            hit.checked = True
                            if hit.any_var is not None:
                                hit.any_var.set_from_str(hit.radio_val)
                            if hit.cb_id != 0:
                                own_rb: CTkCallbackOwner = self
                                if hit.cb_owner is not None:
                                    own_rb = hit.cb_owner
                                own_rb._dispatch_cb(hit.cb_id, hit.cb_arg)
                        elif hit.widget_kind == "slider" and hit.abs_w > 0:
                            hit.dragging = True
                            frac_s: float = (ev.x - hit.abs_x) / hit.abs_w
                            if frac_s < 0.0:
                                frac_s = 0.0
                            elif frac_s > 1.0:
                                frac_s = 1.0
                            hit.num_val = hit.num_min + frac_s * (hit.num_max - hit.num_min)
                            if hit.any_var is not None:
                                hit.any_var.set_from_str(str(hit.num_val))
                            if hit.cb_id != 0:
                                own_s: CTkCallbackOwner = self
                                if hit.cb_owner is not None:
                                    own_s = hit.cb_owner
                                own_s._dispatch_cb(hit.cb_id, str(hit.num_val))
                        elif hit.widget_kind == "spinbox":
                            nv_sp: float = hit.num_val
                            step_sp: float = hit.spin_inc if hit.spin_inc > 0.0 else 1.0
                            if ev.x < hit.abs_x + 25:
                                nv_sp -= step_sp
                            elif ev.x > hit.abs_x + hit.abs_w - 25:
                                nv_sp += step_sp
                            if nv_sp < hit.num_min:
                                nv_sp = hit.num_min
                            if nv_sp > hit.num_max:
                                nv_sp = hit.num_max
                            hit.num_val = nv_sp
                            hit.entry_text = str(int(nv_sp))
                            if hit.any_var is not None:
                                hit.any_var.set_from_str(hit.entry_text)
                            if hit.cb_id != 0:
                                own_sp: CTkCallbackOwner = self
                                if hit.cb_owner is not None:
                                    own_sp = hit.cb_owner
                                own_sp._dispatch_cb(hit.cb_id, hit.entry_text)
                        elif hit.widget_kind == "optionmenu" and len(hit.values) > 0:
                            empty_cbs: list[int] = [0 for _ in hit.values]
                            empty_own: list[CTkCallbackOwner | None] = [
                                hit.cb_owner for _ in hit.values
                            ]
                            self._open_popup(
                                hit, hit.values, hit.abs_x, hit.abs_y + hit.abs_h + 2,
                                hit.abs_w, empty_cbs, hit.values, empty_own,
                            )
                        elif hit.is_combo and len(hit.values) > 0:
                            empty_cbs2: list[int] = [0 for _ in hit.values]
                            empty_own2: list[CTkCallbackOwner | None] = [
                                hit.cb_owner for _ in hit.values
                            ]
                            self._open_popup(
                                hit, hit.values, hit.abs_x, hit.abs_y + hit.abs_h + 2,
                                hit.abs_w, empty_cbs2, hit.values, empty_own2,
                            )
                        elif hit.widget_kind == "segmented" and len(hit.values) > 0:
                            rel_x: int = ev.x - hit.abs_x - 2
                            seg_w: int = (hit.abs_w - 4) // len(hit.values)
                            idx: int = rel_x // seg_w if seg_w > 0 else 0
                            if idx < 0:
                                idx = 0
                            if idx >= len(hit.values):
                                idx = len(hit.values) - 1
                            val: str = hit.values[idx]
                            hit.seg_value = val
                            if hit.cb_id != 0:
                                own_sg: CTkCallbackOwner = self
                                if hit.cb_owner is not None:
                                    own_sg = hit.cb_owner
                                own_sg._dispatch_cb(hit.cb_id, val)
                        elif hit.widget_kind == "tabview" and len(hit.values) > 0:
                            tw_c: int = _tabview_tab_width(hit)
                            if tw_c > 0:
                                tidx: int = (ev.x - hit.abs_x) // tw_c
                                if 0 <= tidx < len(hit.values):
                                    hit.seg_value = hit.values[tidx]
                                    if hit.cb_id != 0:
                                        own_tvw: CTkCallbackOwner = self
                                        if hit.cb_owner is not None:
                                            own_tvw = hit.cb_owner
                                        own_tvw._dispatch_cb(hit.cb_id, hit.seg_value)
                                    _fire_seq_on(self, hit, "<<NotebookTabChanged>>", hit.seg_value)
                        elif hit.widget_kind == "listbox":
                            y_lb: int = ev.y - hit.abs_y - 2 + hit.list_scroll_y
                            r_lb: int = y_lb // 24
                            if 0 <= r_lb < len(hit.list_items):
                                hit.list_sel_idx = r_lb
                                _fire_seq_on(self, hit, "<<ListboxSelect>>", str(r_lb))
                            if is_dbl:
                                _fire_seq_on(
                                    self,
                                    hit,
                                    "<Double-1>",
                                    _make_ev_arg(
                                        ev.x - hit.abs_x,
                                        ev.y - hit.abs_y,
                                        hit.abs_w,
                                        hit.abs_h,
                                        0,
                                        1,
                                    ),
                                )
                        elif hit.widget_kind == "treeview":
                            rh_tv: int = hit.tv_row_h if hit.tv_row_h >= 16 else 24
                            hdr_off: int = rh_tv if hit.tv_show_headings else 0
                            y_off_tv: int = ev.y - hit.abs_y - hdr_off
                            prev_sel: int = hit.tv_sel_idx
                            if y_off_tv < 0 and hit.tv_show_headings:
                                cx_hc: int = hit.abs_x
                                ci_hc: int = 0
                                while ci_hc < len(hit.tv_cols):
                                    cw_hc: int = (
                                        hit.tv_col_ws[ci_hc]
                                        if ci_hc < len(hit.tv_col_ws)
                                        else 88
                                    )
                                    if cw_hc < 24:
                                        cw_hc = 24
                                    if cx_hc <= ev.x < cx_hc + cw_hc:
                                        if (
                                            ci_hc < len(hit.tv_head_cbs)
                                            and hit.tv_head_cbs[ci_hc] != 0
                                        ):
                                            own_hc: CTkCallbackOwner = self
                                            if ci_hc < len(hit.tv_head_owners):
                                                hc_opt: CTkCallbackOwner | None = (
                                                    hit.tv_head_owners[ci_hc]
                                                )
                                                if hc_opt is not None:
                                                    own_hc = hc_opt
                                            h_arg_c: str = (
                                                hit.tv_head_args[ci_hc]
                                                if ci_hc < len(hit.tv_head_args)
                                                else ""
                                            )
                                            own_hc._dispatch_cb(hit.tv_head_cbs[ci_hc], h_arg_c)
                                        break
                                    cx_hc += cw_hc
                                    ci_hc += 1
                            elif y_off_tv >= 0:
                                r_hit: int = (y_off_tv + hit.tv_scroll_y) // rh_tv
                                if 0 <= r_hit < len(hit.tv_rows):
                                    hit.tv_sel_idx = r_hit
                                    clicked_iid: str = (
                                        hit.tv_iids[r_hit] if r_hit < len(hit.tv_iids) else ""
                                    )
                                    if len(clicked_iid) > 0:
                                        if self._ctrl_down:
                                            if clicked_iid in hit.tv_sel_iids:
                                                hit.tv_sel_iids = [
                                                    s for s in hit.tv_sel_iids if s != clicked_iid
                                                ]
                                            else:
                                                hit.tv_sel_iids.append(clicked_iid)
                                        else:
                                            hit.tv_sel_iids = [clicked_iid]
                                    if r_hit != prev_sel or self._ctrl_down:
                                        _fire_seq_on(self, hit, "<<TreeviewSelect>>", clicked_iid)
                            if is_dbl:
                                _fire_seq_on(
                                    self,
                                    hit,
                                    "<Double-1>",
                                    _make_ev_arg(
                                        ev.x - hit.abs_x,
                                        ev.y - hit.abs_y,
                                        hit.abs_w,
                                        hit.abs_h,
                                        0,
                                        1,
                                    ),
                                )
                        elif hit.widget_kind == "entry" or hit.widget_kind == "textbox":
                            hit.focused = True
                            hit.sel_all = False
                        _fire_seq_bubble(self, hit, "<Button-1>", ev.x, ev.y, 0, 1)
                        if is_dbl:
                            _fire_seq_bubble(self, hit, "<Double-1>", ev.x, ev.y, 0, 1)
                    else:
                        b_chain: list[CTkBaseClass] = []
                        _collect_hit_chain(ev_root, ev.x, ev.y, b_chain)
                        b_leaf: CTkBaseClass | None = (
                            b_chain[len(b_chain) - 1] if len(b_chain) > 0 else None
                        )
                        _fire_seq_bubble(self, b_leaf, "<Button-1>", ev.x, ev.y, 0, 1)
                        if is_dbl:
                            _fire_seq_bubble(self, b_leaf, "<Double-1>", ev.x, ev.y, 0, 1)
                elif ev.type == CHAR_EV:
                    if ev.key < 32 or ev.key == 127 or self._ctrl_down:
                        continue
                    fe: CTkBaseClass | None = _find_focused_entry(ev_root)
                    if fe is not None and fe.state_str not in ("disabled", "readonly"):
                        ch_s: str = _char_from_code(ev.key)
                        if len(ch_s) > 0:
                            if fe.sel_all:
                                _sync_entry_text(fe, ch_s)
                                fe.sel_all = False
                            else:
                                _sync_entry_text(fe, _get_entry_text(fe) + ch_s)
                elif ev.type == KEYUP:
                    if ev.key in (17, K_LCTRL, K_RCTRL):
                        self._ctrl_down = False
                    fe_up: CTkBaseClass | None = _find_focused_entry(ev_root)
                    if fe_up is not None:
                        ks_up: str = _vk_to_keysym(ev.key)
                        _fire_seq_on(
                            self,
                            fe_up,
                            "<KeyRelease>",
                            _make_ev_arg(0, 0, fe_up.abs_w, fe_up.abs_h, 0, 0, ks_up, ""),
                        )
                elif ev.type == KEYDOWN:
                    if ev.key in (17, K_LCTRL, K_RCTRL):
                        self._ctrl_down = True
                    ctrl_now: bool = (
                        self._ctrl_down or pg_key_down(K_LCTRL) or pg_key_down(K_RCTRL)
                    )
                    if ctrl_now and K_a <= ev.key <= K_z:
                        ks_c: str = _vk_to_keysym(ev.key)
                        _fire_seq_on(
                            self, ev_root, "<Control-" + ks_c + ">",
                            _make_ev_arg(0, 0, 0, 0, 0, 0, ks_c, ""),
                        )
                        _fire_seq_on(
                            self, ev_root, "<Control-" + ks_c.upper() + ">",
                            _make_ev_arg(0, 0, 0, 0, 0, 0, ks_c.upper(), ""),
                        )
                        fe_cl: CTkBaseClass | None = _find_focused_entry(ev_root)
                        if fe_cl is not None:
                            if ev.key == K_a:
                                fe_cl.sel_all = True
                            elif ev.key == K_c:
                                if len(fe_cl.show_char) == 0:
                                    clipboard_set(_get_entry_text(fe_cl))
                            elif ev.key == K_x and fe_cl.state_str not in ("disabled", "readonly"):
                                if len(fe_cl.show_char) == 0:
                                    clipboard_set(_get_entry_text(fe_cl))
                                _sync_entry_text(fe_cl, "")
                                fe_cl.sel_all = False
                            elif ev.key == K_v and fe_cl.state_str not in ("disabled", "readonly"):
                                pasted: str = (
                                    ""
                                    if os_getenv("PYFASMC_HEADLESS_DIALOG", "") == "1"
                                    else clipboard_get()
                                )
                                if len(pasted) > 0:
                                    if fe_cl.widget_kind == "entry":
                                        pasted = pasted.replace("\r", "").replace("\n", " ")
                                    if fe_cl.sel_all:
                                        _sync_entry_text(fe_cl, pasted)
                                        fe_cl.sel_all = False
                                    else:
                                        _sync_entry_text(fe_cl, _get_entry_text(fe_cl) + pasted)
                        continue
                    if ev.key == K_ESCAPE:
                        if len(self._popup_items) > 0:
                            self._close_popup()
                            continue
                        if (
                            not _fire_seq_on(
                                self, ev_root, "<Escape>",
                                _make_ev_arg(0, 0, 0, 0, 0, 0, "Escape", ""),
                            )
                            and ev_root.widget_kind == "toplevel"
                        ):
                            ev_root.destroy()
                        continue
                    ks_kd: str = _vk_to_keysym(ev.key)
                    if len(ks_kd) > 0 and ks_kd.startswith("F"):
                        _fire_seq_on(
                            self, ev_root, "<" + ks_kd + ">",
                            _make_ev_arg(0, 0, 0, 0, 0, 0, ks_kd, ""),
                        )
                    fe2: CTkBaseClass | None = _find_focused_entry(ev_root)
                    if fe2 is not None:
                        if ev.key == K_BACKSPACE and fe2.state_str not in ("disabled", "readonly"):
                            if fe2.sel_all:
                                _sync_entry_text(fe2, "")
                                fe2.sel_all = False
                            else:
                                cur_bs: str = _get_entry_text(fe2)
                                if len(cur_bs) > 0:
                                    _sync_entry_text(fe2, cur_bs[: len(cur_bs) - 1])
                        elif ev.key == K_DELETE and fe2.state_str not in ("disabled", "readonly"):
                            if fe2.sel_all:
                                _sync_entry_text(fe2, "")
                                fe2.sel_all = False
                        elif ev.key == K_RETURN:
                            if fe2.widget_kind == "textbox" and fe2.state_str != "disabled":
                                fe2.entry_text = fe2.entry_text + "\n"
                            else:
                                _fire_seq_on(
                                    self, fe2, "<Return>",
                                    _make_ev_arg(0, 0, fe2.abs_w, fe2.abs_h, 0, 0, "Return", "\n"),
                                )
                        _fire_seq_on(
                            self, fe2, "<Key>",
                            _make_ev_arg(0, 0, fe2.abs_w, fe2.abs_h, 0, 0, ks_kd, ""),
                        )
            if self._is_destroyed():
                break
            now: int = get_ticks()
            fired_cbs: list[tuple[int, str, CTkCallbackOwner | None]] = []
            rem: list[tuple[int, int, int, str, CTkCallbackOwner | None]] = []
            for t in self.timers:
                if now >= t[0]:
                    fired_cbs.append((t[1], t[3], t[4]))
                else:
                    rem.append(t)
            self.timers = rem
            for cb_item in fired_cbs:
                own_tm: CTkCallbackOwner = self
                tm_opt: CTkCallbackOwner | None = cb_item[2]
                if tm_opt is not None:
                    own_tm = tm_opt
                own_tm._dispatch_cb(cb_item[0], cb_item[1])
            if self._is_destroyed():
                break
            _measure_tree(self)
            _layout_children(self)
            _fire_configure_cbs(self, self)
            mode: str = get_appearance_mode()
            cursor_on: bool = ((now // 500) % 2) == 0
            _render_node(win.surface, self, mode, cursor_on)
            tls_rd: list[CTkBaseClass] = []
            _collect_toplevels(self, tls_rd)
            if len(tls_rd) > 0:
                f_tl: Font = CTkFont(12, "bold").to_font()
                for tl_r in tls_rd:
                    tw_r: int = tl_r.req_w if tl_r.req_w > 120 else 420
                    th_r: int = tl_r.req_h if tl_r.req_h > 100 else 300
                    max_tw: int = self.win_w - 40
                    max_th: int = self.win_h - 60
                    if max_tw > 120 and tw_r > max_tw:
                        tw_r = max_tw
                    if max_th > 100 and th_r > max_th:
                        th_r = max_th
                    tl_r.abs_w = tw_r
                    tl_r.abs_h = th_r
                    tl_r.abs_x = (self.win_w - tw_r) // 2
                    tl_r.abs_y = (self.win_h - th_r) // 2 + 16
                    _measure_tree(tl_r)
                    _layout_children(tl_r)
                    win.surface.rect_ex(0, 0, self.win_w, self.win_h, 0, 0, 0, 120, 0, 0)
                    win.surface.rect_ex(
                        tl_r.abs_x + 4, tl_r.abs_y - 28, tw_r, th_r + 36, 0, 0, 0, 100, 0, 8
                    )
                    tb_bg: tuple[int, int, int] = parse_hex_color(
                        "#1E293B" if mode == "dark" else "#0284C7"
                    )
                    win.surface.rect_ex(
                        tl_r.abs_x, tl_r.abs_y - 32, tw_r, 32,
                        tb_bg[0], tb_bg[1], tb_bg[2], 255, 0, 0,
                    )
                    if len(tl_r.window_title) > 0:
                        prev_ttl: Rect = _push_clip(
                            win.surface, Rect(tl_r.abs_x + 10, tl_r.abs_y - 32, tw_r - 44, 32)
                        )
                        ts_ttl: Surface = f_tl.render(tl_r.window_title, 255, 255, 255)
                        win.surface.blit(
                            ts_ttl,
                            tl_r.abs_x + 10,
                            tl_r.abs_y - 32 + (32 - ts_ttl.height) // 2,
                        )
                        pg_surf_free(ts_ttl.handle)
                        win.surface.set_clip(prev_ttl)
                    win.surface.rect_ex(
                        tl_r.abs_x + tw_r - 28, tl_r.abs_y - 28, 24, 24,
                        220, 38, 38, 230, 0, 4,
                    )
                    ts_x: Surface = f_tl.render("X", 255, 255, 255)
                    win.surface.blit(
                        ts_x,
                        tl_r.abs_x + tw_r - 28 + (24 - ts_x.width) // 2,
                        tl_r.abs_y - 28 + (24 - ts_x.height) // 2,
                    )
                    pg_surf_free(ts_x.handle)
                    _render_node(win.surface, tl_r, mode, cursor_on)
                    win.surface.rect_ex(
                        tl_r.abs_x, tl_r.abs_y - 32, tw_r, th_r + 32,
                        148, 163, 184, 255, 2, 0,
                    )
            if len(self._popup_items) > 0:
                pop_h: int = len(self._popup_items) * self._popup_row_h + 6
                pop_bg: tuple[int, int, int] = parse_hex_color(
                    "#1E293B" if mode == "dark" else "#FFFFFF"
                )
                pop_bd: tuple[int, int, int] = parse_hex_color(
                    "#475569" if mode == "dark" else "#CBD5E1"
                )
                pop_hv: tuple[int, int, int] = parse_hex_color("#2563EB")
                pop_tc: tuple[int, int, int] = parse_hex_color(
                    "#F8FAFC" if mode == "dark" else "#0F172A"
                )
                win.surface.rect_ex(
                    self._popup_x + 3, self._popup_y + 3, self._popup_w, pop_h,
                    0, 0, 0, 90, 0, 6,
                )
                win.surface.rect_ex(
                    self._popup_x, self._popup_y, self._popup_w, pop_h,
                    pop_bg[0], pop_bg[1], pop_bg[2], 255, 0, 6,
                )
                win.surface.rect_ex(
                    self._popup_x, self._popup_y, self._popup_w, pop_h,
                    pop_bd[0], pop_bd[1], pop_bd[2], 255, 1, 6,
                )
                f_pop: Font = CTkFont(12, "normal").to_font()
                pi_r: int = 0
                while pi_r < len(self._popup_items):
                    ry_p: int = self._popup_y + 3 + pi_r * self._popup_row_h
                    is_hp: bool = pi_r == self._popup_hover
                    if is_hp:
                        win.surface.rect_ex(
                            self._popup_x + 3, ry_p, self._popup_w - 6, self._popup_row_h,
                            pop_hv[0], pop_hv[1], pop_hv[2], 255, 0, 4,
                        )
                    tc_p: tuple[int, int, int] = (255, 255, 255) if is_hp else pop_tc
                    ts_p: Surface = f_pop.render(self._popup_items[pi_r], tc_p[0], tc_p[1], tc_p[2])
                    prev_pp: Rect = _push_clip(
                        win.surface,
                        Rect(self._popup_x + 8, ry_p, self._popup_w - 16, self._popup_row_h),
                    )
                    win.surface.blit(
                        ts_p, self._popup_x + 10, ry_p + (self._popup_row_h - ts_p.height) // 2
                    )
                    pg_surf_free(ts_p.handle)
                    win.surface.set_clip(prev_pp)
                    pi_r += 1
            win.flip()
            delay(16)
