"""Stage 159 tests: compound string forward-ref renaming & `--compat` lowercase `any`."""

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


def _build_and_run_dir(
    tmp_path: Path,
    name: str,
    files: dict[str, str],
    *,
    compat: bool = True,
) -> subprocess.CompletedProcess[str]:
    for rel, content in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    entry = tmp_path / f"{name}.py"
    exe = tmp_path / f"{name}.exe"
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


_SHEET_MOD = """
from __future__ import annotations
from dataclasses import dataclass

class Sheet:
    def __init__(self, val: int) -> None:
        self.val = val

    def get_cell(self, flag: bool) -> "Cell | None":
        if flag:
            return Cell(self.val + 1)
        return None

    def get_pair(self) -> "list[Cell]":
        return [Cell(self.val), Cell(self.val * 2)]

@dataclass
class Cell:
    num: int = 0
"""


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage159_forward_ref_union_and_lowercase_any_win64(tmp_path: Path) -> None:
    proc = _build_and_run_dir(
        tmp_path,
        "s159_main",
        {
            "sheet_mod.py": _SHEET_MOD,
            "s159_main.py": """
from sheet_mod import Cell, Sheet

def read_metric(metrics: dict[str, any], key: str) -> int:
    return int(metrics[key])

def main() -> None:
    sh = Sheet(10)
    c1: Cell | None = sh.get_cell(True)
    c2: Cell | None = sh.get_cell(False)
    pair: list[Cell] = sh.get_pair()
    m: dict[str, any] = {"n": 7}
    v1: int = c1.num if c1 is not None else -1
    v2: int = c2.num if c2 is not None else -1
    print(v1, v2, pair[0].num, pair[1].num, read_metric(m, "n"))

if __name__ == "__main__":
    main()
""",
        },
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "11 -1 10 20 7"


def test_stage159_strict_rejects_lowercase_any() -> None:
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            """
def f(d: dict[str, any]) -> int:
    return len(d)
""",
            filename="s159_strict.py",
            target="win64",
            compat=False,
        )


def test_stage159_linux64_cross_compile(tmp_path: Path) -> None:
    (tmp_path / "l64_sheet.py").write_text(_SHEET_MOD, encoding="utf-8")
    src = """
from l64_sheet import Cell, Sheet

def main() -> None:
    sh = Sheet(3)
    c: Cell | None = sh.get_cell(True)
    print(c.num if c is not None else 0)
"""
    py_path = tmp_path / "s159_l64.py"
    out_path = tmp_path / "s159_l64"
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
