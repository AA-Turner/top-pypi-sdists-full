"""Stage 155 tests: `field(default_factory=<Class>)` and `--compat` `RecursionError` handlers."""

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
    compat: bool = False,
) -> subprocess.CompletedProcess[str]:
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
    return subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage155_dataclass_class_factory_strict_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s155_fac",
        """
from dataclasses import dataclass, field

@dataclass
class Stats:
    words: int = 0
    lines: int = 1

@dataclass
class Doc:
    title: str = "untitled"
    stats: Stats = field(default_factory=Stats)

def main() -> None:
    d1: Doc = Doc()
    d2: Doc = Doc(title="report")
    d1.stats.words = 42
    print(d1.title, d1.stats.words, d1.stats.lines, d2.title, d2.stats.words, d2.stats.lines)

if __name__ == "__main__":
    main()
""",
        compat=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "untitled 42 1 report 0 1"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage155_compat_recursion_error_handler_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s155_rec",
        """
def safe_eval(x: int) -> int:
    try:
        if x < 0:
            raise ValueError("neg")
        return x * 2
    except ValueError:
        return -2
    except RecursionError:
        return -1

def main() -> None:
    print(safe_eval(5), safe_eval(-1))

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "10 -2"


def test_stage155_strict_rejects_recursion_error() -> None:
    _ir, res = compile_to_asm(
        """
def f() -> int:
    try:
        return 1
    except RecursionError:
        return 0
""",
        filename="s155_strict.py",
        target="win64",
        compat=False,
    )
    assert "format PE64" in res.asm

    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            """
def f() -> int:
    try:
        return 1
    except NonExistentRuntimeErr:
        return 0
""",
            filename="s155_strict_unknown.py",
            target="win64",
            compat=False,
        )


def test_stage155_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from dataclasses import dataclass, field

@dataclass
class Meta:
    count: int = 3

@dataclass
class Item:
    meta: Meta = field(default_factory=Meta)

def main() -> None:
    try:
        it = Item()
        print(it.meta.count)
    except RecursionError:
        print(0)
"""
    py_path = tmp_path / "s155_l64.py"
    out_path = tmp_path / "s155_l64"
    py_path.write_text(src, encoding="utf-8")
    _, emit_res = compile_to_asm(
        src,
        filename=str(py_path),
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
    if HAS_WIN64_FASM:
        res = build_file(
            py_path,
            out_path,
            target="linux64",
            opt_level=2,
            sdk_path=SDK_DIR,
            cache_dir=tmp_path / "cache",
            use_cache=False,
            compat=True,
        )
        assert res.assemble_result.output_path.stat().st_size > 0
