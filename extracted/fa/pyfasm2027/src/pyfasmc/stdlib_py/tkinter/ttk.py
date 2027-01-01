"""Pure-FASM compiled `tkinter.ttk` facade backed by `customtkinter` (zero Tcl/Tk)."""

from __future__ import annotations

from customtkinter import (
    BooleanVar,
    CTkBaseClass,
    CTkButton,
    CTkCallbackOwner,
    CTkEntry,
    CTkFont,
    CTkFrame,
    CTkLabel,
    CTkScrollbar,
    IntVar,
    StringVar,
    VarBase,
)
from PIL.ImageTk import PhotoImage


class Button(CTkButton):  # type: ignore[misc]
    """Themed push button backed by `customtkinter.CTkButton`."""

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
        bootstyle: str = "",
        state: str = "",
        image: PhotoImage | None = None,
        compound: str = "",
        cb_owner: CTkCallbackOwner | None = None,
    ) -> None:
        super().__init__(
            master,
            text,
            cb_id,
            cb_arg,
            height,
            width,
            corner_radius,
            fg_color,
            hover_color,
            text_color,
            border_color,
            border_width,
            font,
            cb_owner,
        )
        _bs: str = bootstyle
        _st: str = state
        self.compound = compound
        self.image = image


class Entry(CTkEntry):  # type: ignore[misc]
    """Themed single-line entry backed by `customtkinter.CTkEntry`."""


class Frame(CTkFrame):  # type: ignore[misc]
    """Themed container frame backed by `customtkinter.CTkFrame`."""

    def __init__(
        self,
        master: CTkBaseClass,
        fg_color: tuple[str, str] = ("transparent", "transparent"),
        corner_radius: int = 0,
        border_width: int = 0,
        border_color: tuple[str, str] = ("#CBD5E1", "#334155"),
        width: int = 0,
        height: int = 0,
        cursor: str = "",
        padding: int = 0,
        relief: str = "",
        borderwidth: int = 0,
    ) -> None:
        super().__init__(
            master, fg_color, corner_radius, border_width, border_color, width, height, cursor
        )
        _p: int = padding
        _rel: str = relief
        _bw: int = borderwidth


class Label(CTkLabel):  # type: ignore[misc]
    """Themed text label backed by `customtkinter.CTkLabel`."""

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
        bootstyle: str = "",
        foreground: str = "",
        background: str = "",
        cursor: str = "",
    ) -> None:
        tc: tuple[str, str] = (foreground, foreground) if len(foreground) > 0 else text_color
        fc: tuple[str, str] = (background, background) if len(background) > 0 else fg_color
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
        _bs: str = bootstyle
        _cr: str = cursor


class Scrollbar(CTkScrollbar):  # type: ignore[misc]
    """Themed scrollbar backed by `customtkinter.CTkScrollbar`."""

    def __init__(
        self,
        master: CTkBaseClass,
        orientation: str = "vertical",
        width: int = 12,
        height: int = 120,
        fg_color: tuple[str, str] = ("#E2E8F0", "#1E293B"),
        button_color: tuple[str, str] = ("#94A3B8", "#475569"),
        cb_id: int = 0,
        cb_arg: str = "",
        orient: str = "",
        style: str = "",
    ) -> None:
        eff_orient: str = orient if len(orient) > 0 else orientation
        super().__init__(master, eff_orient, width, height, fg_color, button_color, cb_id)
        self.cb_arg = cb_arg
        _sty: str = style


