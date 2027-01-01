"""Stage 246 tests: batched compat & stdlib upgrades for docx_viewer and xlsx_vievers."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import CompileTypeError, UnsupportedFeatureError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _run_win64(tmp_path: Path, name: str, src: str, *, compat: bool = True) -> list[str]:
    py_path = tmp_path / f"{name}.py"
    exe_path = tmp_path / f"{name}.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        exe_path,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=compat,
    )
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, f"stderr:\n{proc.stderr}\nstdout:\n{proc.stdout}"
    return proc.stdout.strip().splitlines()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage246_batched_compat_win64_e2e(tmp_path: Path) -> None:
    csv_out = (tmp_path / "out.csv").as_posix()
    src = f"""
import csv
import tkinter as tk
from dataclasses import dataclass, field
from tkinter import ttk
from typing import Any, Callable

import openpyxl
import xlrd
from openpyxl.styles import Alignment, Font, PatternFill


@dataclass
class SheetBox:
    name: str = "S1"
    rows: list[list[Any]] = field(default_factory=list)
    styles: dict[tuple[int, int], str] = field(default_factory=dict)


class PureStore:
    items: dict[str, int]

    def __init__(self) -> None:
        self.items = {{"a": 1}}

    def keep(self, x: int, y: int) -> int:
        return x + y


def add_pair(a: int, b: int = 10) -> int:
    return a + b


class ChildBtn(tk.Frame):
    def __init__(
        self,
        parent: tk.Widget,
        on_hit: Callable[[int, int], None] | None = None,
    ) -> None:
        super().__init__(parent)
        self.on_hit = on_hit
        self.menu = tk.Menu(self, tearoff=0)
        self.menu.add_command(
            label="Run",
            command=lambda: self.on_hit(2, 3) if self.on_hit else None,
        )

    def fire(self, r: int | None = None, c: int | None = None) -> tuple[int, int]:
        if r is None or c is None:
            r, c = (7, 8)
        if self.on_hit:
            self.on_hit(r, c)
        return (r, c)


class HostApp(tk.Frame):
    def __init__(self, root: tk.Tk) -> None:
        super().__init__(root)
        self.hits: list[int] = []
        lbl = tk.Label(self, text="hi")
        frm = tk.Frame(self)
        txt = tk.Text(
            self,
            borderwidth=0,
            undo=True,
            maxundo=-1,
            autoseparators=True,
            yscrollcommand=self._on_scroll,
        )
        txt.window_create(tk.END, window=frm)
        txt.pack(fill=tk.BOTH, before=lbl)
        for w in (self, frm, lbl):
            w.bind("<Button-1>", lambda e: self._on_ev(e))

        def _rec(a: int, b: int) -> None:
            self.hits.append(a * 10 + b)

        self.child = ChildBtn(self, on_hit=_rec)

    def _on_scroll(self, a: str, b: str) -> None:
        _x = a + b

    def _on_ev(self, ev: tk.Event) -> int:
        hit = ev.widget.winfo_containing(ev.x_root, ev.y_root)
        return 0 if hit is None else 1


