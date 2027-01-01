"""Pure-FASM compiled `tkinter` facade backed by `customtkinter` (zero Tcl/Tk/CPython)."""

from __future__ import annotations

from _tk_event import Event as Event
from customtkinter import (
    _ACTIVE_CTK_ROOTS,
    BooleanVar,
    CTk,
    CTkBaseClass,
    CTkButton,
    CTkCallbackOwner,
    CTkEntry,
    CTkFont,
    CTkFrame,
    CTkLabel,
    CTkScrollbar,
    CTkTextbox,
    DoubleVar,
    IntVar,
    StringVar,
    VarBase,
    _parse_geometry,
)
from PIL.ImageTk import PhotoImage

from . import colorchooser as colorchooser
from . import filedialog as filedialog
from . import font as font
from . import messagebox as messagebox
from . import simpledialog as simpledialog
from . import ttk as ttk

BOTH: str = "both"
BOTTOM: str = "bottom"
CENTER: str = "center"
E: str = "e"
END: str = "end"
HORIZONTAL: str = "horizontal"
LEFT: str = "left"
RIGHT: str = "right"
TOP: str = "top"
VERTICAL: str = "vertical"
W: str = "w"
X: str = "x"
Y: str = "y"
N: str = "n"
S: str = "s"
NSEW: str = "nsew"
NW: str = "nw"
NE: str = "ne"
SW: str = "sw"
SE: str = "se"
EW: str = "ew"
NS: str = "ns"
WORD: str = "word"
CHAR: str = "char"
NONE: str = "none"
DISABLED: str = "disabled"
NORMAL: str = "normal"
READONLY: str = "readonly"
FLAT: str = "flat"
SOLID: str = "solid"
RAISED: str = "raised"
SUNKEN: str = "sunken"
GROOVE: str = "groove"
RIDGE: str = "ridge"
INSERT: str = "insert"
SEL: str = "sel"
SEL_FIRST: str = "sel.first"
SEL_LAST: str = "sel.last"
ACTIVE: str = "active"
SINGLE: str = "single"
BROWSE: str = "browse"
MULTIPLE: str = "multiple"
EXTENDED: str = "extended"
FIRST: str = "first"
LAST: str = "last"
ROUND: str = "round"
BUTT: str = "butt"
PROJECTING: str = "projecting"
BEVEL: str = "bevel"
MITER: str = "miter"
ARC: str = "arc"
CHORD: str = "chord"
PIESLICE: str = "pieslice"
TRUE: int = 1
FALSE: int = 0
YES: int = 1
NO: int = 0
ANCHOR: str = "anchor"


class TclError:
    """Compatibility exception marker for `tkinter.TclError`."""

    message: str

    def __init__(self, message: str = "") -> None:
        self.message = message


class Misc(CTkBaseClass):  # type: ignore[misc]
    """Base widget/window mixin matching `tkinter.Misc` for annotations and inheritance."""


class Widget(Misc):
    """Base widget class matching `tkinter.Widget` for annotations and inheritance."""


class Tk(CTk):  # type: ignore[misc]
    """Top-level root window backed by pure-FASM Win32/GDI32 `customtkinter.CTk`."""


class Toplevel(CTkFrame):  # type: ignore[misc]
    """Lightweight child window container matching common `tkinter.Toplevel` methods."""

    geom: str

    def __init__(
        self,
        master: CTkBaseClass,
        width: int = 400,
        height: int = 300,
    ) -> None:
        super().__init__(
            master, ("#F8FAFC", "#111827"), 0, 1, ("#CBD5E1", "#334155"), width, height
        )
        self.widget_kind = "toplevel"
        self.window_title = ""
        self.geom = ""
        self.visible = True
        self.overrideredirect = False
        self.close_cb = 0

    def title(self, text: str = "") -> str:
        if len(text) > 0:
            self.window_title = text
        return self.window_title

    def geometry(self, spec: str = "") -> str:
        if len(spec) > 0:
            self.geom = spec
            if "x" in spec.lower():
                gw, gh = _parse_geometry(spec)
                self.req_w = gw
                self.req_h = gh
        return self.geom

    def wm_geometry(self, spec: str = "") -> str:
        return self.geometry(spec)

    def wm_overrideredirect(self, flag: bool = False) -> None:
        self.overrideredirect = flag

    def transient(self, master: CTkBaseClass | None = None) -> None:
        _m: CTkBaseClass | None = master
        return

    def grab_set(self) -> None:
        return

    def wait_window(self) -> None:
        return

    def focus_set(self) -> None:
        self.focused = True

    def withdraw(self) -> None:
        self.visible = False

    def deiconify(self) -> None:
        self.visible = True

    def protocol(self, name: str, cb_id: int = 0) -> None:
        if name == "WM_DELETE_WINDOW":
            self.close_cb = cb_id

    def protocol_cb(
        self, name: str, cb_id: int, cb_owner: CTkCallbackOwner | None = None
    ) -> None:
        if name == "WM_DELETE_WINDOW":
            self.close_cb = cb_id
            self.close_owner = cb_owner

    def resizable(self, width: bool = True, height: bool = True) -> None:
        _w: bool = width
        _h: bool = height
        return

    def minsize(self, width: int = 0, height: int = 0) -> None:
        if width > self.req_w:
            self.req_w = width
        if height > self.req_h:
            self.req_h = height


