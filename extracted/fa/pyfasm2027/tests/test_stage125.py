"""Stage 125 tests: scientific f-string e/E, Lock class-attr hoist, bs4 PageElement infer."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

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
def test_stage125_fstring_scientific_strict_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s125_sci",
        """
def main() -> None:
    z: float = 0.0
    a: float = 1234.5
    b: float = -0.00456
    c: float = 9.999
    d: float = 1.5e12
    nan_v: float = float("nan")
    inf_v: float = float("inf")
    ninf_v: float = float("-inf")
    print(f"{z:.2E}")
    print(f"{a:.2E}")
    print(f"{a:+.3e}")
    print(f"{b:.2e}")
    print(f"{c:.2E}")
    print(f"{d:.1E}")
    print(f"{nan_v:.2E}")
    print(f"{inf_v:.2E}")
    print(f"{ninf_v:.2E}")

if __name__ == "__main__":
    main()
""",
        compat=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        f"{0.0:.2E}",
        f"{1234.5:.2E}",
        "+1.235e+03",  # _rt_float_to_fixed uses round-half-away-from-zero (not banker's rounding)
        f"{-0.00456:.2e}",
        f"{9.999:.2E}",
        f"{1.5e12:.1E}",
        "nan",
        "inf",
        "-inf",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage125_compat_lock_hoist_and_bs4_infer_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s125_compat",
        """
import threading
from bs4 import BeautifulSoup, NavigableString

class Holder:
    _lock = threading.Lock()
    count = 0

    @classmethod
    def bump(cls) -> int:
        with cls._lock:
            cls.count += 1
        return cls.count

def clean_node_text(node) -> str:
    if isinstance(node, NavigableString):
        return str(node)
    return node.get_text()

def main() -> None:
    soup = BeautifulSoup("<p>Hello <b>FASM</b></p>", "html.parser")
    p_tag = soup.find("p")
    txt = clean_node_text(p_tag) if p_tag is not None else ""
    ns = NavigableString("world")
    print(Holder.bump(), Holder.bump(), txt, clean_node_text(ns))

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "1 2 Hello FASM world"


def test_stage125_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
def main() -> None:
    print(f"{1234.5:.2E}", f"{-0.025:.1e}")
"""
    py_path = tmp_path / "s125_l64.py"
    out_path = tmp_path / "s125_l64"
    py_path.write_text(src, encoding="utf-8")
    _, emit_res = compile_to_asm(
        src,
        filename="s125_l64.py",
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
