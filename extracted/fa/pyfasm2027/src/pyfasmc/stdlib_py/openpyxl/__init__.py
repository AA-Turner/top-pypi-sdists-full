"""Pure-FASM compiled `openpyxl` package (OOXML .xlsx over zipfile + ElementTree)."""

from __future__ import annotations

import xml.etree.ElementTree as ET
import zipfile

from . import styles as styles
from . import utils as utils
from . import worksheet as worksheet
from .styles import Alignment, Font, PatternFill
from .utils import column_index_from_string, coordinate_to_tuple, get_column_letter
from .worksheet.worksheet import Cell, Worksheet, _is_number_str, _xml_escape

_SS_NS: str = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
_R_NS: str = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

_BUILTIN_NUM_FMTS: dict[int, str] = {
    0: "General",
    1: "0",
    2: "0.00",
    3: "#,##0",
    4: "#,##0.00",
    9: "0%",
    10: "0.00%",
    11: "0.00E+00",
    12: "# ?/?",
    13: "# ??/??",
    14: "mm-dd-yy",
    15: "d-mmm-yy",
    16: "d-mmm",
    17: "mmm-yy",
    18: "h:mm AM/PM",
    19: "h:mm:ss AM/PM",
    20: "h:mm",
    21: "h:mm:ss",
    22: "m/d/yy h:mm",
    37: "#,##0 ;(#,##0)",
    38: "#,##0 ;[Red](#,##0)",
    39: "#,##0.00;(#,##0.00)",
    40: "#,##0.00;[Red](#,##0.00)",
    45: "mm:ss",
    46: "[h]:mm:ss",
    47: "mmss.0",
    48: "##0.0E+0",
    49: "@",
}


class Workbook:
    sheetnames: list[str]
    _sheets: dict[str, Worksheet]
    active: Worksheet

    def __init__(self) -> None:
        first: Worksheet = Worksheet("Sheet")
        self.sheetnames = ["Sheet"]
        self._sheets = {"Sheet": first}
        self.active = first

    def create_sheet(self, title: str = "") -> Worksheet:
        name: str = title if title != "" else "Sheet" + str(len(self.sheetnames) + 1)
        ws: Worksheet = Worksheet(name)
        self.sheetnames.append(name)
        self._sheets[name] = ws
        if len(self.sheetnames) == 1:
            self.active = ws
        return ws

    def remove(self, worksheet: Worksheet) -> None:
        target: str = worksheet.title
        new_names: list[str] = []
        i: int = 0
        while i < len(self.sheetnames):
            nm: str = self.sheetnames[i]
            if nm != target:
                new_names.append(nm)
            i += 1
        self.sheetnames = new_names
        if target in self._sheets:
            del self._sheets[target]
        if self.active.title == target and len(self.sheetnames) > 0:
            self.active = self._sheets[self.sheetnames[0]]

    def __getitem__(self, name: str) -> Worksheet:
        return self._sheets[name]

    def __delitem__(self, name: str) -> None:
        if name in self._sheets:
            self.remove(self._sheets[name])

    def close(self) -> None:
        return

    def save(self, filename: str) -> None:
        n: int = len(self.sheetnames)
        ct_parts: list[str] = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
            '<Default Extension="rels" '
            'ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
            '<Default Extension="xml" ContentType="application/xml"/>',
            '<Override PartName="/xl/workbook.xml" ContentType='
            '"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
        ]
        wb_sheets: list[str] = []
        rels_items: list[str] = []
        i: int = 0
        while i < n:
            idx: int = i + 1
            s_name: str = _xml_escape(self.sheetnames[i])
            ct_parts.append(
                f'<Override PartName="/xl/worksheets/sheet{idx}.xml" ContentType='
                '"application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            )
            wb_sheets.append(
                f'<sheet name="{s_name}" sheetId="{idx}" r:id="rId{idx}"/>'
            )
            rels_items.append(
                f'<Relationship Id="rId{idx}" Type='
                '"http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet"'
                f' Target="worksheets/sheet{idx}.xml"/>'
            )
            i += 1
        ct_parts.append("</Types>")
        wb_xml: str = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            f'<workbook xmlns="{_SS_NS}" xmlns:r="{_R_NS}"><sheets>'
            + "".join(wb_sheets)
            + "</sheets></workbook>"
        )
        rels_xml: str = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            + "".join(rels_items)
            + "</Relationships>"
        )
        root_rels: str = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type='
            '"http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument"'
            ' Target="xl/workbook.xml"/></Relationships>'
        )
        with zipfile.ZipFile(filename, "w") as zf:
            zf.writestr("[Content_Types].xml", "".join(ct_parts))
            zf.writestr("_rels/.rels", root_rels)
            zf.writestr("xl/workbook.xml", wb_xml)
            zf.writestr("xl/_rels/workbook.xml.rels", rels_xml)
            j: int = 0
            while j < n:
                ws_obj: Worksheet = self._sheets[self.sheetnames[j]]
                zf.writestr(f"xl/worksheets/sheet{j + 1}.xml", ws_obj.to_xml())
                j += 1


