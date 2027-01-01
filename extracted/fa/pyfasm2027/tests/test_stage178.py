"""Stage 178 tests: `elif` Optional narrowing on reassignment & module-fn return capture infer."""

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
def test_stage178_elif_opt_narrow_and_fn_return_capture_win64(tmp_path: Path) -> None:
    src = """
from typing import Any, Callable

class Book:
    sheetnames: list[str]
    def __init__(self, names: list[str]) -> None:
        self.sheetnames = names

def make_book() -> Book:
    return Book(["Data", "Summary"])

class Engine:
    def __init__(self, cb: Callable[[int, int, str | None], Any] | None = None) -> None:
        if cb is not None:
            self._cb = cb
        else:
            def _empty(r: int, c: int, s: str | None = None) -> Any:
                return None
            self._cb = _empty

    def eval_cell(self, r: int, c: int, s: str | None = None) -> Any:
        return self._cb(r, c, s)

def norm_color(tc: str | None, fallback: str) -> str:
    if not tc:
        tc = fallback
    elif not tc.startswith("#"):
        tc = f"#{tc}"
    return tc or fallback

def main() -> None:
    wb = make_book()
    def resolver(r: int, c: int, s: str | None = None) -> Any:
        nm: str = s or wb.sheetnames[0]
        return len(nm) + r + c
    eng = Engine(resolver)
    print(
        norm_color(None, "#000"),
        norm_color("abc", "#000"),
        norm_color("#fff", "#000"),
        str(eng.eval_cell(1, 2, None)),
    )

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s178_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "#000 #abc #fff 7"


def test_stage178_strict_does_not_narrow_reassigned_else_optional() -> None:
    src = """
def norm_color(tc: str | None) -> str:
    if not tc:
        tc = "#000"
    elif not tc.startswith("#"):
        tc = "#" + tc
    return tc or "#000"
"""
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            src,
            filename="strict_elif_opt.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage178_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
def norm(tc: str | None) -> str:
    if not tc:
        tc = "#111"
    elif not tc.startswith("#"):
        tc = f"#{tc}"
    return tc or "#111"

def main() -> None:
    print(norm("abc"))

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s178_linux.py"
    elf = tmp_path / "s178_linux.elf"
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
