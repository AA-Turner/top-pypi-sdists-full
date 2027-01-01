"""Stage 215 tests: `Canvas` `highlightbackground`/`borderwidth` & `--compat` `dict(k=v)`."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import UnsupportedFeatureError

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
def test_stage215_canvas_kwargs_and_dict_kw_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk

def main() -> None:
    win = tk.Tk()
    cv = tk.Canvas(
        win,
        width=180,
        height=90,
        bg="#ffffff",
        highlightthickness=1,
        highlightbackground="#cbd5e1",
        borderwidth=0,
    )
    d = dict(edgecolor="w", facecolor="b")
    print(cv.req_w, cv.req_h, d["edgecolor"], len(d))

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s215_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "180 90 w 2"


def test_stage215_strict_rejects_dict_kwargs() -> None:
    src = """
def main() -> None:
    d: dict[str, str] = dict(edgecolor="w")
"""
    with pytest.raises(UnsupportedFeatureError, match="dict\\(\\) accepts"):
        compile_to_asm(
            src,
            filename="strict_dict_kw.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage215_linux64_dict_kw_cross_compile(tmp_path: Path) -> None:
    src = """
def main() -> None:
    d = dict(a=10, b=20)
    print(d["a"] + d["b"])

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s215_linux.py"
    elf = tmp_path / "s215_linux.elf"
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
