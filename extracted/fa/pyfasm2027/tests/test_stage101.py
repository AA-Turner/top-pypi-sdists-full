"""Stage 101 tests: decorator renaming, @dataclass(**kwargs) compat expansion, re.Match.groups."""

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
    lib_paths: tuple[Path, ...] = (),
) -> str:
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
        lib_paths=lib_paths,
    )
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    return proc.stdout.strip()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage101_imported_dataclass_kwargs_and_match_groups_win64(tmp_path: Path) -> None:
    lib_dir = tmp_path / "lib"
    lib_dir.mkdir()
    (lib_dir / "coords.py").write_text(
        """
import re
import sys
from dataclasses import dataclass

_dc_kw = {"slots": True} if sys.version_info >= (3, 10) else {}

@dataclass(**_dc_kw)
class Pt:
    x: int = 0
    y: int = 0

def parse_pair(text: str) -> list[str]:
    m = re.match(r"([A-Za-z]+):([0-9]+)", text)
    if not m.matched:
        return []
    return m.groups()
""",
        encoding="utf-8",
    )
    out = _build_and_run(
        tmp_path,
        "s101_main",
        """
from coords import Pt, parse_pair

def main() -> None:
    p = Pt(3, 7)
    gs = parse_pair("row:42")
    print(p.x, p.y, len(gs), gs[0], gs[1])

if __name__ == "__main__":
    main()
""",
        compat=True,
        lib_paths=(lib_dir,),
    )
    assert out == "3 7 2 row 42"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage101_match_groups_default_win64(tmp_path: Path) -> None:
    out = _build_and_run(
        tmp_path,
        "s101_grp",
        """
import re

def main() -> None:
    m = re.match(r"([a-z]+)(?:([0-9]+))?", "hello")
    gs = m.groups("NA")
    print(len(gs), gs[0], gs[1])

if __name__ == "__main__":
    main()
""",
    )
    assert out == "2 hello NA"


def test_stage101_strict_rejects_dataclass_kwargs_unpack() -> None:
    src = """
from dataclasses import dataclass

_kw = {"slots": True}

@dataclass(**_kw)
class A:
    x: int = 0
"""
    with pytest.raises(UnsupportedFeatureError, match="Class decorators"):
        compile_to_asm(
            src,
            filename="strict_dc.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage101_linux64_cross_compile() -> None:
    src = """
import re
from dataclasses import dataclass

_dc = {"frozen": True, "slots": True}

@dataclass(**_dc)
class Pair:
    a: int = 1
    b: int = 2

def main() -> None:
    m = re.match(r"([a-z]+)-([0-9]+)", "id-7")
    print(Pair().a, len(m.groups()))
"""
    _, emit_res = compile_to_asm(
        src,
        filename="s101_l64.py",
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
