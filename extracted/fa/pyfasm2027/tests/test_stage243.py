"""Stage 243 tests: dynamic int padx/pady in .grid/.pack and explicit helper-init dict fields."""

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


def _build_and_run(
    tmp_path: Path,
    name: str,
    src: str,
    *,
    compat: bool = True,
) -> subprocess.CompletedProcess[str]:
    entry = tmp_path / f"{name}.py"
    exe = tmp_path / f"{name}.exe"
    entry.write_text(src, encoding="utf-8")
    res = build_file(
        entry,
        exe,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=compat,
    )
    return subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage243_dynamic_int_pad_and_helper_init_dict_field_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk

class SheetApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self._init_state()
        self.g_frame = tk.Frame(self)
        self.p_frame = tk.Frame(self)
        cur_padx = 3
        cur_pady = 5
        self.g_frame.grid(row=0, column=0, padx=cur_padx, pady=cur_pady, sticky="nsew")
        ipad_x = 4
        ipad_y = 2
        self.p_frame.pack(fill=tk.BOTH, expand=True, padx=ipad_x, pady=ipad_y)

    def _init_state(self) -> None:
        self._sheets_data: dict[str, int] = {}

    def add_opt(self, opt_name: str | None, v: int) -> None:
        if not opt_name:
            return
        self._sheets_data[opt_name] = v

def main() -> None:
    app = SheetApp()
    app.add_opt("Sheet1", 42)
    app.add_opt(None, 99)
    print(
        app.g_frame.pad_l,
        app.g_frame.pad_r,
        app.g_frame.pad_t,
        app.g_frame.pad_b,
        app.p_frame.pad_l,
        app.p_frame.pad_t,
        app._sheets_data["Sheet1"],
    )

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s243_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "3 3 5 5 4 2 42"


def test_stage243_strict_rejects_dynamic_int_padx() -> None:
    src = """
import tkinter as tk

def main() -> None:
    root: tk.Tk = tk.Tk()
    f: tk.Frame = tk.Frame(root)
    px: int = 4
    f.grid(row=0, column=0, padx=px)
"""
    with pytest.raises((CompileTypeError, UnsupportedFeatureError)):
        compile_to_asm(src, target="win64", opt_level=2, compat=False)


def test_stage243_linux64_helper_init_dict_field_cross_compile(tmp_path: Path) -> None:
    src = """
class Store:
    def __init__(self) -> None:
        self._init_state()

    def _init_state(self) -> None:
        self._items: dict[str, int] = {}

    def put(self, key: str | None, val: int) -> None:
        if not key:
            return
        self._items[key] = val

def main() -> None:
    s = Store()
    s.put("k1", 7)
    print(s._items["k1"])

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s243_linux64.py"
    elf = tmp_path / "s243_linux64"
    entry.write_text(src, encoding="utf-8")
    res = build_file(
        entry,
        elf,
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=True,
    )
    data = res.assemble_result.output_path.read_bytes()
    assert data[:4] == b"\x7fELF"