class Style:
    """Lightweight theme/style configuration registry."""

    theme_name: str
    configs: dict[str, str]

    def __init__(self, theme: str = "darkly") -> None:
        self.theme_name = theme
        self.configs = {}

    def theme_use(self, theme: str = "") -> str:
        if len(theme) > 0:
            self.theme_name = theme
        return self.theme_name

    def layout(
        self,
        style_name: str,
        layoutspec: list[tuple[str, dict[str, str]]] | None = None,
    ) -> list[tuple[str, dict[str, str]]]:
        _sn: str = style_name
        if layoutspec is not None:
            return layoutspec
        return []

    def configure(
        self,
        style_name: str,
        foreground: str = "",
        background: str = "",
        fieldbackground: str = "",
        rowheight: int = 0,
        borderwidth: int = 0,
        relief: str = "",
        font: tuple[str, int, str] | None = None,
        padding: tuple[int, int] | None = None,
        troughcolor: str = "",
        bordercolor: str = "",
        lightcolor: str = "",
        darkcolor: str = "",
        thickness: int = 0,
        arrowcolor: str = "",
        gripcount: int = 0,
        width: int = 0,
    ) -> None:
        _fb: str = fieldbackground
        _rh: int = rowheight
        _bw: int = borderwidth
        _rel: str = relief
        _fn: tuple[str, int, str] | None = font
        _pd: tuple[int, int] | None = padding
        _tc: str = troughcolor
        _bc: str = bordercolor
        _lc: str = lightcolor
        _dc: str = darkcolor
        _th: int = thickness
        _ac: str = arrowcolor
        _gc: int = gripcount
        _w: int = width
        self.configs[style_name] = foreground + "|" + background

    def map(
        self,
        style_name: str,
        background: list[tuple[str, str]] | None = None,
        foreground: list[tuple[str, str]] | None = None,
        fieldbackground: list[tuple[str, str]] | None = None,
    ) -> None:
        _sn: str = style_name
        _bg: list[tuple[str, str]] | None = background
        _fg: list[tuple[str, str]] | None = foreground
        _fb: list[tuple[str, str]] | None = fieldbackground


