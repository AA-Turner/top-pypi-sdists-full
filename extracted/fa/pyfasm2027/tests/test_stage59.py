"""Stage 59 tests: Optional[ClassType] `is` / `is not` Optional[ClassType] in `--compat`."""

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


def _build_win64(tmp_path: Path, name: str, src: str, *, compat: bool = False) -> Path:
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
    return res.assemble_result.output_path


def test_stage59_strict_still_rejects() -> None:
    src = """
from typing import Optional

class Card:
    def __init__(self, r: int) -> None:
        self.r = r

def main() -> None:
    a: Optional[Card] = Card(1)
    b: Optional[Card] = None
    print(a is b)
"""
    with pytest.raises(UnsupportedFeatureError, match="Only 'is None'"):
        compile_to_asm(src, filename="s59_strict.py", compat=False)


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage59_opt_is_opt_compat_win64(tmp_path: Path) -> None:
    src = """
from typing import Optional

class Card:
    def __init__(self, r: int) -> None:
        self.r = r

def main() -> None:
    c1 = Card(7)
    c2 = Card(7)
    a: Optional[Card] = c1
    b: Optional[Card] = c1
    c: Optional[Card] = c2
    n1: Optional[Card] = None
    n2: Optional[Card] = None
    print(a is b, a is not b)
    print(a is c, a is not c)
    print(a is n1, a is not n1)
    print(n1 is a, n1 is not a)
    print(n1 is n2, n1 is not n2)

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s59_compat", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "True False",
        "False True",
        "False True",
        "False True",
        "True False",
    ]
