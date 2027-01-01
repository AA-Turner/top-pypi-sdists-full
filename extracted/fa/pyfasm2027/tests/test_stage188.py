"""Stage 188 tests: pure-IR `float(str)` parser & 2-arg `math.log(x, base)` (strict + compat)."""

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
def test_stage188_float_str_and_math_log_base_win64(tmp_path: Path) -> None:
    src = """
import math

def main() -> None:
    a: float = float("24") / 2.0
    b: float = float(" -3.25 ")
    c: float = float("2.5e-1")
    d: float = float("1.5E2")
    l2: float = math.log(8.0, 2.0)
    l10: float = math.log(100.0, 10.0)
    print(int(a), int(b * 100.0), int(c * 100.0), int(d), int(l2 + 0.5), int(l10 + 0.5))

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s188_win64", src, compat=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "12 -325 25 150 3 2"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage188_strict_float_str_invalid_raises(tmp_path: Path) -> None:
    src = """
def main() -> None:
    print(float("not_a_num"))

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s188_err", src, compat=False)
    assert proc.returncode == 7


def test_stage188_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
import math

def main() -> None:
    print(float("12.5"), math.log(8.0, 2.0))

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s188_linux.py"
    elf = tmp_path / "s188_linux.elf"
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
