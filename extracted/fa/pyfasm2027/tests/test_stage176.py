"""Stage 176 tests: empty-list subclass LCA inference & `_FnSlot` nested closure conversion."""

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
def test_stage176_story_lca_and_slot_closures_win64(tmp_path: Path) -> None:
    src = """
from typing import Any, Callable
from reportlab.platypus import Flowable, PageBreak, Paragraph, SimpleDocTemplate, Spacer

class FormulaEngine:
    def __init__(
        self,
        get_cell_value_callback: Callable[[int, int, str | None], Any] | None = None,
    ) -> None:
        if get_cell_value_callback is not None:
            self._get_val = get_cell_value_callback
        else:
            def _empty_val(r: int, c: int, s: str | None = None) -> Any:
                return None

            self._get_val = _empty_val

    def evaluate(self, r: int, c: int, s: str | None = None) -> Any:
        return self._get_val(r, c, s)

def eval_with_ctx(
    r: int,
    c: int,
    context: dict[str, int] | Callable[[int, int, str | None], Any] | None = None,
) -> Any:
    if callable(context):
        resolver = context
    elif isinstance(context, dict):
        cell_map = {}
        for k, v in context.items():
            if k == "A1":
                cell_map[(0, 0)] = v
        def resolver(rr, cc, ss=None):
            return cell_map.get((rr, cc), 0)
    else:
        def resolver(rr, cc, ss=None):
            return 0
    eng = FormulaEngine(resolver)
    return eng.evaluate(r, c, None)

def eval_recursive(r: int, c: int) -> int:
    cache: dict[tuple[str, int, int], int] = {}
    def resolver(rr: int, cc: int, ss: str | None = None) -> Any:
        s_name: str = ss or "S1"
        key: tuple[str, int, int] = (s_name, rr, cc)
        if key in cache:
            return cache[key]
        if rr > 0:
            res: int = int(engine.evaluate(rr - 1, cc, s_name)) + 10
            cache[key] = res
            return res
        cache[key] = cc + 1
        return cc + 1
    engine = FormulaEngine(resolver)
    v1: int = int(engine.evaluate(r, c, "S1"))
    v2: int = int(resolver(r, c, "S1"))
    return v1 + v2

class SheetStub:
    name: str
    def __init__(self, name: str) -> None:
        self.name = name

class Server:
    def _build_resolver(self, base: int, default_sheet: SheetStub):
        def resolver(r: int, c: int, sheet_name: str | None = None) -> Any:
            target_sheet = default_sheet
            if r == 1:
                eng = FormulaEngine(
                    lambda rr, cc, ss=None: resolver(rr, cc, ss or target_sheet.name)
                )
                return eng.evaluate(0, c, None)
            if sheet_name == "Main":
                return base + c
            return 0
        return resolver

    def run(self) -> int:
        res_fn = self._build_resolver(40, SheetStub("Main"))
        v_direct: int = int(eval_with_ctx(1, 2, context=res_fn))
        eng = FormulaEngine(res_fn)
        return v_direct + int(eng.evaluate(1, 3, None))

def main() -> None:
    story = []
    story.append(PageBreak())
    story.append(Paragraph("Hi"))
    story.append(Spacer(1.0, 4.0))
    tpl = SimpleDocTemplate("out.pdf")
    pdf: bytes = tpl.build(story)
    is_pdf: int = 1 if pdf.startswith(b"%PDF") else 0
    a: int = int(eval_with_ctx(0, 0, {"A1": 7}))
    b: int = int(eval_with_ctx(0, 0, None))
    c: int = eval_recursive(2, 5)
    d: int = Server().run()
    print(is_pdf, a, b, c, d)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s176_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "1 7 0 52 85"


def test_stage176_strict_rejects_mixed_subclass_empty_list() -> None:
    src = """
from reportlab.platypus import PageBreak, Paragraph

def f() -> int:
    story = []
    story.append(PageBreak())
    story.append(Paragraph("Hi"))
    return len(story)
"""
    with pytest.raises((CompileTypeError, UnsupportedFeatureError)):
        compile_to_asm(
            src,
            filename="strict_story.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage176_linux64_cross_compile_lca_and_closures(tmp_path: Path) -> None:
    src = """
from typing import Any, Callable
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer

class Eng:
    def __init__(self, cb: Callable[[int, int, str | None], Any] | None = None) -> None:
        if cb is not None:
            self._cb = cb
        else:
            def _e(r: int, c: int, s: str | None = None) -> Any:
                return None
            self._cb = _e

    def eval_it(self, r: int, c: int) -> Any:
        return self._cb(r, c, None)

def main() -> None:
    story = []
    story.append(PageBreak())
    story.append(Paragraph("OK"))
    story.append(Spacer(1.0, 2.0))
    tpl = SimpleDocTemplate("out.pdf")
    _b: bytes = tpl.build(story)
    bias: int = 10
    def res(r, c, s=None):
        return bias + r + c
    e = Eng(res)
    print(len(story), str(e.eval_it(1, 2)))

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s176_linux.py"
    elf = tmp_path / "s176_linux.elf"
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