class Frame(CTkFrame):  # type: ignore[misc]
    """Container frame backed by `customtkinter.CTkFrame`."""

    _inner: Frame

    def __init__(
        self,
        master: CTkBaseClass,
        bg: str = "",
        width: int = 0,
        height: int = 0,
        bd: int = 0,
        borderwidth: int = 0,
        relief: str = "",
        highlightthickness: int = 0,
        highlightbackground: str = "",
        cursor: str = "",
        padx: int = 0,
        pady: int = 0,
    ) -> None:
        col: tuple[str, str] = (bg, bg) if len(bg) > 0 else ("transparent", "transparent")
        bw: int = bd if bd > 0 else borderwidth
        super().__init__(master, col, 0, bw, ("#CBD5E1", "#334155"), width, height, cursor)
        self._inner = self
        _rl: str = relief
        _ht: int = highlightthickness
        _hb: str = highlightbackground
        self.inner_pad_x = padx if padx > 0 else 0
        self.inner_pad_y = pady if pady > 0 else 0


class Label(CTkLabel):  # type: ignore[misc]
    """Text label backed by `customtkinter.CTkLabel`."""

    def __init__(
        self,
        master: CTkBaseClass,
        text: str = "",
        textvariable: StringVar | None = None,
        font: CTkFont | None = None,
        text_color: tuple[str, str] = ("#0F172A", "#F8FAFC"),
        fg_color: tuple[str, str] = ("transparent", "transparent"),
        corner_radius: int = 0,
        width: int = 0,
        height: int = 0,
        anchor: str = "center",
        justify: str = "left",
        wraplength: int = 0,
        bg: str = "",
        fg: str = "",
        background: str = "",
        foreground: str = "",
        relief: str = "",
        bd: int = 0,
        borderwidth: int = 0,
        highlightthickness: int = 0,
        highlightbackground: str = "",
        cursor: str = "",
        padx: int = 0,
        pady: int = 0,
        image: PhotoImage | None = None,
    ) -> None:
        eff_fg: str = fg if len(fg) > 0 else foreground
        eff_bg: str = bg if len(bg) > 0 else background
        tc: tuple[str, str] = (eff_fg, eff_fg) if len(eff_fg) > 0 else text_color
        fc: tuple[str, str] = (eff_bg, eff_bg) if len(eff_bg) > 0 else fg_color
        super().__init__(
            master,
            text,
            textvariable,
            font,
            tc,
            fc,
            corner_radius,
            width,
            height,
            anchor,
            justify,
            wraplength,
        )
        _rl: str = relief
        _bd: int = bd
        _bw: int = borderwidth
        _ht: int = highlightthickness
        _hb: str = highlightbackground
        _cu: str = cursor
        _px: int = padx
        _py: int = pady
        self.image = image


class Button(CTkButton):  # type: ignore[misc]
    """Push button backed by `customtkinter.CTkButton`."""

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
        bg: str = "",
        fg: str = "",
        relief: str = "",
        bd: int = 0,
        borderwidth: int = 0,
        highlightthickness: int = 0,
        highlightbackground: str = "",
        cursor: str = "",
        padx: int = 0,
        pady: int = 0,
        activebackground: str = "",
        activeforeground: str = "",
        cb_owner: CTkCallbackOwner | None = None,
        anchor: str = "",
        justify: str = "",
    ) -> None:
        fc: tuple[str, str] = (bg, bg) if len(bg) > 0 else fg_color
        tc: tuple[str, str] = (fg, fg) if len(fg) > 0 else text_color
        hc: tuple[str, str] = (
            (activebackground, activebackground) if len(activebackground) > 0 else hover_color
        )
        super().__init__(
            master,
            text,
            cb_id,
            cb_arg,
            height,
            width,
            corner_radius,
            fc,
            hc,
            tc,
            border_color,
            border_width if border_width != 0 else borderwidth,
            font,
            cb_owner,
        )
        _rl: str = relief
        _bd: int = bd
        _ht: int = highlightthickness
        _hb: str = highlightbackground
        _cu: str = cursor
        _px: int = padx
        _py: int = pady
        _af: str = activeforeground
        _ju: str = justify
        if len(anchor) > 0:
            self.anchor = anchor


class Entry(CTkEntry):  # type: ignore[misc]
    """Single-line entry backed by `customtkinter.CTkEntry`."""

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
        bg: str = "",
        fg: str = "",
        insertbackground: str = "",
        selectbackground: str = "",
        relief: str = "",
        bd: int = 0,
        borderwidth: int = 0,
        highlightthickness: int = 0,
        highlightbackground: str = "",
        highlightcolor: str = "",
        cursor: str = "",
        show: str = "",
        disabledbackground: str = "",
        disabledforeground: str = "",
        readonlybackground: str = "",
        state: str = "",
    ) -> None:
        fc: tuple[str, str] = (bg, bg) if len(bg) > 0 else fg_color
        tc: tuple[str, str] = (fg, fg) if len(fg) > 0 else text_color
        eff_bw: int = bd if bd > 0 else borderwidth
        cr: int = corner_radius
        bw: int = eff_bw if eff_bw > 0 else border_width
        if relief == "flat" and eff_bw == 0:
            bw = 0
            cr = 0
        super().__init__(
            master,
            textvariable,
            height,
            width,
            cr,
            fc,
            border_color,
            bw,
            tc,
            placeholder_text,
            font,
            justify,
        )
        self.show_char = show
        if len(state) > 0:
            self.state_str = state
        _ib: str = insertbackground
        _sb: str = selectbackground
        _rl: str = relief
        _ht: int = highlightthickness
        _hb: str = highlightbackground
        _hc: str = highlightcolor
        _cu: str = cursor