class Treeview(CTkBaseClass):  # type: ignore[misc]
    """Pure-FASM tabular tree/grid record store matching common `ttk.Treeview` API."""

    columns: list[str]
    headings: dict[str, str]
    rows: list[tuple[str, list[str]]]
    row_texts: list[str]
    selection_ids: list[str]
    tv_iids: list[str]
    tv_sel_iids: list[str]
    next_iid: int
    tag_bg: dict[str, str]
    tag_fg: dict[str, str]

    def __init__(
        self,
        master: CTkBaseClass | None = None,
        columns: list[str] | None = None,
        show: str = "",
        height: int = 0,
        selectmode: str = "browse",
        style: str = "",
    ) -> None:
        super().__init__(master, "treeview")
        _sm: str = selectmode
        _st: str = style
        if height > 0:
            self.req_h = height * 20
        self.tv_show_headings = len(show) == 0 or "headings" in show
        self.columns = list(columns) if columns is not None else []
        self.tv_cols = list(self.columns)
        self.tv_col_ws = [88 for _ in self.columns]
        self.tv_heads = list(self.columns)
        self.headings = {}
        self.rows = []
        self.row_texts = []
        self.tv_rows: list[list[str]] = []
        self.tv_row_tags: list[str] = []
        self.tv_tag_bg: dict[str, str] = {}
        self.tv_tag_fg: dict[str, str] = {}
        self.selection_ids = []
        self.tv_sel_idx = -1
        self.next_iid = 1
        self.tag_bg = {}
        self.tag_fg = {}

    def __setitem__(self, key: str, value: list[str]) -> None:
        if key == "columns":
            self.columns = list(value)
            self.tv_cols = list(value)
            self.tv_col_ws = [48 if c == "#" else 88 for c in value]
            self.tv_heads = [self.headings.get(c, c) for c in value]

    def column(
        self,
        col: str,
        width: int = 0,
        minwidth: int = 0,
        anchor: str = "",
        stretch: bool = True,
    ) -> None:
        _mw: int = minwidth
        _a: str = anchor
        _st: bool = stretch
        if width > 0:
            ci: int = 0
            while ci < len(self.tv_cols):
                if self.tv_cols[ci] == col:
                    self.tv_col_ws[ci] = width
                    return
                ci += 1

    def heading(
        self,
        col: str,
        text: str = "",
        anchor: str = "",
        cb_id: int = 0,
        cb_arg: str = "",
        cb_owner: CTkCallbackOwner | None = None,
    ) -> str:
        _a: str = anchor
        ci: int = 0
        while ci < len(self.tv_cols):
            if len(self.tv_head_cbs) < len(self.tv_cols):
                self.tv_head_cbs.append(0)
                self.tv_head_args.append("")
                self.tv_head_owners.append(None)
            if self.tv_cols[ci] == col:
                if len(text) > 0:
                    self.headings[col] = text
                    self.tv_heads[ci] = text
                if cb_id != 0:
                    self.tv_head_cbs[ci] = cb_id
                    self.tv_head_args[ci] = cb_arg
                    self.tv_head_owners[ci] = cb_owner
                break
            ci += 1
        return self.headings.get(col, "")

    def insert(
        self,
        parent: str = "",
        index: str = "end",
        iid: str = "",
        values: list[str] | None = None,
        text: str = "",
        open: bool = False,
        tags: list[str] | None = None,
    ) -> str:
        _p: str = parent
        _idx: str = index
        _txt: str = text
        _op: bool = open
        row_tag: str = tags[0] if tags is not None and len(tags) > 0 else ""
        row_id: str = iid if len(iid) > 0 else "I" + str(self.next_iid)
        self.next_iid += 1
        row_vals: list[str] = list(values) if values is not None else []
        self.rows.append((row_id, row_vals))
        self.row_texts.append(text)
        self.tv_row_tags.append(row_tag)
        self.tv_iids.append(row_id)
        if len(self.tv_cols) > 0:
            self.tv_rows.append(row_vals)
        else:
            self.tv_rows.append([text] if len(text) > 0 else row_vals)
        return row_id

    def detach(self, iid: str) -> None:
        _i: str = iid
        return

    def reattach(self, iid: str, parent: str, index: int) -> None:
        _i: str = iid
        _p: str = parent
        _ix: int = index
        return

    def identify_region(self, x: int, y: int) -> str:
        rh: int = self.tv_row_h if self.tv_row_h >= 16 else 24
        if self.tv_show_headings and 0 <= y < rh:
            return "heading"
        if len(self.identify_row(y)) > 0 and len(self.identify_column(x)) > 0:
            return "cell"
        return "nothing"

    def identify_row(self, y: int) -> str:
        rh: int = self.tv_row_h if self.tv_row_h >= 16 else 24
        hdr: int = rh if self.tv_show_headings else 0
        y_off: int = y - hdr
        if y_off < 0:
            return ""
        r_idx: int = y_off // rh
        if 0 <= r_idx < len(self.rows):
            return self.rows[r_idx][0]
        return ""

    def identify_column(self, x: int) -> str:
        if x < 0:
            return ""
        cx: int = 0
        ci: int = 0
        while ci < len(self.tv_cols):
            cw: int = self.tv_col_ws[ci] if ci < len(self.tv_col_ws) else 88
            if cw < 24:
                cw = 24
            if x < cx + cw:
                return "#" + str(ci + 1)
            cx += cw
            ci += 1
        return ""

    def get_children(self, item: str = "") -> list[str]:
        _it: str = item
        return [r[0] for r in self.rows]

    def set(self, item: str, column: str = "") -> str:
        col_idx: int = -1
        if column.startswith("#") and len(column) > 1:
            num_s: str = column[1:]
            if num_s.isdigit():
                col_idx = int(num_s) - 1
        else:
            ci: int = 0
            while ci < len(self.tv_cols):
                if self.tv_cols[ci] == column:
                    col_idx = ci
                    break
                ci += 1
        for r in self.rows:
            if r[0] == item:
                if col_idx >= 0 and col_idx < len(r[1]):
                    return r[1][col_idx]
                if len(column) == 0 and len(r[1]) > 0:
                    return r[1][0]
                return ""
        return ""

    def move(self, item: str, parent: str = "", index: int = 0) -> None:
        _p: str = parent
        n_r: int = len(self.rows)
        src_i: int = -1
        ri: int = 0
        while ri < n_r:
            if self.rows[ri][0] == item:
                src_i = ri
                break
            ri += 1
        if src_i < 0:
            return
        dst_i: int = index
        if dst_i < 0:
            dst_i = 0
        if dst_i >= n_r:
            dst_i = n_r - 1
        if src_i == dst_i:
            return
        mv_row: tuple[str, list[str]] = self.rows.pop(src_i)
        self.rows.insert(dst_i, mv_row)
        if src_i < len(self.row_texts):
            mv_tx: str = self.row_texts.pop(src_i)
            self.row_texts.insert(dst_i, mv_tx)
        if src_i < len(self.tv_rows):
            mv_tv: list[str] = self.tv_rows.pop(src_i)
            self.tv_rows.insert(dst_i, mv_tv)
        if src_i < len(self.tv_row_tags):
            mv_tg: str = self.tv_row_tags.pop(src_i)
            self.tv_row_tags.insert(dst_i, mv_tg)

    def delete(self, iid: str) -> None:
        new_rows: list[tuple[str, list[str]]] = []
        new_texts: list[str] = []
        new_tv: list[list[str]] = []
        new_tags: list[str] = []
        new_iids: list[str] = []
        ri: int = 0
        while ri < len(self.rows):
            r = self.rows[ri]
            tx: str = self.row_texts[ri] if ri < len(self.row_texts) else ""
            tg: str = self.tv_row_tags[ri] if ri < len(self.tv_row_tags) else ""
            if r[0] != iid:
                new_rows.append(r)
                new_texts.append(tx)
                new_tags.append(tg)
                new_iids.append(r[0])
                if len(self.tv_cols) > 0:
                    new_tv.append(r[1])
                else:
                    new_tv.append([tx] if len(tx) > 0 else r[1])
            ri += 1
        self.rows = new_rows
        self.row_texts = new_texts
        self.tv_rows = new_tv
        self.tv_row_tags = new_tags
        self.tv_iids = new_iids
        self.selection_ids = [s for s in self.selection_ids if s != iid]
        self.tv_sel_iids = [s for s in self.tv_sel_iids if s != iid]
        if self.tv_sel_idx >= len(self.tv_rows):
            self.tv_sel_idx = -1

    def selection(self) -> list[str]:
        if len(self.tv_sel_iids) > 0:
            self.selection_ids = list(self.tv_sel_iids)
        return list(self.selection_ids)

    def selection_set(self, iid: str) -> None:
        self.selection_ids = [iid]
        self.tv_sel_iids = [iid]
        self.tv_sel_idx = -1
        ri: int = 0
        while ri < len(self.rows):
            if self.rows[ri][0] == iid:
                self.tv_sel_idx = ri
                return
            ri += 1

    def item_values(self, iid: str) -> list[str]:
        for r in self.rows:
            if r[0] == iid:
                return list(r[1])
        return []

    def item(
        self,
        iid: str,
        option: str = "",
        values: list[str] | None = None,
        tags: list[str] | None = None,
    ) -> list[str]:
        if values is not None or tags is not None:
            updated: list[tuple[str, list[str]]] = []
            ri: int = 0
            while ri < len(self.rows):
                r = self.rows[ri]
                if r[0] == iid:
                    if values is not None:
                        nv: list[str] = list(values)
                        updated.append((r[0], nv))
                        if ri < len(self.tv_rows):
                            self.tv_rows[ri] = nv
                    else:
                        updated.append(r)
                    if tags is not None and ri < len(self.tv_row_tags):
                        self.tv_row_tags[ri] = tags[0] if len(tags) > 0 else ""
                else:
                    updated.append(r)
                ri += 1
            self.rows = updated
        if option == "tags":
            ri_t: int = 0
            while ri_t < len(self.rows):
                if self.rows[ri_t][0] == iid:
                    if ri_t < len(self.tv_row_tags) and len(self.tv_row_tags[ri_t]) > 0:
                        return [self.tv_row_tags[ri_t]]
                    return []
                ri_t += 1
            return []
        return self.item_values(iid)

    def tag_configure(
        self,
        tagname: str,
        background: str = "",
        foreground: str = "",
        font: tuple[str, int, str, str] | None = None,
    ) -> None:
        _f: tuple[str, int, str, str] | None = font
        if len(background) > 0:
            self.tag_bg[tagname] = background
            self.tv_tag_bg[tagname] = background
        if len(foreground) > 0:
            self.tag_fg[tagname] = foreground
            self.tv_tag_fg[tagname] = foreground

    def yview(self, first: float = 0.0, last: float = 1.0) -> None:
        _a: float = first
        _b: float = last

    def xview(self, first: float = 0.0, last: float = 1.0) -> None:
        _a: float = first
        _b: float = last

    def bbox(self, item: str, column: str = "") -> tuple[int, int, int, int]:
        rh: int = self.tv_row_h if self.tv_row_h >= 16 else 24
        r_idx: int = -1
        ri: int = 0
        while ri < len(self.rows):
            if self.rows[ri][0] == item:
                r_idx = ri
                break
            ri += 1
        if r_idx < 0:
            return (0, 0, 0, 0)
        y_pos: int = (rh if self.tv_show_headings else 0) + r_idx * rh
        if len(column) == 0:
            return (0, y_pos, self.abs_w if self.abs_w > 0 else 80, rh)
        cx: int = 0
        ci: int = 0
        while ci < len(self.tv_cols):
            cw: int = self.tv_col_ws[ci] if ci < len(self.tv_col_ws) else 88
            if cw < 24:
                cw = 24
            if self.tv_cols[ci] == column:
                return (cx, y_pos, cw, rh)
            cx += cw
            ci += 1
        return (0, y_pos, 80, rh)

    def see(self, item: str) -> None:
        _i: str = item
        return


