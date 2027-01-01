"""Stage 233 tests: `tk.Widget` annotation widening & `--compat` `str(dict)`."""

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
def test_stage233_tk_widget_widening_and_str_dict_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk

class Tip:
    def __init__(self, widget: tk.Widget) -> None:
        self.widget = widget

    def rx(self) -> int:
        return self.widget.winfo_rootx()

def main() -> None:
    root = tk.Tk()
    lbl = tk.Label(root, text="hi")
    lbl.abs_x = 42
    t = Tip(lbl)
    empty: dict[str, str] = {}
    d: dict[str, str] = {"a": "x", "b": "y"}
    print(t.rx(), str(empty), str(d))

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s233_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "42 {} {'a': 'x', 'b': 'y'}"


def test_stage233_strict_rejects_str_dict() -> None:
    src = """
def f(d: dict[str, str]) -> str:
    return str(d)

def main() -> None:
    print(f({"a": "b"}))

if __name__ == "__main__":
    main()
"""
    with pytest.raises((CompileTypeError, UnsupportedFeatureError)):
        compile_to_asm(src, target="win64", opt_level=2, compat=False)


def test_stage233_linux64_str_dict_cross_compile(tmp_path: Path) -> None:
    src = """
def main() -> None:
    d: dict[str, int] = {"x": 1, "y": 2}
    print(str(d))

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s233_linux64.py"
    elf = tmp_path / "s233_linux64"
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
    assert res.assemble_result.output_path.exists()
