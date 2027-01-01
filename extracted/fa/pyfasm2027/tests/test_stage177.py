"""Stage 177 tests: bare `list[tuple] = []` widening & unannotated closure param inference."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import CompileTypeError, UnsupportedFeatureError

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
def test_stage177_bare_tuple_list_and_closure_param_infer_win64(tmp_path: Path) -> None:
    src = """
from typing import Any, Callable
from reportlab.platypus import Table, TableStyle

class SheetBox:
    name: str
    base: int
    def __init__(self, name: str, base: int) -> None:
        self.name = name
        self.base = base

    def get_cell_value(self, r: int, c: int) -> int:
        return self.base + r * 10 + c

class BookBox:
    primary: SheetBox
    def __init__(self, primary: SheetBox) -> None:
        self.primary = primary

    def get_sheet(self, name: str | None = None) -> SheetBox | None:
        if name == "none":
            return None
        return self.primary

class Engine:
    def __init__(
        self,
        cb: Callable[[int, int, str | None], Any] | None = None,
    ) -> None:
        if cb is not None:
            self._cb = cb
        else:
            def _empty(r: int, c: int, s: str | None = None) -> Any:
                return None
            self._cb = _empty

    def eval_cell(self, r: int, c: int, s: str | None = None) -> Any:
        return self._cb(r, c, s)

class Server:
    def _build_sheet_resolver(self, wb, default_sheet):
        def resolver(r: int, c: int, sheet_name: str | None = None) -> Any:
            target_sheet = wb.get_sheet(sheet_name) if sheet_name else default_sheet
            if target_sheet is None:
                return 0
            return target_sheet.get_cell_value(r, c)
        return resolver

    def run(self) -> int:
        sh = SheetBox("Main", 100)
        bk = BookBox(sh)
        res = self._build_sheet_resolver(bk, sh)
        eng = Engine(res)
        return int(eng.eval_cell(2, 3, None))

def main() -> None:
    span_cmds: list[tuple] = []
    bg_cmds: list[tuple] = []
    span_cmds.append(("SPAN", (0, 0), (1, 1)))
    bg_cmds.append(("BG", (0, 0), (1, 1), 42))
    t_style = [("PAD", (0, 0), (-1, -1), 3)]
    t_style.extend(bg_cmds)
    t_style.extend(span_cmds)
    tbl = Table([["a", "b"]], colWidths=[50.0, 50.0], style=TableStyle())
    print(len(t_style), len(tbl.colWidths), Server().run())

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s177_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "3 2 123"


def test_stage177_strict_rejects_bare_tuple_list() -> None:
    src = """
def f() -> int:
    cmds: list[tuple] = []
    cmds.append(("SPAN", 1))
    return len(cmds)
"""
    with pytest.raises((CompileTypeError, UnsupportedFeatureError)):
        compile_to_asm(
            src,
            filename="strict_bare_tuple.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage177_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from reportlab.platypus import Table, TableStyle

def main() -> None:
    spans: list[tuple] = []
    spans.append(("SPAN", (0, 0), (1, 1)))
    style = [("PAD", (0, 0), (-1, -1), 2)]
    style.extend(spans)
    tbl = Table([["x"]], colWidths=[40.0], style=TableStyle())
    print(len(style), len(tbl.colWidths))

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s177_linux.py"
    elf = tmp_path / "s177_linux.elf"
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