class Checkbutton(CTkBaseClass):  # type: ignore[misc]
    """Boolean toggle button backed by `CTkBaseClass`."""

    text: str
    checked: bool
    var: BooleanVar | None

    def __init__(
        self,
        master: CTkBaseClass | None = None,
        text: str = "",
        checked: bool = False,
        variable: BooleanVar | None = None,
        bg: str = "",
        fg: str = "",
        activebackground: str = "",
        activeforeground: str = "",
        selectcolor: str = "",
        highlightthickness: int = 0,
        bd: int = 0,
        anchor: str = "w",
        justify: str = "left",
        wraplength: int = 0,
        font: tuple[str, int, str] | None = None,
        cb_id: int = 0,
        cb_arg: str = "",
        cb_owner: CTkCallbackOwner | None = None,
        onvalue: str = "1",
        offvalue: str = "0",
        state: str = "normal",
    ) -> None:
        super().__init__(master, "checkbox")
        self.text = text
        self.checked = variable.get() if variable is not None else checked
        self.var = variable
        self.any_var = variable
        self.cb_id = cb_id
        self.cb_arg = cb_arg
        self.cb_owner = cb_owner
        self.on_val = onvalue
        self.off_val = offvalue
        self.state_str = state
        self.req_h = 26
        if len(bg) > 0:
            self.fg_color = (bg, bg)
        if len(fg) > 0:
            self.text_color = (fg, fg)
        _ab: str = activebackground
        _af: str = activeforeground
        _sc: str = selectcolor
        _ht: int = highlightthickness
        _bd: int = bd
        _an: str = anchor
        _ju: str = justify
        _wl: int = wraplength
        _fn: tuple[str, int, str] | None = font

    def invoke(self) -> bool:
        self.checked = not self.checked
        if self.var is not None:
            self.var.set(self.checked)
        if self.cb_id != 0 and self.cb_owner is not None:
            self.cb_owner._dispatch_cb(self.cb_id, self.cb_arg)
        return self.checked


class Radiobutton(CTkBaseClass):  # type: ignore[misc]
    """Exclusive option selector button backed by `CTkBaseClass`."""

    text: str
    value: str
    selected: bool
    var: StringVar | None

    def __init__(
        self,
        master: CTkBaseClass | None = None,
        text: str = "",
        value: str = "",
        variable: StringVar | None = None,
        bg: str = "",
        fg: str = "",
        selectcolor: str = "",
        activebackground: str = "",
        activeforeground: str = "",
        highlightthickness: int = 0,
        bd: int = 0,
        anchor: str = "w",
        justify: str = "left",
        wraplength: int = 0,
        font: tuple[str, int, str] | None = None,
        state: str = "",
        cb_id: int = 0,
        cb_arg: str = "",
        cb_owner: CTkCallbackOwner | None = None,
        indicatoron: bool = True,
    ) -> None:
        super().__init__(master, "radiobutton")
        self.text = text
        self.value = value
        self.radio_val = value
        self.var = variable
        self.any_var = variable
        self.selected = variable.get() == value if variable is not None else False
        self.checked = self.selected
        self.cb_id = cb_id
        self.cb_arg = cb_arg
        self.cb_owner = cb_owner
        self.indicator_on = indicatoron
        if len(state) > 0:
            self.state_str = state
        self.req_h = 26
        if len(bg) > 0:
            self.fg_color = (bg, bg)
        if len(fg) > 0:
            self.text_color = (fg, fg)
        _sc: str = selectcolor
        _ab: str = activebackground
        _af: str = activeforeground
        _ht: int = highlightthickness
        _bd: int = bd
        _an: str = anchor
        _ju: str = justify
        _wl: int = wraplength
        _fn: tuple[str, int, str] | None = font

    def invoke(self) -> str:
        self.selected = True
        self.checked = True
        if self.var is not None:
            self.var.set(self.value)
        if self.cb_id != 0 and self.cb_owner is not None:
            self.cb_owner._dispatch_cb(self.cb_id, self.cb_arg)
        return self.value


class Scale(CTkBaseClass):  # type: ignore[misc]
    """Numeric slider widget backed by `CTkBaseClass`."""

    from_val: float
    to_val: float
    value: float

    def __init__(
        self,
        master: CTkBaseClass | None = None,
        from_: float = 0.0,
        to: float = 100.0,
        value: float = 0.0,
        orient: str = "horizontal",
        length: int = 100,
        cb_id: int = 0,
        cb_arg: str = "",
        cb_owner: CTkCallbackOwner | None = None,
        variable: VarBase | None = None,
    ) -> None:
        super().__init__(master, "slider")
        _or: str = orient
        _ca: str = cb_arg
        self.req_w = length if length > 80 else 140
        self.req_h = 22
        self.from_val = from_
        self.to_val = to
        self.value = value
        self.num_min = from_
        self.num_max = to if to > from_ else from_ + 1.0
        self.num_val = value
        self.cb_id = cb_id
        self.cb_owner = cb_owner
        self.any_var = variable

    def get(self) -> float:
        self.value = self.num_val
        return self.value

    def set(self, value: float) -> None:
        self.value = value
        self.num_val = value


