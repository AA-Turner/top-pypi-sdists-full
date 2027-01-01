"""Stage 174 tests: `str.join` empty-list inference & top-level function aliases."""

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
def test_stage174_join_empty_list_and_top_fn_aliases_win64(tmp_path: Path) -> None:
    src = """
def _real_add(a: int, b: int) -> int:
    return a + b

alias_add = _real_add
alias_add2 = alias_add

def join_parts(xs: list[str]) -> str:
    run_chunks = []
    for x in xs:
        if len(x) > 0:
            run_chunks.append(x)
    return "-".join(run_chunks)

def shadowed(alias_add: int) -> int:
    return alias_add + 1

def main() -> None:
    print(alias_add(2, 3), alias_add2(4, 5), shadowed(9), join_parts(["a", "", "b"]))

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s174_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "5 9 10 a-b"


def test_stage174_strict_rejects_top_fn_alias() -> None:
    src = """
def f(x: int) -> int:
    return x

g = f

def main() -> None:
    print(g(1))
"""
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            src,
            filename="strict_alias.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage174_linux64_cross_compile_join_and_fn_alias(tmp_path: Path) -> None:
    src = """
def _double(n: int) -> int:
    return n * 2

dbl = _double

def build_str(parts: list[str]) -> str:
    buf = []
    for p in parts:
        buf.append(p)
    return "".join(buf)

def main() -> None:
    print(dbl(6), build_str(["hi", "!"]))

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s174_linux.py"
    elf = tmp_path / "s174_linux.elf"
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
