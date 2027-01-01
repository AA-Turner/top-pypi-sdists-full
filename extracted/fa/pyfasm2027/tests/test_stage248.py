"""Stage 248 tests: full xlsx_vievers + docx_viewer PE64 milestone features."""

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
def test_stage248_batched_compat_win64_e2e(tmp_path: Path) -> None:
    out_file = (tmp_path / "enc_out.txt").as_posix()
    src = f"""
import argparse
import json
import re
import struct
import tkinter as tk
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Callable, Dict, Tuple

import ttkbootstrap as tb
from openpyxl import Workbook
from openpyxl.styles import Font
from PIL import Image, ImageDraw, ImageFont, ImageTk

_photo_cache: Dict[Tuple[str, int], ImageTk.PhotoImage] = {{}}
_CELL_PAT = re.compile(r"([A-Z]+)(\\d+)")


def dedup_rows(rows: list[list[str]], cols: list[int]) -> int:
    seen = set()
    kept: list[list[str]] = []
    for row in rows:
        key = tuple(row[c] if c < len(row) else "" for c in cols)
        if key not in seen:
            seen.add(key)
            kept.append(row)
    return len(kept)


def shift_refs(expr: str, delta: int) -> str:
    def repl(m: re.Match) -> str:
        return m.group(1) + str(int(m.group(2)) + delta)

    return _CELL_PAT.sub(repl, expr)


def parse_cli(argv: list[str]) -> str:
    parser = argparse.ArgumentParser(prog="demo")
    parser.add_argument("-v", "--version", action="version", version="%(prog)s 1.0")
    parser.add_argument("file", nargs="?", default=None, help="input file")
    parser.add_argument("--flag", action="store_true", help="enable flag")
    parser.add_argument("--pair", nargs=2, metavar=("IN", "OUT"), help="two files")
    args = parser.parse_args(argv)
    a, b = args.pair
    return f"{{args.file}}|{{args.flag}}|{{a}}|{{b}}"


def get_cached_icon(name: str, size: int, master: tk.Misc | None) -> str:
    root = master.winfo_toplevel() if master else None
    rid = id(root) if root is not None else 0
    key = (name, size, rid)
    if key in _photo_cache:
        ph = _photo_cache[key]
        t_tk = root.tk if root else ph.tk
        return t_tk.call("image", "type", ph.name)
    img = Image.new("RGBA", (size, size), "#112233")
    d = ImageDraw.Draw(img)
    d.text = getattr(d, "text", None)
    fnt = ImageFont.load_default()
    bb = d.textbbox((1, 2), "AB", font=fnt)
    d.text((1, 2), "AB", fill="#ffffff", font=fnt)
    ph2 = ImageTk.PhotoImage(img, master=root)
    _photo_cache[key] = ph2
    return f"{{bb[2] > bb[0]}}|{{ph2.width}}"


def check_xml_and_json(elem: ET.Element | str) -> str:
    node: ET.Element = ET.fromstring(elem) if isinstance(elem, str) else elem
    if isinstance(elem, str):
        elem = ET.fromstring(elem)
    tags = [c.tag for c in node]
    txt = "".join(elem.itertext())
    spec = json.loads('{{"items": [{{"k": "v"}}], "meta": {{"n": 7}}}}')
    items = spec.get("items", [])
    miss = spec.get("missing", [])
    meta = spec.get("meta", {{}})
    d_any: Any = {{"x": 1}}
    d_copy: dict[str, Any] = dict(d_any)
    dump_s = json.dumps({{"n": 1}}, ensure_ascii=False, indent=2, default=str)
    return (
        f"{{','.join(tags)}}|{{txt}}|{{len(items)}}|{{len(miss)}}|"
        f"{{len(meta)}}|{{len(d_copy)}}|{{'1' in dump_s}}"
    )


def take_bool(flag: bool) -> int:
    return 1 if flag else 0


class DemoWin(tb.Window):
    picked: str

    def __init__(self) -> None:
        super().__init__(themename="darkly", title="Stage248")
        self.picked = ""
        self.iconbitmap(default="app.ico")
        self.iconphoto(True, None)
        self.style.theme_use("litera")
        self.btn = self._create_icon_btn("go", command=lambda: self._on_pick("ok"))
        self.pw = tb.Panedwindow(self, orient=tk.HORIZONTAL)
        self.f1 = tb.Frame(self.pw)
        self.pw.add(self.f1, weight=1)
        self.pw.remove(self.f1)
        self.pw.insert(0, self.f1, weight=2)
        self.txt = tk.Text(self)

        def _on_rel(event=None):
            self.txt.unbind("<ButtonRelease-1>")

        self.txt.bind("<ButtonRelease-1>", _on_rel, add="+")
        self.lift()

    def _create_icon_btn(self, label: str, command: Callable) -> tb.Button:
        return tb.Button(self, text=label, command=command)

    def _on_pick(self, val: str) -> None:
        self.picked = val

    def trigger_missing(self) -> str:
        out = ""
        try:
            self.on_nonexistent_cb("x")
        except AttributeError:
            out += "AE"
        try:
            _ = UnimportedClass("x")
        except Exception:
            out += "|NE"
        return out


def main() -> None:
    print("DEDUP", dedup_rows([["a", "1"], ["b", "2"], ["a", "1"]], [0, 1]))
    print("PATSUB", shift_refs("=A1+B10", 5))
    print("CLI", parse_cli(["doc.xlsx", "--flag", "--pair", "in.xlsx", "out.csv"]))

    win = DemoWin()
    win._dispatch_cb(win.btn.cb_id, win.btn.cb_arg)
    print(
        "GUI",
        win.picked,
        win.style.theme_use(),
        len(win.pw.panes),
        win.txt.compare("1.2", "<", "2.0"),
        win.txt.compare("2.0", "<=", "1.5"),
        win.trigger_missing(),
    )
    print("ICON", get_cached_icon("ok", 16, win), get_cached_icon("ok", 16, win))
    print("XMLJSON", check_xml_and_json("<r><a>hi</a><b>!</b></r>"))

    # float.is_integer(), set comparisons, struct.pack Ns, open(encoding=var), openpyxl
    inf_v = 1e308 * 10.0
    nan_v = inf_v - inf_v
    print(
        "FLOAT",
        (3.0).is_integer(),
        (3.5).is_integer(),
        (-0.0).is_integer(),
        (1e20).is_integer(),
        inf_v.is_integer(),
        (-inf_v).is_integer(),
        nan_v.is_integer(),
    )
    s1: set[str] = {{"a", "b"}}
    s2: set[str] = {{"a", "b", "c"}}
    s3: set[str] = {{"b", "a"}}
    print("SETCMP", s1 <= s2, s1 < s2, s1 == s3, s1 != s2, s2 >= s1, s2 > s1, s2 <= s1)

    packed = struct.pack("<4sI", b"XLSS", 42)
    print("STRUCT", len(packed), packed[0], packed[3], packed[4])

    enc = "utf-8"
    with open(r"{out_file}", "w", encoding=enc) as fp:
        fp.write("ok")
    uri_ok = Path(r"{out_file}").as_uri().startswith("file:///")
    print("URI", uri_ok, take_bool(3 & 1), take_bool(2 & 1))

    wb = Workbook()
    ws = wb.active
    ws.merged_cells.add("A1:B2")
    c = ws.cell(1, 1, "hi")
    c.font = Font(bold=True, color="FF112233")
    rows_iter = ws.iter_rows(values_only=False)
    r0 = ws.merged_cells.ranges[0]
    print("XLSX", str(r0), r0.min_row, c.font.color.rgb, len(rows_iter))
    print("MODHAS", hasattr(tb, "Window"), hasattr(tb, "__nonexistent_ver__"))

    # list[str] -> list[Any] widening + list[Any] -> list[dict[str, Any]] narrowing
    row_v: list[Any] = [1, "x"]
    for row_v in [["p", "q"]]:
        pass
    print("WIDEN", len(row_v))


if __name__ == "__main__":
    main()
"""
    lines = _run_win64(tmp_path, "s248_e2e", src, compat=True)
    assert lines == [
        "DEDUP 2",
        "PATSUB =A6+B15",
        "CLI doc.xlsx|True|in.xlsx|out.csv",
        "GUI ok litera 1 True False AE|NE",
        "ICON True|16 photo",
        "XMLJSON a,b|hi!|1|0|1|1|True",
        "FLOAT True False True True False False False",
        "SETCMP True True True True True True False",
        "STRUCT 8 88 83 42",
        "URI True 1 0",
        "XLSX A1:B2 1 FF112233 1",
        "MODHAS True False",
        "WIDEN 2",
    ]