class Spinbox(CTkBaseClass):  # type: ignore[misc]
    """Numeric range selector widget matching common `tkinter.Spinbox` API."""

    from_val: float
    to_val: float
    increment: float
    value: float
    text_val: str
    int_var: IntVar | None
    cb_id: int
    cb_arg: str

    def __init__(
        self,
        master: CTkBaseClass | None = None,
        from_: float = 0.0,
        to: float = 100.0,
        increment: float = 1.0,
        value: float = 0.0,
        width: int = 10,
        textvariable: IntVar | None = None,
        cb_id: int = 0,
        cb_arg: str = "",
        to_: float = 100.0,
        font: CTkFont | None = None,
    ) -> None:
        _w: int = width
        super().__init__(master, "spinbox")
        self.from_val = from_
        self.to_val = to_ if to_ != 100.0 else to
        self.increment = increment
        self.value = value
        self.num_min = from_
        self.num_max = self.to_val
        self.num_val = value
        self.spin_inc = increment
        self.text_val = str(value)
        self.entry_text = str(int(value))
        self.int_var = textvariable
        self.any_var = textvariable
        self.cb_id = cb_id
        self.cb_arg = cb_arg
        self.req_w = width * 8 + 48 if 0 < width < 20 else 100
        self.req_h = 28
        if font is not None:
            self.font = font

    def get(self) -> str:
        return self.text_val

    def set(self, value: str) -> None:
        self.text_val = value

    def delete(self, first: int, last: int = -1) -> None:
        n: int = len(self.text_val)
        start: int = max(0, min(first, n))
        end: int = n if last < 0 else max(start, min(last, n))
        self.text_val = self.text_val[:start] + self.text_val[end:]

    def insert(self, index: int, text: str) -> None:
        n: int = len(self.text_val)
        pos: int = max(0, min(index, n))
        self.text_val = self.text_val[:pos] + text + self.text_val[pos:]


class Scrollbar(CTkScrollbar):  # type: ignore[misc]
    """Scrollbar indicator backed by `customtkinter.CTkScrollbar`."""

    def __init__(
        self,
        master: CTkBaseClass,
        orient: str = "vertical",
        orientation: str = "",
        width: int = 12,
        height: int = 120,
        fg_color: tuple[str, str] = ("#E2E8F0", "#1E293B"),
        button_color: tuple[str, str] = ("#94A3B8", "#475569"),
        cb_id: int = 0,
        cb_arg: str = "",
    ) -> None:
        _ca: str = cb_arg
        eff_orient: str = orientation if len(orientation) > 0 else orient
        super().__init__(master, eff_orient, width, height, fg_color, button_color, cb_id)


class Text(CTkTextbox):  # type: ignore[misc]
    """Multi-line text widget with tag registry and scroll API stubs."""

    tags: dict[str, str]
    marks: dict[str, str]

    def __init__(
        self,
        master: CTkBaseClass,
        width: int = 680,
        height: int = 560,
        bg: str = "",
        fg: str = "",
        bd: int = 0,
        borderwidth: int = 0,
        relief: str = "flat",
        highlightthickness: int = 0,
        highlightbackground: str = "",
        highlightcolor: str = "",
        insertbackground: str = "",
        state: str = "normal",
        cursor: str = "",
        padx: int = 0,
        pady: int = 0,
        selectbackground: str = "",
        selectforeground: str = "",
        spacing1: int = 0,
        spacing2: int = 0,
        spacing3: int = 0,
        wrap: str = "word",
        font: tuple[str, int, str] | None = None,
        undo: bool = False,
        maxundo: int = -1,
        autoseparators: bool = True,
        yscrollcommand: int = 0,
        xscrollcommand: int = 0,
    ) -> None:
        _bd: int = bd
        _bw: int = borderwidth
        _rl: str = relief
        _ht: int = highlightthickness
        _hb: str = highlightbackground
        _st: str = state
        _cr: str = cursor
        _px: int = padx
        _py: int = pady
        _sb: str = selectbackground
        _sf: str = selectforeground
        _s1: int = spacing1
        _s2: int = spacing2
        _s3: int = spacing3
        _wr: str = wrap
        _fn: tuple[str, int, str] | None = font
        _un: bool = undo
        _mu: int = maxundo
        _as: bool = autoseparators
        _ys: int = yscrollcommand
        _xs: int = xscrollcommand
        super().__init__(master, width, height)
        eff_bw: int = bd if bd > 0 else borderwidth
        if relief == "flat" and eff_bw == 0:
            self.border_width = 0
            self.corner_radius = 0
        elif eff_bw > 0:
            self.border_width = eff_bw
            self.corner_radius = 0
        if len(bg) > 0:
            self.fg_color = (bg, bg)
        if len(fg) > 0:
            self.text_color = (fg, fg)
        if padx > 0:
            self.txt_pad_x = padx
        if pady > 0:
            self.txt_pad_y = pady
        self.state_str = state
        self.tags = {}
        self.marks = {}

    def tag_configure(
        self,
        tag_name: str,
        foreground: str = "",
        background: str = "",
        font: tuple[str, int, str] | None = None,
        lmargin1: int = 0,
        lmargin2: int = 0,
        rmargin: int = 0,
        spacing1: int = 0,
        spacing2: int = 0,
        spacing3: int = 0,
        justify: str = "",
        underline: bool = False,
        overstrike: bool = False,
        offset: int = 0,
    ) -> None:
        _fn: tuple[str, int, str] | None = font
        _l1: int = lmargin1
        _l2: int = lmargin2
        _rm: int = rmargin
        _s1: int = spacing1
        _s2: int = spacing2
        _s3: int = spacing3
        _js: str = justify
        _ul: bool = underline
        _os: bool = overstrike
        _of: int = offset
        self.tags[tag_name] = foreground + "|" + background

    def tag_config(
        self,
        tag_name: str,
        foreground: str = "",
        background: str = "",
        font: tuple[str, int, str] | None = None,
        lmargin1: int = 0,
        lmargin2: int = 0,
        rmargin: int = 0,
        spacing1: int = 0,
        spacing2: int = 0,
        spacing3: int = 0,
        justify: str = "",
        underline: bool = False,
        overstrike: bool = False,
        offset: int = 0,
    ) -> None:
        self.tag_configure(
            tag_name,
            foreground,
            background,
            font,
            lmargin1,
            lmargin2,
            rmargin,
            spacing1,
            spacing2,
            spacing3,
            justify,
            underline,
            overstrike,
            offset,
        )

    def tag_names(self, index: str = "") -> list[str]:
        _ix: str = index
        return list(self.tags.keys())

    def index(self, idx: str) -> str:
        _ix: str = idx
        return "1.0"

    def search(
        self,
        pattern: str,
        index: str,
        stopindex: str = "",
        nocase: bool = False,
        regexp: bool = False,
    ) -> str:
        _pt: str = pattern
        _ix: str = index
        _si: str = stopindex
        _nc: bool = nocase
        _rx: bool = regexp
        return ""

    def edit_undo(self) -> None:
        return

    def edit_redo(self) -> None:
        return

    def tag_add(self, tag_name: str, start: str = "1.0", end: str = "end") -> None:
        _s: str = start
        _e: str = end
        if tag_name not in self.tags:
            self.tags[tag_name] = ""

    def tag_remove(self, tag_name: str, start: str = "1.0", end: str = "end") -> None:
        _s: str = start
        _e: str = end
        if tag_name in self.tags:
            self.tags.pop(tag_name)

    def tag_ranges(self, tag_name: str) -> list[str]:
        if tag_name in self.tags:
            return ["1.0", "end"]
        return []

    def compare(self, index1: str, op: str, index2: str) -> bool:
        p1: list[str] = index1.split(".")
        p2: list[str] = index2.split(".")
        l1: int = int(p1[0]) if len(p1) > 0 and p1[0].isdigit() else 999999
        c1: int = int(p1[1]) if len(p1) > 1 and p1[1].isdigit() else 0
        l2: int = int(p2[0]) if len(p2) > 0 and p2[0].isdigit() else 999999
        c2: int = int(p2[1]) if len(p2) > 1 and p2[1].isdigit() else 0
        k1: int = l1 * 100000 + c1
        k2: int = l2 * 100000 + c2
        if op == "<":
            return k1 < k2
        if op == "<=":
            return k1 <= k2
        if op == "==":
            return k1 == k2
        if op == "!=":
            return k1 != k2
        if op == ">=":
            return k1 >= k2
        if op == ">":
            return k1 > k2
        return False

    def mark_set(self, name: str, index: str) -> None:
        self.marks[name] = index

    def see(self, index: str) -> None:
        if index == "end" or index == END:
            self.scroll_y = 999999
        return

    def yview(self) -> tuple[float, float]:
        return 0.0, 1.0

    def xview(self) -> tuple[float, float]:
        return 0.0, 1.0

    def cget(self, key: str) -> str:
        if key == "wrap":
            return WORD
        return ""

    def cget_int(self, key: str) -> int:
        if key == "height":
            return int(self.req_h)
        if key == "width":
            return int(self.req_w)
        return 0

    def count(self, index1: str, index2: str, option: str = "chars") -> list[int]:
        _i1: str = index1
        _i2: str = index2
        _opt: str = option
        return [1]

    def window_create(
        self,
        index: str,
        window: CTkBaseClass | None = None,
        align: str = "",
        padx: int = 0,
        pady: int = 0,
        stretch: int = 0,
    ) -> str:
        _ix: str = index
        _al: str = align
        _st: int = stretch
        if window is not None:
            nl_cnt: int = self.entry_text.count("\n")
            eff_sz: int = -self.font.size if self.font.size < 0 else self.font.size
            line_h: int = eff_sz + 6
            px_w: int = self.txt_pad_x + padx
            py_w: int = self.txt_pad_y + nl_cnt * line_h + pady + 8
            window.place(x=px_w, y=py_w)
        return "win"