def _strip_ns(tag: str) -> str:
    if tag.startswith("{"):
        b: int = tag.find("}")
        if b > 0:
            return tag[b + 1 :]
    return tag


def _norm_sheet_path(target: str) -> str:
    t: str = target.replace("\\", "/")
    while t.startswith("/"):
        t = t[1:]
    if t.startswith("xl/"):
        return t
    return "xl/" + t


def _load_shared_strings(zf: zipfile.ZipFile) -> list[str]:
    out: list[str] = []
    if "xl/sharedStrings.xml" not in zf.namelist():
        return out
    ss_xml: str = zf.read("xl/sharedStrings.xml").decode()
    root: ET.Element = ET.fromstring(ss_xml)
    for si in root.children:  # type: ignore[attr-defined]
        if _strip_ns(si.tag) == "si":
            parts: list[str] = []
            for ch in si.iter(f"{{{_SS_NS}}}t"):
                parts.append(ch.text)
            if len(parts) == 0:
                for ch2 in si.iter("t"):
                    parts.append(ch2.text)
            out.append("".join(parts))
    return out


def _find_child_by_local(el: ET.Element, local_name: str) -> ET.Element | None:
    for ch in el.children:  # type: ignore[attr-defined]
        if _strip_ns(ch.tag) == local_name:
            return ch  # type: ignore[no-any-return]
    return None


class _StyleTable:
    """Parsed OOXML `xl/styles.xml` lookup tables."""

    num_fmts: dict[int, str]
    fonts: list[Font]
    fills: list[PatternFill]
    xf_nf: list[str]
    xf_font: list[int]
    xf_fill: list[int]
    xf_align: list[Alignment]

    def __init__(self) -> None:
        self.num_fmts = dict(_BUILTIN_NUM_FMTS)
        self.fonts = []
        self.fills = []
        self.xf_nf = []
        self.xf_font = []
        self.xf_fill = []
        self.xf_align = []


def _parse_int_attr(raw: str, default: int = 0) -> int:
    if raw == "":
        return default
    i: int = 0
    if raw[0] == "-" or raw[0] == "+":
        i = 1
    if i >= len(raw):
        return default
    while i < len(raw):
        code: int = ord(raw[i])
        if code < 48 or code > 57:
            return default
        i += 1
    return int(raw)


def _parse_bool_el(el: ET.Element | None) -> bool:
    if el is None:
        return False
    v: str = el.get("val", "")
    if v == "":
        return True
    return v not in ("0", "false", "FALSE", "none")


