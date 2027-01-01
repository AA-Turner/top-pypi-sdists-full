"""Stage 92 tests: strict typing.Union[T, None] and os.environ (__getitem__/__contains__)."""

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


def _build_win64(
    tmp_path: Path, name: str, src: str, *, compat: bool = False
) -> tuple[Path, str]:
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
    return res.assemble_result.output_path, res.emit_result.asm


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_typing_union_optional_and_os_environ_win64(tmp_path: Path) -> None:
    src = """
import os
from typing import Union

def maybe_inc(x: Union[int, None]) -> Union[None, int]:
    if x is None:
        return None
    return x + 1

def main() -> None:
    a: Union[int, None] = maybe_inc(41)
    b: Union[None, int] = maybe_inc(None)
    present: bool = "PYFASMC_S92_VAL" in os.environ
    absent: bool = "PYFASMC_S92_MISSING_XYZ" in os.environ
    val: str = os.environ["PYFASMC_S92_VAL"]
    caught: bool = False
    try:
        _x: str = os.environ["PYFASMC_S92_MISSING_XYZ"]
    except KeyError:
        caught = True
    print(a, b is None, present, absent, val, caught)

if __name__ == "__main__":
    main()
"""
    exe, _ = _build_win64(tmp_path, "s92_union_env", src)
    env = dict(os.environ, PYFASMC_S92_VAL="ok-s92")
    proc = subprocess.run(
        [str(exe)], env=env, capture_output=True, text=True, encoding="utf-8", check=False
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "42 True True False ok-s92 True"


def test_typing_union_rejects_non_optional_in_strict() -> None:
    src = """
from typing import Union

def f(x: Union[int, str]) -> int:
    return 0
"""
    with pytest.raises(UnsupportedFeatureError, match="Union\\[T, None\\]"):
        compile_to_asm(src, filename="bad_u.py", target="win64", sdk_path=SDK_DIR)


def test_stage92_linux64_cross_compile() -> None:
    src = """
import os
from typing import Union

def main() -> None:
    v: Union[str, None] = os.environ["HOME"] if "HOME" in os.environ else None
    print(v is not None)
"""
    _, emit_res = compile_to_asm(
        src, filename="s92_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