class Listbox(CTkBaseClass):  # type: ignore[misc]
    """Lightweight pure-FASM list box widget tracking string items and selection."""

    items: list[str]
    selected: list[int]
    selectmode: str

    def __init__(
        self,
        master: CTkBaseClass | None = None,
        width: int = 180,
        height: int = 120,
        selectmode: str = BROWSE,
        font: tuple[str, int, str] | None = None,
        exportselection: bool = True,
        bg: str = "",
        fg: str = "",
        selectbackground: str = "",
        relief: str = "",
        highlightthickness: int = 0,
        highlightbackground: str = "",
    ) -> None:
        super().__init__(master, "listbox")
        _f: tuple[str, int, str] | None = font
        _es: bool = exportselection
        _sb: str = selectbackground
        _rl: str = relief
        _ht: int = highlightthickness
        _hb: str = highlightbackground
        if len(bg) > 0:
            self.fg_color = (bg, bg)
        if len(fg) > 0:
            self.text_color = (fg, fg)
        self.req_w = width
        self.req_h = height
        self.selectmode = selectmode
        self.items = []
        self.list_items = self.items
        self.selected = []

    def insert(self, index: str, item: str) -> None:
        if index == END or index == "end":
            self.items.append(item)
            self.list_items = self.items
            return
        idx = int(index)
        if idx < 0:
            idx = 0
        if idx > len(self.items):
            idx = len(self.items)
        self.items.insert(idx, item)
        self.list_items = self.items

    def delete(self, first: int, last: int = -1) -> None:
        if last < 0:
            if 0 <= first < len(self.items):
                self.items.pop(first)
                self.selected = [s for s in self.selected if s != first]
                self.list_items = self.items
            return
        self.items = [self.items[i] for i in range(len(self.items)) if i < first or i > last]
        self.list_items = self.items
        self.selected = [s for s in self.selected if s < first or s > last]

    def get(self, first: int) -> str:
        if 0 <= first < len(self.items):
            return self.items[first]
        return ""

    def size(self) -> int:
        return len(self.items)

    def curselection(self) -> list[int]:
        return list(self.selected)

    def selection_clear(self, first: int = 0, last: int = -1) -> None:
        if last < 0:
            self.selected = []
            return
        self.selected = [s for s in self.selected if s < first or s > last]

    def selection_set(self, index: int) -> None:
        if 0 <= index < len(self.items) and index not in self.selected:
            if self.selectmode == SINGLE or self.selectmode == BROWSE:
                self.selected = [index]
            else:
                self.selected.append(index)

    def select_set(self, index: int) -> None:
        self.selection_set(index)

    def see(self, index: int) -> None:
        _i: int = index
        return

    def yview(self) -> tuple[float, float]:
        return 0.0, 1.0

    def xview(self) -> tuple[float, float]:
        return 0.0, 1.0