def test_stage248_strict_mode_soundness() -> None:
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            "def f(b: bool) -> int:\n    return 1 if b else 0\n\n"
            "def main() -> None:\n    print(f(1))\n",
            filename="s248_strict_int_bool.py",
            target="win64",
            opt_level=2,
            sdk_path=SDK_DIR,
            compat=False,
        )
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            "def main() -> None:\n    s: set[list[str]] = set()\n    print(len(s))\n",
            filename="s248_strict_set_list.py",
            target="win64",
            opt_level=2,
            sdk_path=SDK_DIR,
            compat=False,
        )
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            'def main() -> None:\n    enc: str = "utf-8"\n'
            '    with open("x.txt", "w", encoding=enc) as f:\n        f.write("a")\n',
            filename="s248_strict_open_enc.py",
            target="win64",
            opt_level=2,
            sdk_path=SDK_DIR,
            compat=False,
        )
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            "def main() -> None:\n    _ = MissingCtor(1)\n",
            filename="s248_strict_name_err.py",
            target="win64",
            opt_level=2,
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage248_linux64_cross_compile() -> None:
    src = """
import argparse
import json
import re
import struct
import xml.etree.ElementTree as ET
from typing import Any

_PAT = re.compile(r"([a-z]+)(\\d+)")


def main() -> None:
    seen = set()
    cols = [0, 1]
    for r in [["a", "1"], ["a", "1"], ["b", "2"]]:
        k = tuple(r[c] for c in cols)
        if k not in seen:
            seen.add(k)
    def up(m: re.Match) -> str:
        return m.group(1).upper() + m.group(2)
    s = _PAT.sub(up, "x1 y2")
    p = argparse.ArgumentParser(prog="t")
    p.add_argument("--ok", action="store_true", help="ok")
    p.add_argument("--pair", nargs=2, metavar=("A", "B"))
    ns = p.parse_args(["--ok", "--pair", "p1", "p2"])
    a, b = ns.pair
    node: ET.Element = ET.fromstring("<r><x>1</x></r>")
    tags = [c.tag for c in node]
    el: ET.Element | str = "<r><x>1</x></r>"
    if isinstance(el, str):
        el = ET.fromstring(el)
    txt_el = "".join(el.itertext())
    jv = json.loads('{"arr": [1, 2]}')
    arr = jv.get("arr", [])
    bs = struct.pack("<4sI", b"TEST", 7)
    s1: set[str] = {"a"}
    s2: set[str] = {"a", "b"}
    print(
        len(seen),
        s,
        ns.ok,
        a,
        b,
        len(tags),
        txt_el,
        len(arr),
        len(bs),
        (2.0).is_integer(),
        s1 < s2,
    )
"""
    _, emit_res = compile_to_asm(
        src,
        filename="s248_linux64.py",
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "format ELF64 executable 3" in emit_res.asm
    assert "_rt_dict_new" in emit_res.asm
