"""Stage 157 tests: `re.sub` inline `lambda` lowering & `--compat` `dict[float, V]` keys."""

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
def test_stage157_re_sub_lambda_and_float_dict_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s157_main",
        """
import re

def calc_mode(nums: list[float]) -> float:
    counts: dict[float, int] = {}
    for x in nums:
        counts[x] = counts.get(x, 0) + 1
    top = max(counts.values())
    for x in nums:
        if counts[x] == top:
            return x
    return 0.0

def main() -> None:
    raw: str = r"a\\u65b\\u66?c"
    decoded: str = re.sub(
        r"\\\\u(-?\\d+)\\??",
        lambda m: chr(int(m.group(1)) if int(m.group(1)) >= 0 else int(m.group(1)) + 65536),
        raw,
    )
    m_val: float = calc_mode([1.5, 0.0, -0.0, 2.5, 0.0])
    print(decoded, m_val)

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "aAbBc 0.0"


def test_stage157_strict_still_rejects_re_sub_lambda_and_float_dict() -> None:
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            """
import re
def f(s: str) -> str:
    return re.sub(r"a", lambda m: "b", s)
""",
            filename="s157_strict_re.py",
            target="win64",
            compat=False,
        )

    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            """
def f() -> int:
    d: dict[float, int] = {}
    return len(d)
""",
            filename="s157_strict_flt.py",
            target="win64",
            compat=False,
        )


def test_stage157_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
import re

def mode_count(xs: list[float]) -> int:
    c: dict[float, int] = {}
    for x in xs:
        c[x] = c.get(x, 0) + 1
    return max(c.values())

def main() -> None:
    s: str = re.sub(r"\\d+", lambda m: "[" + m.group(0) + "]", "x12y3")
    print(s, mode_count([1.25, 2.5, 1.25]))
"""
    py_path = tmp_path / "s157_l64.py"
    out_path = tmp_path / "s157_l64"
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
