"""Stage 207 tests: `cls.CONST` inside `@classmethod` & `tk.Canvas` `highlightthickness`/`bd`."""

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
def test_stage207_cls_const_and_canvas_kwargs_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk

class Cfg:
    LIMIT = 2

    @classmethod
    def trim(cls, xs: list[int]) -> list[int]:
        return xs[: cls.LIMIT]

def main() -> None:
    res: list[int] = Cfg.trim([10, 20, 30, 40])
    win = tk.Tk()
    cv = tk.Canvas(win, height=28, highlightthickness=0, bd=0)
    print(len(res), res[0], res[1], cv.req_h)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s207_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "2 10 20 28"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage207_strict_cls_const_and_missing(tmp_path: Path) -> None:
    ok_src = """
class Cfg:
    LIMIT = 3

    @classmethod
    def get_limit(cls) -> int:
        return cls.LIMIT

def main() -> None:
    print(Cfg.get_limit())

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s207_strict", ok_src, compat=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "3"

    bad_src = """
class Cfg:
    LIMIT = 3

    @classmethod
    def get_missing(cls) -> int:
        return cls.NOPE
"""
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            bad_src,
            filename="strict_cls_missing.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage207_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
class Cfg:
    LIMIT = 4

    @classmethod
    def get_limit(cls) -> int:
        return cls.LIMIT

def main() -> None:
    print(Cfg.get_limit())

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s207_linux.py"
    elf = tmp_path / "s207_linux.elf"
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
