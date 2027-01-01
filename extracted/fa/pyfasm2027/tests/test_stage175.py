"""Stage 175 tests: `SimpleDocTemplate(BytesIO)` & `_FnSlot` vtable functor lowering."""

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
def test_stage175_simple_doc_bytesio_and_fnslot_win64(tmp_path: Path) -> None:
    src = """
import io
from typing import Any, Callable
from reportlab.platypus import Flowable, SimpleDocTemplate

class FormulaEngine:
    def __init__(
        self,
        get_cell_value_callback: Callable[[int, int, str | None], Any] | None = None,
        *,
        resolver: Callable[[int, int, str | None], Any] | None = None,
    ) -> None:
        if get_cell_value_callback is not None:
            self._get_val = get_cell_value_callback
        elif resolver is not None:
            self._get_val = resolver
        else:
            def _empty_val(r: int, c: int, s: str | None = None) -> Any:
                return None

            self._get_val = _empty_val

    def eval_cell(self, r: int, c: int) -> Any:
        return self._get_val(r, c, None)

class SheetApp:
    def __init__(self, bias: int) -> None:
        self.bias: int = bias
        self.engine = FormulaEngine(self._lookup)

    def _lookup(self, r: int, c: int, s: str | None = None) -> Any:
        _s: str | None = s
        return self.bias + r * 10 + c

def main() -> None:
    buf = io.BytesIO()
    tpl = SimpleDocTemplate(buf, title="Demo", author="pyfasm")
    tpl.build([Flowable("paragraph", "Hello", 14.0)])
    pdf_bytes: bytes = buf.getvalue()
    empty_eng = FormulaEngine()
    app = SheetApp(100)
    is_pdf: int = 1 if pdf_bytes.startswith(b"%PDF") else 0
    is_none: int = 1 if empty_eng.eval_cell(1, 2) is None else 0
    print(is_pdf, is_none, str(app.engine.eval_cell(2, 3)))

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s175_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "1 1 123"


def test_stage175_strict_rejects_escaping_nested_empty_val() -> None:
    src = """
from typing import Any, Callable

class Engine:
    def __init__(self, cb: Callable[[int], Any] | None = None) -> None:
        if cb is not None:
            self._cb = cb
        else:
            def _empty(x: int) -> Any:
                return None
            self._cb = _empty
"""
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            src,
            filename="strict_fnslot.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage175_linux64_cross_compile_bytesio_and_fnslot(tmp_path: Path) -> None:
    src = """
import io
from typing import Any, Callable
from reportlab.platypus import Flowable, SimpleDocTemplate

class Eng:
    def __init__(self, cb: Callable[[int, int, str | None], Any] | None = None) -> None:
        if cb is not None:
            self._cb = cb
        else:
            def _empty(r: int, c: int, s: str | None = None) -> Any:
                return None
            self._cb = _empty

    def call_it(self) -> Any:
        return self._cb(0, 0, None)

def main() -> None:
    buf = io.BytesIO()
    tpl = SimpleDocTemplate(buf)
    tpl.build([Flowable("paragraph", "OK", 14.0)])
    e = Eng()
    print(len(buf.getvalue()), 1 if e.call_it() is None else 0)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s175_linux.py"
    elf = tmp_path / "s175_linux.elf"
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