class Notebook(CTkBaseClass):  # type: ignore[misc]
    """Pure-FASM tabbed notebook container."""

    tabs: list[tuple[str, CTkBaseClass]]
    current_index: int

    def __init__(self, master: CTkBaseClass | None = None) -> None:
        super().__init__(master, "tabview")
        self.tabs = []
        self.current_index = 0
        self.fg_color = ("#E2E8F0", "#1E293B")
        self.selected_color = ("#2563EB", "#3B82F6")
        self.text_color = ("#0F172A", "#F8FAFC")

    def add(self, child: CTkBaseClass, text: str = "") -> None:
        self.tabs.append((text, child))
        self.values.append(text)
        if len(self.values) == 1:
            self.seg_value = text

    def select(self, tab_index: int = -1) -> int:
        if 0 <= tab_index < len(self.tabs):
            self.current_index = tab_index
            self.seg_value = self.tabs[tab_index][0]
        return self.current_index

    def tab_text(self, tab_index: int) -> str:
        if 0 <= tab_index < len(self.tabs):
            return self.tabs[tab_index][0]
        return ""


class LabelFrame(CTkBaseClass):  # type: ignore[misc]
    """Container frame with a title header."""

    text: str

    def __init__(
        self,
        master: CTkBaseClass | None = None,
        text: str = "",
        padding: int = 4,
    ) -> None:
        super().__init__(master, "frame")
        self.text = text
        self.border_width = 1
        self.border_color = ("#CBD5E1", "#334155")
        self.corner_radius = 4
        _p: int = padding


