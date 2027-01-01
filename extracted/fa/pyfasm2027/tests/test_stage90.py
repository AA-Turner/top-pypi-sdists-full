"""Stage 90 tests: relative `from . import <pkg_attr>`, sys.get/setrecursionlimit."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
FASM_EXE = SDK_DIR / "bin" / "fasm.exe"
HAS_WIN64_FASM = os.name == "nt" and FASM_EXE.is_file()


def _make_pkg(root: Path) -> None:
    pkg = root / "demo_pkg"
    pkg.mkdir(parents=True, exist_ok=True)
    (pkg / "__init__.py").write_text(
        '__version__ = "2.5.1"\n'
        'APP_NAME: str = "DemoApp"\n'
        "from .sub import get_banner\n",
        encoding="utf-8",
    )
    (pkg / "sub.py").write_text(
        "from . import __version__, APP_NAME\n\n"
        "def get_banner() -> str:\n"
        "    from . import __version__ as v\n"
        '    return APP_NAME + " v" + __version__ + " (" + v + ")"\n',
        encoding="utf-8",
    )


def test_stage90_linux64_cross_asm_pkg_attr_and_reclimit(tmp_path: Path) -> None:
    _make_pkg(tmp_path)
    src = """
import sys
from demo_pkg.sub import get_banner

def main() -> None:
    old: int = sys.getrecursionlimit()
    sys.setrecursionlimit(4000)
    print(old, sys.getrecursionlimit(), get_banner())

if __name__ == "__main__":
    main()
"""
    _ir, emit_res = compile_to_asm(
        src,
        filename="s90_linux.py",
        target="linux64",
        sdk_path=SDK_DIR,
        lib_paths=[tmp_path],
        compat=False,
    )
    assert "pyfn_main:" in emit_res.asm


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage90_win64_pkg_attr_and_reclimit(tmp_path: Path) -> None:
    _make_pkg(tmp_path)
    src = """
import sys
from demo_pkg.sub import get_banner

def main() -> None:
    old: int = sys.getrecursionlimit()
    sys.setrecursionlimit(5000)
    print(old, sys.getrecursionlimit())
    print(get_banner())
    try:
        sys.setrecursionlimit(0)
    except ValueError:
        print("bad-limit-caught")

if __name__ == "__main__":
    main()
"""
    py_path = tmp_path / "s90_win64.py"
    exe_path = tmp_path / "s90_win64.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        exe_path,
        target="win64",
        opt_level=1,
        sdk_path=SDK_DIR,
        lib_paths=[tmp_path],
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=False,
    )
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "1000 5000",
        "DemoApp v2.5.1 (2.5.1)",
        "bad-limit-caught",
    ]
