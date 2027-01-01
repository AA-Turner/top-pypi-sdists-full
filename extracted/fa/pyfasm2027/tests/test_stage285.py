"""Stage 285 tests: non-constant `@dataclass` defaults & mixed `**kwargs`
unpacking (`--compat`), `tkinter.Frame(padx, pady)` inner padding, `CTkLabel`
`wraplength`, `Canvas.create_window` `fit_parent_w`, `Combobox` default contrast,
`CTkFont` `"Segoe UI" -> "Arial"` GDI fallback, strict-mode preservation, and
Linux64 ELF64 build.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file
from pyfasmc.errors import PyFasmcError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()
HAS_LINUX64_FASM = HAS_WIN64_FASM or (SDK_DIR / "bin" / "fasm").is_file()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage285_dataclass_nonconst_defaults_and_mixed_unpack_win64(tmp_path: Path) -> None:
    src = """
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_ROOT: Path = Path("/srv/ftp")
FULL_PERMS: str = "elradfmw"


@dataclass
class User:
    name: str
    perms: str = FULL_PERMS


@dataclass
class Config:
    host: str = "127.0.0.1"
    root: str = str(DEFAULT_ROOT)
    users: list[User] = field(default_factory=list)


def main() -> int:
    u0 = User("alice")
    print("U0", u0.name, u0.perms)
    u_raw = {"name": "bob"}
    u1 = User(**u_raw)
    print("U1", u1.name, u1.perms)
    c0 = Config()
    print("C0", c0.host, c0.root, len(c0.users))
    c_raw = {"host": "0.0.0.0"}
    c1 = Config(**c_raw, users=[u0, u1])
    print("C1", c1.host, c1.root, len(c1.users))
    return 0


main()
"""
    script = tmp_path / "s285_dc.py"
    script.write_text(src, encoding="utf-8")
    exe = tmp_path / "s285_dc.exe"
    build_file(
        script,
        exe,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=True,
    )
    proc = subprocess.run([str(exe)], capture_output=True, text=True, timeout=15, check=False)
    assert proc.returncode == 0, proc.stderr
    out = proc.stdout.strip().splitlines()
    assert "U0 alice elradfmw" in out
    assert "U1 bob elradfmw" in out
    assert "C0 127.0.0.1 /srv/ftp 0" in out
    assert "C1 0.0.0.0 /srv/ftp 2" in out


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage285_frame_inner_pad_wrap_and_font_fallback_win64(tmp_path: Path) -> None:
    src = """
import customtkinter as ctk
import tkinter as tk
from tkinter import ttk


def main() -> int:
    root = tk.Tk()
    # 1. Frame inner padding in pack and grid
    pf = tk.Frame(root, padx=20, pady=12)
    pf.abs_x = 10
    pf.abs_y = 20
    pf.abs_w = 200
    pf.abs_h = 100
    ch = tk.Frame(pf, width=40, height=30)
    ch.pack(side="left", anchor="n")
    ctk._measure_tree(pf)
    ctk._layout_children(pf)
    print("PACK_INSET", ch.abs_x, ch.abs_y, pf.meas_w, pf.meas_h)

    gf = tk.Frame(root, padx=15, pady=10)
    gf.abs_x = 0
    gf.abs_y = 0
    gf.abs_w = 200
    gf.abs_h = 100
    gch = tk.Frame(gf, width=30, height=20)
    gch.grid(row=0, column=0, sticky="nw")
    ctk._measure_tree(gf)
    ctk._layout_children(gf)
    print("GRID_INSET", gch.abs_x, gch.abs_y, gf.meas_w, gf.meas_h)

    # 2. Canvas.create_window fit_parent_w
    cv = tk.Canvas(root, width=300, height=200)
    cv.abs_x = 0
    cv.abs_y = 0
    cv.abs_w = 300
    cv.abs_h = 200
    inner = tk.Frame(cv)
    inner.req_w = 900
    cv.create_window((0, 0), window=inner, anchor="nw")
    ctk._measure_tree(cv)
    ctk._layout_children(cv)
    print("FIT_W", inner.abs_w, 1 if inner.fit_parent_w else 0)

    # 3. CTkLabel wraplength stored and narrows meas_w
    lbl = tk.Label(
        root,
        text="One two three four five six seven eight nine ten eleven twelve",
        wraplength=140,
        justify="left",
    )
    ctk._measure_tree(lbl)
    print("WRAP_MW", lbl.wraplength, 1 if lbl.meas_w <= 150 else 0, 1 if lbl.meas_h > 25 else 0)

    # 4. Combobox readable defaults
    cb = ttk.Combobox(root, values=["a", "b"])
    print("CB_COLORS", cb.fg_color[0], cb.text_color[0], cb.fg_color[1], cb.text_color[1])

    # 5. CTkFont keeps cget('family') while mapping Segoe UI -> Arial for GDI
    cf = ctk.CTkFont(16, "bold", family="Segoe UI")
    print("FONT_MAP", cf.cget("family"), cf.to_font().name)
    return 0


main()
"""
    script = tmp_path / "s285_ui.py"
    script.write_text(src, encoding="utf-8")
    exe = tmp_path / "s285_ui.exe"
    build_file(
        script,
        exe,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=True,
    )
    proc = subprocess.run([str(exe)], capture_output=True, text=True, timeout=15, check=False)
    assert proc.returncode == 0, proc.stderr
    out = proc.stdout.strip().splitlines()
    assert "PACK_INSET 30 32 80 54" in out
    assert "GRID_INSET 15 10 60 40" in out
    assert "FIT_W 300 1" in out
    assert "WRAP_MW 140 1 1" in out
    assert "CB_COLORS #FFFFFF #0F172A #1E293B #F8FAFC" in out
    assert "FONT_MAP Segoe UI Arial" in out


def test_stage285_strict_rejects_nonconst_dataclass_default(tmp_path: Path) -> None:
    p = tmp_path / "dc_strict.py"
    p.write_text(
        "from dataclasses import dataclass\n"
        "from pathlib import Path\n"
        "DEF: Path = Path('/tmp')\n"
        "@dataclass\n"
        "class C:\n"
        "    a: str = str(DEF)\n",
        encoding="utf-8",
    )
    with pytest.raises(PyFasmcError):
        build_file(
            p,
            tmp_path / "dc_strict.exe",
            target="win64",
            opt_level=2,
            sdk_path=SDK_DIR,
            cache_dir=tmp_path / "cache",
            use_cache=False,
            compat=False,
        )


@pytest.mark.skipif(not HAS_LINUX64_FASM, reason="FASM not available")
def test_stage285_dataclass_nonconst_linux64_elf(tmp_path: Path) -> None:
    src = """
from dataclasses import dataclass

DEFAULT_TAG: str = "prod"


@dataclass
class Item:
    name: str
    tag: str = DEFAULT_TAG


def main() -> int:
    it = Item("app")
    print(it.name, it.tag)
    return 0


main()
"""
    script = tmp_path / "s285_linux.py"
    script.write_text(src, encoding="utf-8")
    out_bin = tmp_path / "s285_linux"
    build_file(
        script,
        out_bin,
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=True,
    )
    data = out_bin.read_bytes()
    assert data[:4] == b"\x7fELF"
    assert data[4] == 2
    assert len(data) > 512