class Canvas(CTkBaseClass):  # type: ignore[misc]
    """Lightweight pure-FASM drawing canvas tracking vector item records."""

    next_id: int
    items: list[tuple[int, str, str]]

    def __init__(
        self,
        master: CTkBaseClass,
        width: int = 320,
        height: int = 240,
        bg: str = "",
        highlightthickness: int = 0,
        highlightbackground: str = "",
        borderwidth: int = 0,
        bd: int = 0,
        cursor: str = "",
    ) -> None:
        super().__init__(master, "frame")
        _ht: int = highlightthickness
        _hb: str = highlightbackground
        _bw: int = borderwidth
        _bd: int = bd
        _cr: str = cursor
        self.req_w = width
        self.req_h = height
        if len(bg) > 0:
            self.fg_color = (bg, bg)
        self.next_id = 1
        self.items = []

    def _add_item(self, kind: str, payload: str) -> int:
        iid: int = self.next_id
        self.next_id += 1
        self.items.append((iid, kind, payload))
        return iid

    def _push_vec(
        self,
        iid: int,
        kind: str,
        coords: list[float],
        fill: str,
        outline: str,
        width: float,
        text: str = "",
        anchor: str = "center",
        font: CTkFont | None = None,
    ) -> None:
        self.cv_ids.append(iid)
        self.cv_kinds.append(kind)
        self.cv_coords.append(coords)
        self.cv_fills.append(fill)
        self.cv_outlines.append(outline)
        self.cv_widths.append(width)
        self.cv_texts.append(text)
        self.cv_anchors.append(anchor)
        self.cv_fonts.append(font)

    def create_line(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        fill: str = "#000000",
        width: float = 1.0,
        dash: tuple[int, int] | None = None,
    ) -> int:
        _d: tuple[int, int] | None = dash
        iid: int = self._add_item(
            "line",
            str(x1) + "," + str(y1) + "," + str(x2) + "," + str(y2) + ":" + fill,
        )
        self._push_vec(iid, "line", [x1, y1, x2, y2], fill, "", width)
        return iid

    def create_line_pts(
        self,
        points: list[float],
        fill: str = "#000000",
        width: float = 1.0,
        smooth: bool = False,
        dash: tuple[int, int] | None = None,
    ) -> int:
        _sm: bool = smooth
        _d: tuple[int, int] | None = dash
        if len(points) >= 4:
            iid: int = self._add_item(
                "line",
                str(points[0])
                + ","
                + str(points[1])
                + ","
                + str(points[len(points) - 2])
                + ","
                + str(points[len(points) - 1])
                + ":"
                + fill,
            )
            pts_copy: list[float] = list(points)
            self._push_vec(iid, "line", pts_copy, fill, "", width)
            return iid
        return 0

    def create_rectangle(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        fill: str = "",
        outline: str = "",
        width: float = 1.0,
        dash: tuple[int, int] | None = None,
    ) -> int:
        _d: tuple[int, int] | None = dash
        iid: int = self._add_item(
            "rect",
            str(x1) + "," + str(y1) + "," + str(x2) + "," + str(y2) + ":" + fill + ":" + outline,
        )
        self._push_vec(iid, "rect", [x1, y1, x2, y2], fill, outline, width)
        return iid

    def create_oval(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        fill: str = "",
        outline: str = "",
        width: float = 1.0,
    ) -> int:
        iid: int = self._add_item(
            "oval",
            str(x1) + "," + str(y1) + "," + str(x2) + "," + str(y2) + ":" + fill,
        )
        self._push_vec(iid, "oval", [x1, y1, x2, y2], fill, outline, width)
        return iid

    def create_arc(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        start: float = 0.0,
        extent: float = 90.0,
        fill: str = "",
        outline: str = "",
        width: float = 1.0,
        style: str = "pieslice",
    ) -> int:
        iid: int = self._add_item(
            "arc",
            str(x1) + "," + str(y1) + "," + str(x2) + "," + str(y2) + ":" + fill,
        )
        self._push_vec(
            iid, "arc", [x1, y1, x2, y2, start, extent], fill, outline, width, "", style
        )
        return iid

    def create_polygon(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        x3: float,
        y3: float,
        fill: str = "",
        outline: str = "",
        width: float = 1.0,
    ) -> int:
        iid: int = self._add_item(
            "poly",
            str(x1) + "," + str(y1) + "," + str(x2) + "," + str(y2) + "," + str(x3) + "," + str(y3)
            + ":" + fill,
        )
        self._push_vec(iid, "poly", [x1, y1, x2, y2, x3, y3], fill, outline, width)
        return iid

    def create_polygon_pts(
        self,
        points: list[float],
        fill: str = "",
        outline: str = "",
        width: float = 1.0,
        smooth: bool = False,
        tags: str = "",
    ) -> int:
        _sm: bool = smooth
        _tg: str = tags
        parts: list[str] = []
        pts_copy: list[float] = []
        i: int = 0
        n: int = len(points)
        while i < n:
            parts.append(str(points[i]))
            pts_copy.append(points[i])
            i += 1
        iid: int = self._add_item("poly", ",".join(parts) + ":" + fill)
        self._push_vec(iid, "poly", pts_copy, fill, outline, width)
        return iid

    def create_text(
        self,
        x: float,
        y: float,
        text: str = "",
        fill: str = "#000000",
        font: tuple[str, int, str] | None = None,
        anchor: str = "center",
        justify: str = "left",
    ) -> int:
        _j: str = justify
        cf: CTkFont | None = None
        if font is not None:
            cf = CTkFont(font[1], font[2], font[0])
        iid: int = self._add_item("text", str(x) + "," + str(y) + ":" + text + ":" + fill)
        self._push_vec(iid, "text", [x, y], fill, "", 1.0, text, anchor, cf)
        return iid

    def create_window(
        self,
        coords: tuple[int, int],
        window: CTkBaseClass | None = None,
        anchor: str = "center",
    ) -> int:
        if window is not None:
            window.place(x=coords[0], y=coords[1])
            if (
                coords[0] == 0
                and coords[1] == 0
                and window.place_w == 0
                and (anchor == "nw" or anchor == "n" or anchor == "w")
            ):
                window.fit_parent_w = True
        return self._add_item(
            "window", str(coords[0]) + "," + str(coords[1]) + ":" + anchor
        )

    def create_image(self, x: float, y: float, anchor: str = "center") -> int:
        return self._add_item("image", str(x) + "," + str(y) + ":" + anchor)

    def itemconfigure(
        self,
        item_id: int,
        width: int = 0,
        height: int = 0,
        fill: str = "",
        outline: str = "",
        text: str = "",
        state: str = "",
    ) -> None:
        _w: int = width
        _h: int = height
        _s: str = state
        i: int = 0
        while i < len(self.cv_ids):
            if self.cv_ids[i] == item_id:
                if len(fill) > 0:
                    self.cv_fills[i] = fill
                if len(outline) > 0:
                    self.cv_outlines[i] = outline
                if len(text) > 0:
                    self.cv_texts[i] = text
                if width > 0 and self.cv_kinds[i] == "rect" and len(self.cv_coords[i]) >= 4:
                    self.cv_coords[i][2] = self.cv_coords[i][0] + float(width)
                if height > 0 and self.cv_kinds[i] == "rect" and len(self.cv_coords[i]) >= 4:
                    self.cv_coords[i][3] = self.cv_coords[i][1] + float(height)
                return
            i += 1

    def itemconfig(
        self,
        item_id: int,
        width: int = 0,
        height: int = 0,
        fill: str = "",
        outline: str = "",
        text: str = "",
        state: str = "",
    ) -> None:
        self.itemconfigure(item_id, width, height, fill, outline, text, state)

    def bbox(self, tag_or_id: str = "all") -> tuple[int, int, int, int]:
        _t: str = tag_or_id
        return (0, 0, self.req_w, self.req_h)

    def delete(self, tag_or_id: str = "all") -> None:
        if tag_or_id == "all":
            self.items = []
            self.cv_ids = []  # type: ignore[var-annotated]
            self.cv_kinds = []  # type: ignore[var-annotated]
            self.cv_coords = []  # type: ignore[var-annotated]
            self.cv_fills = []  # type: ignore[var-annotated]
            self.cv_outlines = []  # type: ignore[var-annotated]
            self.cv_widths = []  # type: ignore[var-annotated]
            self.cv_texts = []  # type: ignore[var-annotated]
            self.cv_anchors = []  # type: ignore[var-annotated]
            self.cv_fonts = []  # type: ignore[var-annotated]
            return
        self.items = [it for it in self.items if str(it[0]) != tag_or_id]
        n_ids: list[int] = []
        n_kinds: list[str] = []
        n_coords: list[list[float]] = []
        n_fills: list[str] = []
        n_outlines: list[str] = []
        n_widths: list[float] = []
        n_texts: list[str] = []
        n_anchors: list[str] = []
        n_fonts: list[CTkFont | None] = []
        i: int = 0
        while i < len(self.cv_ids):
            if str(self.cv_ids[i]) != tag_or_id:
                n_ids.append(self.cv_ids[i])
                n_kinds.append(self.cv_kinds[i])
                n_coords.append(self.cv_coords[i])
                n_fills.append(self.cv_fills[i])
                n_outlines.append(self.cv_outlines[i])
                n_widths.append(self.cv_widths[i])
                n_texts.append(self.cv_texts[i])
                n_anchors.append(self.cv_anchors[i])
                n_fonts.append(self.cv_fonts[i])
            i += 1
        self.cv_ids = n_ids
        self.cv_kinds = n_kinds
        self.cv_coords = n_coords
        self.cv_fills = n_fills
        self.cv_outlines = n_outlines
        self.cv_widths = n_widths
        self.cv_texts = n_texts
        self.cv_anchors = n_anchors
        self.cv_fonts = n_fonts

    def yview(self) -> tuple[float, float]:
        return 0.0, 1.0

    def xview(self) -> tuple[float, float]:
        return 0.0, 1.0


