"""Stage 156 tests: nested `canvasmaker` lowering & method dispatch-dict defunctionalization."""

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
def test_stage156_canvasmaker_and_dispatch_dict_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s156_main",
        """
from typing import Any, Callable
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, SimpleDocTemplate

class Doc:
    header_text: str
    footer_text: str
    page_numbering_enabled: bool
    page_number_format: str
    page_number_start: int
    page_number_position: str
    page_number_alignment: str
    page_number_first_page: bool
    has_title_page: bool
    title_page_no_number: bool
    page_number_display_start: int

    def __init__(self) -> None:
        self.header_text = "HDR"
        self.footer_text = ""
        self.page_numbering_enabled = True
        self.page_number_format = "hyphen"
        self.page_number_start = 1
        self.page_number_position = "bottom"
        self.page_number_alignment = "right"
        self.page_number_first_page = True
        self.has_title_page = False
        self.title_page_no_number = True
        self.page_number_display_start = 1

    def export_pdf(self) -> bytes:
        tpl = SimpleDocTemplate("out.pdf")
        story = [Paragraph("Hello PDF")]
        doc_self = self

        class NumberedCanvas(canvas.Canvas):
            def save(self) -> None:
                _ = (
                    doc_self.header_text,
                    doc_self.page_numbering_enabled,
                    doc_self.page_number_format,
                    doc_self.page_number_start,
                    doc_self.page_number_position,
                    doc_self.page_number_alignment,
                )
                super().save()

        return tpl.build(story, canvasmaker=NumberedCanvas)

class Engine:
    def __init__(self) -> None:
        self._funcs = self._build_map()

    def _build_map(self) -> dict[str, Callable]:
        m: dict[str, Callable] = {}
        m["DOUBLE"] = lambda args: int(args[0]) * 2
        m["INC"] = lambda vals: int(vals[0]) + 1
        m["SUM"] = self._fn_sum
        m["ADD3"] = self._custom_add3
        return m

    def _fn_sum(self, args: list[Any]) -> int:
        total: int = 0
        for a in args:
            total += int(a)
        return total

    def _custom_add3(self, args: list[Any], sheet: str, ctx: Engine) -> int:
        _s: str = sheet
        _c: Engine = ctx
        return int(args[0]) + 100

    def call1(self, name: str, args: list[Any]) -> Any:
        fn = self._funcs.get(name)
        if not fn:
            return -1
        return fn(args)

    def call3(self, name: str, args: list[Any], sheet: str) -> Any:
        fn = self._funcs.get(name)
        if not fn:
            return -1
        return fn(args, sheet, self)

def main() -> None:
    pdf: bytes = Doc().export_pdf()
    pdf_s: str = pdf.decode("utf-8")
    e = Engine()
    print(
        pdf_s.startswith("%PDF-1.4"),
        "HDR" in pdf_s,
        "- 1 -" in pdf_s,
        e.call1("DOUBLE", [6]),
        e.call1("INC", [9]),
        e.call1("SUM", [2, 3, 5]),
        e.call3("ADD3", [7], "S1"),
        e.call1("NOPE", [1]),
    )

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "True True True 12 10 10 107 -1"


def test_stage156_strict_rejects_nested_class_and_lambda_dict() -> None:
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            """
def make() -> int:
    class Inner:
        x: int = 1
    return 0
""",
            filename="s156_strict_cls.py",
            target="win64",
            compat=False,
        )

    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            """
def f() -> int:
    g = lambda x: x + 1
    return 0
""",
            filename="s156_strict_lam.py",
            target="win64",
            compat=False,
        )


def test_stage156_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from typing import Any, Callable

class Calc:
    def __init__(self) -> None:
        self._ops = self._build()

    def _build(self) -> dict[str, Callable]:
        m: dict[str, Callable] = {}
        m["SQ"] = lambda args: int(args[0]) * int(args[0])
        m["NEG"] = self._neg
        return m

    def _neg(self, args: list[Any]) -> int:
        return -int(args[0])

    def run(self, name: str, args: list[Any]) -> Any:
        fn = self._ops.get(name)
        if not fn:
            return 0
        return fn(args)

def main() -> None:
    c = Calc()
    print(c.run("SQ", [5]), c.run("NEG", [3]))
"""
    py_path = tmp_path / "s156_l64.py"
    out_path = tmp_path / "s156_l64"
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
