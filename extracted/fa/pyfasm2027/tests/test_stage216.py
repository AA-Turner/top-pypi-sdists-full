"""Stage 216 tests: `Canvas.create_*` kwargs & `Axes.pie(wedgeprops=dict[str, Any])`."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import CompileTypeError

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
def test_stage216_canvas_create_kwargs_and_pie_wedgeprops_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
import matplotlib.pyplot as plt

def main() -> None:
    win = tk.Tk()
    cv = tk.Canvas(win, width=100, height=100)
    r = cv.create_rectangle(1, 2, 30, 40, fill="#fff", outline="#000", width=2, dash=(2, 2))
    ln = cv.create_line(0, 0, 10, 10, fill="#333", width=3)
    p = cv.create_polygon(0, 0, 10, 0, 5, 10, fill="#fff", outline="#444", width=1)
    t = cv.create_text(5, 5, text="ok", fill="#000", font=("Segoe UI", 8), anchor=tk.W)
    fig, ax = plt.subplots(figsize=(6, 4), dpi=100)
    donut: bool = True
    wp = dict(width=0.4, edgecolor="w") if donut else dict(edgecolor="w")
    ax.pie([1.0, 2.0], labels=["a", "b"], autopct="%1.1f%%", startangle=90, wedgeprops=wp)
    print(r, ln, p, t, len(cv.items))

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s216_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "1 2 3 4 4"


def test_stage216_strict_rejects_unexpected_kwarg() -> None:
    src = """
class Dummy:
    def draw(self, x: int, fill: str = "") -> int:
        return x

def main() -> None:
    d = Dummy()
    d.draw(1, bogus="#000")
"""
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            src,
            filename="strict_canvas_kw.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage216_linux64_dict_any_to_str_check(tmp_path: Path) -> None:
    src = """
def count_items(d: dict[str, str]) -> int:
    return len(d)

def main() -> None:
    print(count_items({"edgecolor": "w"}))

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s216_linux.py"
    elf = tmp_path / "s216_linux.elf"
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
    assert res.assemble_result.output_path.is_file()
    assert res.assemble_result.output_path.stat().st_size > 0
