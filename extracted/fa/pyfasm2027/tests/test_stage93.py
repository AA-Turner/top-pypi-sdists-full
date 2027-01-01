"""Stage 93 tests: compat optional-import/guard Try in loader, math.prod, and math.atan."""

from __future__ import annotations

import math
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
    tmp_path: Path,
    name: str,
    src: str,
    *,
    compat: bool = False,
    lib_paths: tuple[Path, ...] = (),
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
        lib_paths=lib_paths,
    )
    return res.assemble_result.output_path, res.emit_result.asm


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage93_compat_try_and_math_prod_atan_win64(tmp_path: Path) -> None:
    lib_dir = tmp_path / "lib"
    lib_dir.mkdir()
    (lib_dir / "optmod.py").write_text(
        """
import math
import sys

try:
    if sys.getrecursionlimit() < 5000:
        sys.setrecursionlimit(5000)
except Exception:
    pass

try:
    import nonexistent_s93_a
except ImportError:
    try:
        import nonexistent_s93_b
    except ImportError:
        opt_bridge = None

def calc() -> float:
    return math.prod([2.0, 3.0, 4.0], 1.5) + math.atan(1.0)

def has_bridge() -> bool:
    return opt_bridge is not None
""",
        encoding="utf-8",
    )
    src = """
import optmod
import math

def main() -> None:
    print(optmod.has_bridge(), round(optmod.calc(), 6), round(math.atan(-1.0), 6))
    print(math.prod([], 2.5))

if __name__ == "__main__":
    main()
"""
    exe, _ = _build_win64(tmp_path, "s93_main", src, compat=True, lib_paths=(lib_dir,))
    proc = subprocess.run(
        [str(exe)], capture_output=True, text=True, encoding="utf-8", check=False
    )
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    expected = round(math.prod([2.0, 3.0, 4.0], start=1.5) + math.atan(1.0), 6)
    assert lines[0] == f"False {expected} {round(math.atan(-1.0), 6)}"
    assert lines[1] == "2.5"


def test_stage93_strict_rejects_imported_try(tmp_path: Path) -> None:
    lib_dir = tmp_path / "lib"
    lib_dir.mkdir()
    (lib_dir / "badmod.py").write_text(
        "try:\n    import missing_x\nexcept ImportError:\n    x = None\n",
        encoding="utf-8",
    )
    src = "import badmod\n"
    with pytest.raises(UnsupportedFeatureError, match="got Try"):
        compile_to_asm(
            src,
            filename="strict_try.py",
            target="win64",
            sdk_path=SDK_DIR,
            lib_paths=(lib_dir,),
            compat=False,
        )


def test_stage93_linux64_cross_compile() -> None:
    src = """
import math

def main() -> None:
    print(math.prod([2.0, 5.0]), math.atan(1.0))
"""
    _, emit_res = compile_to_asm(
        src, filename="s93_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