class Labelframe(LabelFrame):
    """Alias matching ttk's lowercase `Labelframe` spelling."""


class Checkbutton(CTkBaseClass):  # type: ignore[misc]
    """Boolean toggle button."""

    text: str
    checked: bool
    variable: BooleanVar | None

    def __init__(
        self,
        master: CTkBaseClass | None = None,
        text: str = "",
        checked: bool = False,
        variable: BooleanVar | None = None,
        bootstyle: str = "",
        cb_id: int = 0,
        cb_arg: str = "",
        cb_owner: CTkCallbackOwner | None = None,
    ) -> None:
        super().__init__(master, "checkbox")
        self.text = text
        self.variable = variable
        self.any_var = variable
        self.checked = variable.get() if variable is not None else checked
        self.cb_id = cb_id
        self.cb_arg = cb_arg
        self.cb_owner = cb_owner
        self.req_h = 26
        self.fg_color = ("#2563EB", "#3B82F6")
        _bs: str = bootstyle

    def invoke(self) -> bool:
        self.checked = not self.checked
        if self.variable is not None:
            self.variable.set(self.checked)
        return self.checked


class Radiobutton(CTkBaseClass):  # type: ignore[misc]
    """Exclusive option selector button."""

    text: str
    value: str
    selected: bool
    variable: StringVar | None
    int_var: IntVar | None

    def __init__(
        self,
        master: CTkBaseClass | None = None,
        text: str = "",
        value: str = "",
        variable: StringVar | None = None,
        cb_id: int = 0,
        cb_arg: str = "",
        int_var: IntVar | None = None,
        cb_owner: CTkCallbackOwner | None = None,
    ) -> None:
        super().__init__(master, "radiobutton")
        self.text = text
        self.value = value
        self.radio_val = value
        self.variable = variable
        self.int_var = int_var
        self.any_var = int_var if int_var is not None else variable
        self.selected = (
            variable.get() == value if variable is not None else (
                str(int_var.get()) == value if int_var is not None else False
            )
        )
        self.checked = self.selected
        self.cb_id = cb_id
        self.cb_arg = cb_arg
        self.cb_owner = cb_owner
        self.req_h = 26

    def invoke(self) -> None:
        self.selected = True
        if self.variable is not None:
            self.variable.set(self.value)
        if self.int_var is not None and len(self.value) > 0:
            start: int = 1 if self.value[0] == "-" else 0
            if start < len(self.value) and self.value[start:].isdigit():
                self.int_var.set(int(self.value))


