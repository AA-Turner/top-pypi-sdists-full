"""Stage 189 tests: `Optional[Optional[T]]` fix, pure-IR `str.title()`, & `docx` `target_part`."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file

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
def test_stage189_title_and_no_double_opt_win64(tmp_path: Path) -> None:
    src = """
import docx

def pick_font(d: dict[str, str]) -> str | None:
    font_name = None
    font_name = d.get("ascii") or d.get("hAnsi")
    return font_name

def main() -> None:
    doc = docx.Document()
    s1: str = "hello-world foo_bar 123abc".title()
    f1: str | None = pick_font({"hAnsi": "Calibri"})
    f2: str | None = pick_font({})
    print(s1, f1 or "NONE", f2 or "NONE", len(doc.part.rels))

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s189_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "Hello-World Foo_Bar 123Abc Calibri NONE 0"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage189_strict_str_title(tmp_path: Path) -> None:
    src = """
def main() -> None:
    print("pYFASM v2!".title())

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s189_strict", src, compat=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "Pyfasm V2!"


def test_stage189_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
def main() -> None:
    print("aBC-dEF".title())

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s189_linux.py"
    elf = tmp_path / "s189_linux.elf"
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
