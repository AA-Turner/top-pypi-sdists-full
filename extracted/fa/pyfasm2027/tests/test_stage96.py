"""Stage 96 tests: safe `--compat` wildcard import expansion (strict stays rejected)."""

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


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage96_compat_star_import_constants_win64(tmp_path: Path) -> None:
    lib_dir = tmp_path / "lib"
    lib_dir.mkdir()
    (lib_dir / "uses_star.py").write_text(
        """
from ttkbootstrap.constants import *

def summary() -> str:
    return PRIMARY + "|" + SUCCESS + "|" + BOTH
""",
        encoding="utf-8",
    )
    py_path = tmp_path / "s96_main.py"
    exe_path = tmp_path / "s96_main.exe"
    py_path.write_text(
        """
import uses_star

def main() -> None:
    print(uses_star.summary())

if __name__ == "__main__":
    main()
""",
        encoding="utf-8",
    )
    res = build_file(
        py_path,
        exe_path,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=True,
        lib_paths=(lib_dir,),
    )
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "primary|success|both"


def test_stage96_strict_rejects_star_import(tmp_path: Path) -> None:
    lib_dir = tmp_path / "lib"
    lib_dir.mkdir()
    (lib_dir / "bad_star.py").write_text(
        "from ttkbootstrap.constants import *\n",
        encoding="utf-8",
    )
    with pytest.raises(UnsupportedFeatureError, match="Wildcard imports"):
        compile_to_asm(
            "import bad_star\n",
            filename="strict_star.py",
            target="win64",
            sdk_path=SDK_DIR,
            lib_paths=(lib_dir,),
            compat=False,
        )


def test_stage96_linux64_cross_compile(tmp_path: Path) -> None:
    lib_dir = tmp_path / "lib"
    lib_dir.mkdir()
    (lib_dir / "star_l64.py").write_text(
        "from ttkbootstrap.constants import *\n\ndef ok() -> str:\n    return DANGER\n",
        encoding="utf-8",
    )
    _, emit_res = compile_to_asm(
        "import star_l64\n\ndef main() -> None:\n    print(star_l64.ok())\n",
        filename="s96_l64.py",
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        lib_paths=(lib_dir,),
        compat=True,
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