class Combobox(CTkBaseClass):  # type: ignore[misc]
    """Drop-down selection widget."""

    values: list[str]
    current_value: str
    current_index: int
    textvariable: StringVar | None
    int_var: IntVar | None
    state: str

    def __init__(
        self,
        master: CTkBaseClass | None = None,
        values: list[str] | None = None,
        width: int = 160,
        textvariable: StringVar | None = None,
        state: str = "",
        font: CTkFont | None = None,
        int_var: IntVar | None = None,
    ) -> None:
        super().__init__(master, "entry")
        _f: CTkFont | None = font
        self.values = list(values) if values is not None else []
        self.textvariable = textvariable
        self.int_var = int_var
        self.state = state
        if textvariable is not None and len(textvariable.get()) > 0:
            self.current_value = textvariable.get()
        elif int_var is not None:
            self.current_value = str(int_var.get())
        else:
            self.current_value = self.values[0] if len(self.values) > 0 else ""
            if textvariable is not None:
                textvariable.set(self.current_value)
        self.current_index = 0 if len(self.values) > 0 else -1
        self.is_combo = True
        self.fg_color = ("#FFFFFF", "#1E293B")
        self.text_color = ("#0F172A", "#F8FAFC")
        self.border_color = ("#CBD5E1", "#475569")
        self.border_width = 1
        self.corner_radius = 4
        self.entry_text = self.current_value
        self.req_w = width * 7 + 28 if 0 < width < 30 else width

    def get(self) -> str:
        if self.textvariable is not None:
            return self.textvariable.get()  # type: ignore[no-any-return]
        if self.int_var is not None:
            return str(self.int_var.get())
        return self.current_value

    def _sync_int_var(self, value: str) -> None:
        if self.int_var is None or len(value) == 0:
            return
        start: int = 1 if value[0] == "-" else 0
        if start >= len(value):
            return
        if value[start:].isdigit():
            self.int_var.set(int(value))

    def set(self, value: str) -> None:
        self.current_value = value
        self.entry_text = value
        if self.textvariable is not None:
            self.textvariable.set(value)
        self._sync_int_var(value)
        for i in range(len(self.values)):
            if self.values[i] == value:
                self.current_index = i
                return

    def current(self, index: int = -1) -> int:
        if 0 <= index < len(self.values):
            self.current_index = index
            self.current_value = self.values[index]
            self.entry_text = self.current_value
            if self.textvariable is not None:
                self.textvariable.set(self.current_value)
            self._sync_int_var(self.current_value)
        return self.current_index


class Scale(CTkBaseClass):  # type: ignore[misc]
    """Themed numeric slider widget matching `tkinter.ttk.Scale`."""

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
    """Numeric range selector widget."""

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