class Menu(CTkBaseClass):  # type: ignore[misc]
    """Lightweight menu item registry matching common `tkinter.Menu` methods."""

    entries: list[tuple[str, str]]
    tearoff: int
    menu_labels: list[str]
    menu_cbs: list[int]
    menu_args: list[str]
    menu_owners: list[CTkCallbackOwner | None]

    def __init__(self, master: CTkBaseClass | None = None, tearoff: int = 0) -> None:
        super().__init__(master, "frame")
        self.tearoff = tearoff
        self.entries = []

    def add_command(
        self,
        label: str = "",
        cb_id: int = 0,
        cb_arg: str = "",
        accelerator: str = "",
        state: str = "",
        cb_owner: CTkCallbackOwner | None = None,
    ) -> None:
        _acc: str = accelerator
        _st: str = state
        self.entries.append(("command", label))
        self.menu_labels.append(label)
        self.menu_cbs.append(cb_id)
        self.menu_args.append(cb_arg)
        self.menu_owners.append(cb_owner)

    def add_separator(self) -> None:
        self.entries.append(("separator", ""))

    def add_cascade(self, label: str = "", menu: Menu | None = None) -> None:
        _m: Menu | None = menu
        self.entries.append(("cascade", label))

    def add_checkbutton(self, label: str = "") -> None:
        self.entries.append(("checkbutton", label))

    def tk_popup(self, x: int, y: int) -> None:
        if len(_ACTIVE_CTK_ROOTS) == 0 or len(self.menu_labels) == 0:
            return
        root: CTk = _ACTIVE_CTK_ROOTS[len(_ACTIVE_CTK_ROOTS) - 1]
        root._open_popup(
            None,
            self.menu_labels,
            x,
            y,
            180,
            self.menu_cbs,
            self.menu_args,
            self.menu_owners,
        )

    def grab_release(self) -> None:
        if len(_ACTIVE_CTK_ROOTS) > 0:
            _ACTIVE_CTK_ROOTS[len(_ACTIVE_CTK_ROOTS) - 1]._close_popup()
        return

    def delete(self, index1: int, index2: int = -1) -> None:
        if index2 < 0:
            if 0 <= index1 < len(self.entries):
                self.entries.pop(index1)
            if 0 <= index1 < len(self.menu_labels):
                self.menu_labels.pop(index1)
                self.menu_cbs.pop(index1)
                self.menu_args.pop(index1)
                self.menu_owners.pop(index1)
            return
        self.entries = [
            self.entries[i] for i in range(len(self.entries)) if i < index1 or i > index2
        ]
        self.menu_labels = [
            self.menu_labels[i] for i in range(len(self.menu_labels)) if i < index1 or i > index2
        ]
        self.menu_cbs = [
            self.menu_cbs[i] for i in range(len(self.menu_cbs)) if i < index1 or i > index2
        ]
        self.menu_args = [
            self.menu_args[i] for i in range(len(self.menu_args)) if i < index1 or i > index2
        ]
        self.menu_owners = [
            self.menu_owners[i] for i in range(len(self.menu_owners)) if i < index1 or i > index2
        ]