def _parse_styles(zf: zipfile.ZipFile) -> _StyleTable:
    st: _StyleTable = _StyleTable()
    if "xl/styles.xml" not in zf.namelist():
        return st
    root: ET.Element = ET.fromstring(zf.read("xl/styles.xml").decode())

    nf_root: ET.Element | None = _find_child_by_local(root, "numFmts")
    if nf_root is not None:
        for nf_el in nf_root.children:  # type: ignore[attr-defined]
            if _strip_ns(nf_el.tag) == "numFmt":
                nf_id: int = _parse_int_attr(nf_el.get("numFmtId", ""), -1)
                nf_code: str = nf_el.get("formatCode", "")
                if nf_id >= 0 and nf_code != "":
                    st.num_fmts[nf_id] = nf_code

    fonts_root: ET.Element | None = _find_child_by_local(root, "fonts")
    if fonts_root is not None:
        for f_el in fonts_root.children:  # type: ignore[attr-defined]
            if _strip_ns(f_el.tag) != "font":
                continue
            name_el: ET.Element | None = _find_child_by_local(f_el, "name")
            sz_el: ET.Element | None = _find_child_by_local(f_el, "sz")
            b_el: ET.Element | None = _find_child_by_local(f_el, "b")
            i_el: ET.Element | None = _find_child_by_local(f_el, "i")
            u_el: ET.Element | None = _find_child_by_local(f_el, "u")
            stk_el: ET.Element | None = _find_child_by_local(f_el, "strike")
            col_el: ET.Element | None = _find_child_by_local(f_el, "color")
            fname: str = name_el.get("val", "Calibri") if name_el is not None else "Calibri"
            fsz_raw: str = sz_el.get("val", "") if sz_el is not None else ""
            fsz: float = float(fsz_raw) if _is_number_str(fsz_raw) else 11.0
            f_bold: bool = _parse_bool_el(b_el)
            f_ital: bool = _parse_bool_el(i_el)
            f_ul: str = ""
            if u_el is not None and _parse_bool_el(u_el):
                uv: str = u_el.get("val", "")
                f_ul = uv if uv != "" else "single"
            f_stk: bool = _parse_bool_el(stk_el)
            f_rgb: str = "FF000000"
            if col_el is not None:
                c_rgb: str = col_el.get("rgb", "")
                if len(c_rgb) >= 6:
                    f_rgb = c_rgb
            st.fonts.append(Font(fname, fsz, f_bold, f_ital, f_ul, f_stk, f_rgb))

    fills_root: ET.Element | None = _find_child_by_local(root, "fills")
    if fills_root is not None:
        for fl_el in fills_root.children:  # type: ignore[attr-defined]
            if _strip_ns(fl_el.tag) != "fill":
                continue
            pf_el: ET.Element | None = _find_child_by_local(fl_el, "patternFill")
            if pf_el is None:
                st.fills.append(PatternFill())
                continue
            ptype: str = pf_el.get("patternType", "")
            if ptype != "solid":
                st.fills.append(PatternFill())
                continue
            fg_el: ET.Element | None = _find_child_by_local(pf_el, "fgColor")
            fg_rgb: str = fg_el.get("rgb", "") if fg_el is not None else ""
            if len(fg_rgb) >= 6:
                st.fills.append(PatternFill("solid", fg_rgb, "FFFFFFFF", fg_rgb))
            else:
                st.fills.append(PatternFill())

    xfs_root: ET.Element | None = _find_child_by_local(root, "cellXfs")
    if xfs_root is not None:
        for xf_el in xfs_root.children:  # type: ignore[attr-defined]
            if _strip_ns(xf_el.tag) != "xf":
                continue
            nf_idx: int = _parse_int_attr(xf_el.get("numFmtId", ""), 0)
            fn_idx: int = _parse_int_attr(xf_el.get("fontId", ""), 0)
            fl_idx: int = _parse_int_attr(xf_el.get("fillId", ""), 0)
            nf_str: str = st.num_fmts.get(nf_idx, "General")
            al_el: ET.Element | None = _find_child_by_local(xf_el, "alignment")
            h_al: str = "general"
            v_al: str = "bottom"
            wt_al: bool = False
            ind_al: int = 0
            if al_el is not None:
                ha_raw: str = al_el.get("horizontal", "")
                if ha_raw != "":
                    h_al = ha_raw
                va_raw: str = al_el.get("vertical", "")
                if va_raw != "":
                    v_al = va_raw
                wt_raw: str = al_el.get("wrapText", "")
                if wt_raw == "1" or wt_raw == "true" or wt_raw == "TRUE":
                    wt_al = True
                ind_al = _parse_int_attr(al_el.get("indent", ""), 0)
            st.xf_nf.append(nf_str)
            st.xf_font.append(fn_idx)
            st.xf_fill.append(fl_idx)
            st.xf_align.append(Alignment(h_al, v_al, wt_al, ind_al))
    return st