class Separator(CTkBaseClass):  # type: ignore[misc]
    """Visual horizontal or vertical divider."""

    orient: str

    def __init__(
        self,
        master: CTkBaseClass | None = None,
        orient: str = "horizontal",
    ) -> None:
        super().__init__(master, "frame")
        self.orient = orient
        self.fg_color = ("#CBD5E1", "#475569")
        if orient == "vertical":
            self.req_w = 2
        else:
            self.req_h = 2


class Panedwindow(CTkBaseClass):  # type: ignore[misc]
    """Multi-pane split container."""

    orient: str
    panes: list[CTkBaseClass]

    def __init__(
        self,
        master: CTkBaseClass | None = None,
        orient: str = "horizontal",
    ) -> None:
        super().__init__(master, "frame")
        self.orient = orient
        self.panes = []

    def add(self, child: CTkBaseClass, weight: int = 1) -> None:
        self.panes.append(child)
        child.layout_kind = "pack"
        child.pack_side = "left" if self.orient == "horizontal" else "top"
        child.pack_fill = "both"
        child.pack_expand = weight > 0
        child.pack_weight = weight if weight > 0 else 0

    def remove(self, child: CTkBaseClass) -> None:
        self.panes = [p for p in self.panes if id(p) != id(child)]
        child.layout_kind = ""

    def insert(self, pos: int, child: CTkBaseClass, weight: int = 1) -> None:
        self.panes = [p for p in self.panes if id(p) != id(child)]
        idx: int = max(0, min(pos, len(self.panes)))
        self.panes.insert(idx, child)
        child.layout_kind = "pack"
        child.pack_side = "left" if self.orient == "horizontal" else "top"
        child.pack_fill = "both"
        child.pack_expand = weight > 0
        child.pack_weight = weight if weight > 0 else 0


class Menubutton(CTkBaseClass):  # type: ignore[misc]
    """Button opening an attached menu."""

    text: str
    menu: CTkBaseClass | None

    def __init__(
        self,
        master: CTkBaseClass | None = None,
        text: str = "",
        width: int = 0,
        image: PhotoImage | None = None,
        compound: str = "",
    ) -> None:
        super().__init__(master, "button")
        self.text = text
        self.req_w = width
        self.image = image
        self.compound = compound
        self.menu = None


class Progressbar(CTkBaseClass):  # type: ignore[misc]
    """Progress indicator widget."""

    value: float
    maximum: float

    def __init__(
        self,
        master: CTkBaseClass | None = None,
        maximum: float = 100.0,
        value: float = 0.0,
        style: str = "",
        orient: str = "horizontal",
        mode: str = "determinate",
        length: int = 0,
    ) -> None:
        super().__init__(master, "progressbar")
        _st: str = style
        _or: str = orient
        self.pb_mode = mode
        self.pb_running = False
        self.maximum = maximum
        self.value = value
        self.num_min = 0.0
        self.num_max = maximum if maximum > 0.0 else 100.0
        self.num_val = value
        self.corner_radius = 4
        self.req_h = 10
        self.req_w = length if length > 40 else 160
        self.fg_color = ("#CBD5E1", "#1E293B")
        self.selected_color = ("#2563EB", "#3B82F6")

    def start(self, interval: int = 50) -> None:
        _iv: int = interval
        self.pb_running = True

    def stop(self) -> None:
        self.pb_running = False
        self.value = 0.0
        self.num_val = 0.0

    def __setitem__(self, key: str, val: float) -> None:
        if key == "maximum":
            self.maximum = val
            self.num_max = val if val > 0.0 else 100.0
        elif key == "value":
            self.value = val
            self.num_val = val

    def __getitem__(self, key: str) -> float:
        if key == "maximum":
            return self.maximum
        return self.value


__all__ = [
    "Button",
    "Checkbutton",
    "Combobox",
    "Entry",
    "Frame",
    "Label",
    "LabelFrame",
    "Labelframe",
    "Menubutton",
    "Notebook",
    "Panedwindow",
    "Progressbar",
    "Radiobutton",
    "Scale",
    "Scrollbar",
    "Separator",
    "Spinbox",
    "Style",
    "Treeview",
]