def main() -> None:
    root = tk.Tk()
    app = HostApp(root)
    ev = tk.Event()
    print("ev", app._on_ev(ev), app._root().winfo_rootx())
    rc1 = app.child.fire()
    rc2 = app.child.fire(1, 2)
    print("cb", rc1[0], rc1[1], rc2[0], rc2[1], app.hits[0], app.hits[1])

    # Set/list truthy `or`, min/max on set[tuple[int, int]] & dict
    s_empty: set[tuple[int, int]] = set()
    s_non: set[tuple[int, int]] = {{(2, 5), (1, 9), (1, 3)}}
    picked = s_empty or s_non
    m_pt = min(picked)
    M_pt = max(picked)
    print("set", m_pt[0], m_pt[1], M_pt[0], M_pt[1])

    # try-block empty containers + dataclass & .append() backprop + openpyxl + del wb[k]
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Main"
    ws2 = wb.create_sheet("DropMe")
    _ = ws2
    ws.column_dimensions["B"].width = 18.0
    ws.merged_cells.add("A1:B2")
    ws.sheet_properties.tabColor = "FF00AA"
    c1 = ws.cell(1, 1, "hello")
    c1.number_format = "0.00"
    c1.font = Font(bold=True)
    c1.fill = PatternFill("solid", "FF112233")
    c1.alignment = Alignment(horizontal="center")
    ws.cell(2, 1, "row2")
    ws.delete_rows(2, 1)
    del wb["DropMe"]
    wb.close()

    try:
        rows = []
        styles = {{}}
        widths = {{}}
        for col_l, cd in ws.column_dimensions.items():
            if cd.width is not None:
                widths[col_l] = int(cd.width)
        for r_i, row in enumerate(ws.iter_rows(min_row=1, max_row=1, max_col=1)):
            row_vals = []
            for c_i, cell in enumerate(row):
                row_vals.append(cell.value)
                if (
                    ws.sheet_properties
                    and ws.sheet_properties.tabColor
                    and hasattr(ws.sheet_properties.tabColor, "rgb")
                ):
                    _rgb = ws.sheet_properties.tabColor.rgb
                styles[(r_i, c_i)] = cell.fill.start_color.rgb
            rows.append(row_vals)
        box = SheetBox(name="Main", rows=rows, styles=styles)
        st0 = box.styles[(0, 0)]
        print("xlsx", len(wb.sheetnames), ws.max_row, widths["B"], len(box.rows), st0)
    except Exception:
        print("xlsx_err")

    # xlrd.Cell.value dynamic ANY + csv.reader(list[str]) + csv.Writer.writerow(list[Any])
    x_num = xlrd.Cell(xlrd.XL_CELL_DATE, "45000", 45000.0)
    x_bool = xlrd.Cell(xlrd.XL_CELL_BOOLEAN, "1", 1.0)
    x_err = xlrd.Cell(xlrd.XL_CELL_ERROR, "#DIV/0!", 7.0)
    v_date = xlrd.xldate_as_datetime(x_num.value, 0).strftime("%Y-%m-%d")
    v_bool = bool(x_bool.value)
    v_err = xlrd.error_text_from_code.get(x_err.value, "?")
    ws.cell(1, 2, x_num.value)
    print("xlrd", v_date, v_bool, v_err, ws.cell(1, 2).value)

    demo = [["H", "V"], ["A", 42]]
    parsed = csv.reader(["a;b", "1;2"], delimiter=";")
    with open("{csv_out}", "w", encoding="utf-8") as cf:
        wr = csv.writer(cf)
        for dr in demo:
            wr.writerow(dr)
    print("csv", len(parsed), parsed[1][1], len(demo))

    # Treeview __setitem__ + heading(anchor=) + column(stretch=)
    tv = ttk.Treeview(root)
    tv["columns"] = ["c0", "c1"]
    tv.heading("c0", text="Col0", anchor="center")
    tv.column("c0", width=80, stretch=False)
    print("tv", len(tv.columns), tv.heading("c0"))

    # Nested tuple sorting (asc and desc)
    fmap: dict[tuple[int, int], str] = {{(1, 2): "b", (0, 5): "a", (1, 0): "c"}}
    asc = sorted(fmap.items())
    desc = sorted(fmap.items(), reverse=True)
    print("sort", asc[0][1], asc[1][1], asc[2][1], desc[0][1])

    # CPython-compatible runtime TypeError and AttributeError in --compat
    err_tags: list[str] = []
    try:
        add_pair(1, bogus=2)
    except TypeError:
        err_tags.append("kw_te")
    st = PureStore()
    try:
        st.keep(1)
    except TypeError:
        err_tags.append("arity_te")
    try:
        st.nonexistent(1, 2)
    except AttributeError:
        err_tags.append("attr_ae")
    print("errs", ",".join(err_tags))


if __name__ == "__main__":
    main()
"""
    out = _run_win64(tmp_path, "s246_e2e", src, compat=True)
    assert out == [
        "ev 0 0",
        "cb 7 8 1 2 78 12",
        "set 1 3 2 5",
        "xlsx 1 1 18 1 FF112233",
        "xlrd 2023-03-15 True #DIV/0! 45000.0",
        "csv 2 2 2",
        "tv 2 Col0",
        "sort a c b b",
        "errs kw_te,arity_te,attr_ae",
    ]
    assert Path(csv_out).read_text(encoding="utf-8").strip().splitlines() == ["H,V", "A,42"]


def test_stage246_strict_mode_soundness(tmp_path: Path) -> None:
    """Strict mode keeps rejecting compat-only relaxations while supporting sound features."""
    # 1. Sound strict features compile cleanly: Or-None tuple assign, __delitem__, nested sorted()
    sound_src = """