def _populate_sheet(
    ws: Worksheet,
    xml_text: str,
    shared: list[str],
    data_only: bool,
    style_tbl: _StyleTable,
) -> None:
    root: ET.Element = ET.fromstring(xml_text)

    cols_el: ET.Element | None = _find_child_by_local(root, "cols")
    if cols_el is not None:
        for col_el in cols_el.children:  # type: ignore[attr-defined]
            if _strip_ns(col_el.tag) != "col":
                continue
            w_raw: str = col_el.get("width", "")
            if not _is_number_str(w_raw):
                continue
            w_val: float = float(w_raw)
            c_min: int = _parse_int_attr(col_el.get("min", ""), 0)
            c_max: int = _parse_int_attr(col_el.get("max", ""), c_min)
            if c_min < 1:
                continue
            if c_max < c_min:
                c_max = c_min
            if c_max > c_min + 256:
                c_max = c_min + 256
            ci_c: int = c_min
            while ci_c <= c_max:
                ws.column_dimensions[get_column_letter(ci_c)].width = w_val
                ci_c += 1

    sd: ET.Element | None = _find_child_by_local(root, "sheetData")
    if sd is not None:
        n_xfs: int = len(style_tbl.xf_nf)
        n_fonts: int = len(style_tbl.fonts)
        n_fills: int = len(style_tbl.fills)
        for row_el in sd.children:  # type: ignore[attr-defined]
            if _strip_ns(row_el.tag) != "row":
                continue
            for c_el in row_el.children:
                if _strip_ns(c_el.tag) != "c":
                    continue
                ref: str = c_el.get("r", "")
                if ref == "":
                    continue
                rc: tuple[int, int] = coordinate_to_tuple(ref)
                t_attr: str = c_el.get("t", "")
                val: str = ""
                dt: str = "s"
                if t_attr == "s":
                    v_el: ET.Element | None = _find_child_by_local(c_el, "v")
                    if v_el is not None and v_el.text is not None and v_el.text != "":
                        idx: int = _parse_int_attr(v_el.text, -1)
                        if 0 <= idx < len(shared):
                            val = shared[idx]
                elif t_attr == "inlineStr":
                    is_el: ET.Element | None = _find_child_by_local(c_el, "is")
                    if is_el is not None:
                        val = "".join(is_el.itertext())
                else:
                    f_el: ET.Element | None = _find_child_by_local(c_el, "f")
                    v_el2: ET.Element | None = _find_child_by_local(c_el, "v")
                    if (
                        (not data_only)
                        and f_el is not None
                        and f_el.text is not None
                        and f_el.text != ""
                    ):
                        val = "=" + f_el.text
                        dt = "f"
                    elif v_el2 is not None and v_el2.text is not None:
                        val = v_el2.text
                        dt = "n" if _is_number_str(val) else "s"
                c_obj: Cell = ws.cell(rc[0], rc[1])
                c_obj.value = val
                c_obj.data_type = dt
                s_idx: int = _parse_int_attr(c_el.get("s", ""), -1)
                if 0 <= s_idx < n_xfs:
                    c_obj.number_format = style_tbl.xf_nf[s_idx]
                    fn_i: int = style_tbl.xf_font[s_idx]
                    if 0 <= fn_i < n_fonts:
                        c_obj.font = style_tbl.fonts[fn_i]
                    fl_i: int = style_tbl.xf_fill[s_idx]
                    if 0 <= fl_i < n_fills:
                        c_obj.fill = style_tbl.fills[fl_i]
                    c_obj.alignment = style_tbl.xf_align[s_idx]

    mc_el: ET.Element | None = _find_child_by_local(root, "mergeCells")
    if mc_el is not None:
        for m_el in mc_el.children:  # type: ignore[attr-defined]
            if _strip_ns(m_el.tag) == "mergeCell":
                m_ref: str = m_el.get("ref", "")
                if m_ref != "":
                    ws.merged_cells.add(m_ref)


def load_workbook(filename: str, data_only: bool = False) -> Workbook:
    wb: Workbook = Workbook()
    wb.sheetnames = []
    wb._sheets = {}
    with zipfile.ZipFile(filename, "r") as zf:
        rels: dict[str, str] = {}
        if "xl/_rels/workbook.xml.rels" in zf.namelist():
            rels_root: ET.Element = ET.fromstring(
                zf.read("xl/_rels/workbook.xml.rels").decode()
            )
            for rel in rels_root.children:  # type: ignore[attr-defined]
                if _strip_ns(rel.tag) == "Relationship":
                    rid: str = rel.get("Id", "")
                    tgt: str = rel.get("Target", "")
                    if rid != "" and tgt != "":
                        rels[rid] = _norm_sheet_path(tgt)
        shared: list[str] = _load_shared_strings(zf)
        style_tbl: _StyleTable = _parse_styles(zf)
        wb_root: ET.Element = ET.fromstring(zf.read("xl/workbook.xml").decode())
        sheets_el: ET.Element | None = _find_child_by_local(wb_root, "sheets")
        names_set: list[str] = zf.namelist()
        if sheets_el is not None:
            for sh in sheets_el.children:  # type: ignore[attr-defined]
                if _strip_ns(sh.tag) != "sheet":
                    continue
                s_name: str = sh.get("name", "Sheet")
                rid_val: str = sh.get(f"{{{_R_NS}}}id", "")
                if rid_val == "":
                    rid_val = sh.get("id", "")
                s_path: str = rels.get(rid_val, "")
                ws: Worksheet = wb.create_sheet(s_name)
                if s_path != "" and s_path in names_set:
                    _populate_sheet(
                        ws, zf.read(s_path).decode(), shared, data_only, style_tbl
                    )
    if len(wb.sheetnames) > 0:
        wb.active = wb._sheets[wb.sheetnames[0]]
    return wb


__all__ = [
    "Cell",
    "Workbook",
    "Worksheet",
    "column_index_from_string",
    "coordinate_to_tuple",
    "get_column_letter",
    "load_workbook",
    "utils",
]
