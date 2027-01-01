"""Stage 127 tests: int(s, base), compat ternary/tuple Any widening, bs4.PageElement.find."""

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
def test_stage127_int_base_strict_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s127_intbase",
        """
def main() -> None:
    print(int("ff", 16), int("0x1A", 16), int("-0b1010", 2), int("  +77", 8), int("z", 36))
    print(int("0o17", 8), int("  -2A", 16), int("101", 2))

if __name__ == "__main__":
    main()
""",
        compat=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "255 26 -10 63 35",
        "15 -42 5",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage127_compat_ternary_tuple_none_and_bs4_find_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s127_compat",
        """
from typing import Any
from bs4 import BeautifulSoup, NavigableString

def text_or_empty(val: Any) -> str:
    return str(val if val is not None else "")

def main() -> None:
    a: Any = "hello"
    b: Any = None
    tup = ("ok", "text", None)
    soup = BeautifulSoup("<pre><code>x = 1</code></pre>", "html.parser")
    pre = soup.find("pre")
    code = pre.find("code") if pre is not None else None
    ns = NavigableString("plain")
    print(text_or_empty(a), "[" + text_or_empty(b) + "]")
    print(tup[0], tup[1], tup[2] is None)
    print(code.get_text() if code is not None else "", ns.find("b") is None)

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "hello []",
        "ok text True",
        "x = 1 True",
    ]


def test_stage127_strict_still_rejects_tuple_none() -> None:
    with pytest.raises(CompileTypeError, match="Tuple elements cannot have type None"):
        compile_to_asm(
            "def f() -> int:\n    t = ('a', None)\n    return 0\n",
            filename="s127_strict_tup.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage127_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
def main() -> None:
    print(int("1f", 16), int("-0b11", 2))
"""
    py_path = tmp_path / "s127_l64.py"
    out_path = tmp_path / "s127_l64"
    py_path.write_text(src, encoding="utf-8")
    _, emit_res = compile_to_asm(
        src,
        filename="s127_l64.py",
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=False,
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
            compat=False,
        )
        assert res.assemble_result.output_path.stat().st_size > 0