class Box:
    data: dict[str, int]

    def __init__(self) -> None:
        self.data = {"a": 1, "b": 2}

    def __delitem__(self, k: str) -> None:
        if k in self.data:
            self.data.pop(k)


def pick(r: int | None, c: int | None) -> tuple[int, int]:
    if r is None or c is None:
        r, c = (3, 4)
    return (r, c)


def main() -> None:
    b: Box = Box()
    del b["a"]
    p: tuple[int, int] = pick(None, 5)
    xs: list[tuple[tuple[int, int], str]] = [((1, 2), "x"), ((0, 1), "y")]
    ys: list[tuple[tuple[int, int], str]] = sorted(xs)
    print(len(b.data), p[0], p[1], ys[0][1])
"""
    _, emit_ok = compile_to_asm(
        sound_src, filename="s246_strict_ok.py", target="linux64", sdk_path=SDK_DIR, compat=False
    )
    assert "pyfn_main:" in emit_ok.asm

    # 2. Compat-only Event.widget rejected in strict mode
    with pytest.raises(CompileTypeError, match="has no field 'widget'"):
        compile_to_asm(
            "from _tk_event import Event\n"
            "def main() -> None:\n"
            "    e: Event = Event()\n"
            "    _w = e.widget\n",
            filename="s246_strict_ev.py",
            target="linux64",
            sdk_path=SDK_DIR,
            compat=False,
        )

    # 3. Compat-only min(set) rejected in strict mode
    with pytest.raises(CompileTypeError, match="expects a list"):
        compile_to_asm(
            "def main() -> None:\n"
            "    s: set[int] = {1, 2}\n"
            "    print(min(s))\n",
            filename="s246_strict_minset.py",
            target="linux64",
            sdk_path=SDK_DIR,
            compat=False,
        )

    # 4. Compat-only unexpected kwarg / missing arg / missing method rejected in strict mode
    with pytest.raises(CompileTypeError, match="unexpected keyword argument"):
        compile_to_asm(
            "def f(a: int) -> int:\n"
            "    return a\n"
            "def main() -> None:\n"
            "    print(f(1, bogus=2))\n",
            filename="s246_strict_kw.py",
            target="linux64",
            sdk_path=SDK_DIR,
            compat=False,
        )

    with pytest.raises(CompileTypeError, match="has no method 'missing'"):
        compile_to_asm(
            "class C:\n"
            "    x: int\n"
            "    def __init__(self) -> None:\n"
            "        self.x = 1\n"
            "def main() -> None:\n"
            "    c: C = C()\n"
            "    c.missing()\n",
            filename="s246_strict_meth.py",
            target="linux64",
            sdk_path=SDK_DIR,
            compat=False,
        )

    # 5. Heterogeneous subclass tuple loop rejected in strict mode
    with pytest.raises(UnsupportedFeatureError, match="heterogeneous tuple"):
        compile_to_asm(
            "class A:\n"
            "    x: int\n"
            "    def __init__(self) -> None:\n"
            "        self.x = 1\n"
            "class B(A):\n"
            "    pass\n"
            "def main() -> None:\n"
            "    a: A = A()\n"
            "    b: B = B()\n"
            "    for it in (a, b):\n"
            "        print(it.x)\n",
            filename="s246_strict_tup.py",
            target="linux64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage246_linux64_cross_compile() -> None:
    src = """
import csv
import openpyxl
import xlrd


class BoxData:
    v: int

    def __init__(self, v: int) -> None:
        self.v = v


def helper(a: int) -> int:
    return a + 1


def main() -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.column_dimensions["A"].width = 12.0
    ws.delete_rows(1, 1)
    wb.close()
    c = xlrd.Cell(xlrd.XL_CELL_DATE, "45000", 45000.0)
    _d = xlrd.xldate_as_datetime(c.value, 0).strftime("%Y-%m-%d")
    _rows = csv.reader(["x,y", "1,2"])
    s: set[tuple[int, int]] = {(2, 1), (1, 0)}
    p = min(s or {(0, 0)})
    fmap: dict[tuple[int, int], str] = {(1, 0): "b", (0, 2): "a"}
    ordered = sorted(fmap.items())
    b = BoxData(3)
    try:
        helper(1, bogus=2)
    except TypeError:
        pass
    try:
        b.no_such_method()
    except AttributeError:
        pass
    print(p[0], len(_rows), ordered[0][1])
"""
    _, emit_res = compile_to_asm(
        src, filename="s246_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=True
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
