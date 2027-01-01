"""Stage 213 tests: `json.dumps()` on nested `TypedDictType` & pure-IR `list(range(...))`."""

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
def test_stage213_json_dumps_typeddict_and_list_range_win64(tmp_path: Path) -> None:
    src = """
import json

def main() -> None:
    sample_cfg = {
        "mcpServers": {
            "docx-viewer": {
                "command": "uv",
                "args": ["run", "docx-mcp"],
            }
        }
    }
    s: str = json.dumps(sample_cfg, indent=2)
    a: list[int] = list(range(4))
    b: list[int] = list(range(5, 1, -2))
    print(1 if '"command": "uv"' in s else 0, len(a), a[3], len(b), b[1])

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s213_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "1 4 3 2 3"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage213_strict_list_range_and_zero_step_error(tmp_path: Path) -> None:
    ok_src = """
def main() -> None:
    xs: list[int] = list(range(1, 6, 2))
    print(len(xs), xs[0], xs[1], xs[2])

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s213_strict", ok_src, compat=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "3 1 3 5"

    with pytest.raises(CompileTypeError, match="step argument must not be zero"):
        compile_to_asm(
            "def main() -> None:\n    xs: list[int] = list(range(0, 5, 0))\n",
            filename="strict_rng0.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage213_linux64_list_range_cross_compile(tmp_path: Path) -> None:
    src = """
def main() -> None:
    xs: list[int] = list(range(2, 7, 2))
    print(len(xs), xs[2])

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s213_linux.py"
    elf = tmp_path / "s213_linux.elf"
    entry.write_text(src, encoding="utf-8")
    res = build_file(
        entry,
        elf,
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=False,
    )
    assert res.assemble_result.output_path.is_file()
    assert res.assemble_result.output_path.stat().st_size > 0