class OptionMenu(CTkBaseClass):  # type: ignore[misc]
    """Dropdown selector widget matching common `tkinter.OptionMenu` API."""

    variable: StringVar
    values: list[str]
    menu: Menu

    def __init__(
        self,
        master: CTkBaseClass,
        variable: StringVar,
        value: str = "",
        extra_values: list[str] | None = None,
        cb_id: int = 0,
        cb_arg: str = "",
        cb_owner: CTkCallbackOwner | None = None,
    ) -> None:
        _ca: str = cb_arg
        super().__init__(master, "optionmenu")
        self.variable = variable
        self.any_var = variable
        self.cb_id = cb_id
        self.cb_owner = cb_owner
        self.values = [value] if len(value) > 0 else []
        if extra_values is not None:
            ei: int = 0
            while ei < len(extra_values):
                ev_s: str = extra_values[ei]
                if not (ei == 0 and ev_s == value):
                    self.values.append(ev_s)
                ei += 1
        self.seg_value = value
        self.req_w = 130
        self.req_h = 28
        self.corner_radius = 6
        self.fg_color = ("#E2E8F0", "#1E293B")
        self.text_color = ("#0F172A", "#F8FAFC")
        self.menu = Menu(self, 0)
        for v in self.values:
            self.menu.add_command(v)
        if len(value) > 0:
            self.variable.set(value)

    def __getitem__(self, key: str) -> Menu:
        _k: str = key
        return self.menu

    def get(self) -> str:
        return self.variable.get()  # type: ignore[no-any-return]

    def set(self, value: str) -> None:
        self.variable.set(value)


__all__ = [
    "ACTIVE",
    "ANCHOR",
    "ARC",
    "BEVEL",
    "BOTH",
    "BOTTOM",
    "BROWSE",
    "BUTT",
    "CENTER",
    "CHAR",
    "CHORD",
    "DISABLED",
    "END",
    "EW",
    "EXTENDED",
    "FALSE",
    "FIRST",
    "FLAT",
    "GROOVE",
    "HORIZONTAL",
    "INSERT",
    "LAST",
    "LEFT",
    "MITER",
    "MULTIPLE",
    "NE",
    "NO",
    "NONE",
    "NORMAL",
    "NS",
    "NSEW",
    "NW",
    "PIESLICE",
    "PROJECTING",
    "RAISED",
    "READONLY",
    "RIDGE",
    "RIGHT",
    "ROUND",
    "SE",
    "SEL",
    "SEL_FIRST",
    "SEL_LAST",
    "SINGLE",
    "SOLID",
    "SUNKEN",
    "SW",
    "TOP",
    "TRUE",
    "VERTICAL",
    "WORD",
    "YES",
    "BooleanVar",
    "Button",
    "Canvas",
    "Checkbutton",
    "DoubleVar",
    "E",
    "Entry",
    "Event",
    "Frame",
    "IntVar",
    "Label",
    "Listbox",
    "Menu",
    "Misc",
    "N",
    "OptionMenu",
    "Radiobutton",
    "S",
    "Scale",
    "Scrollbar",
    "Spinbox",
    "StringVar",
    "TclError",
    "Text",
    "Tk",
    "Toplevel",
    "W",
    "Widget",
    "X",
    "Y",
    "colorchooser",
    "filedialog",
    "font",
    "messagebox",
    "simpledialog",
    "ttk",
]
