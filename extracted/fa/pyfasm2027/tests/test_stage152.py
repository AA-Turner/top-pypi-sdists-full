"""Stage 152 tests: Tk/ttk style patch guards and optional `ctypes.CDLL` fallback lowering."""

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


_BRIDGE_DOCX = """
from __future__ import annotations
import ctypes
import sys

_lib: ctypes.CDLL | None = None
if sys.platform == "win32":
    try:
        _lib = ctypes.CDLL("missing_docx.dll")
        _lib.fn.restype = ctypes.c_size_t
    except OSError:
        _lib = None

def is_avail() -> bool:
    return _lib is not None

def compute(x: int) -> int:
    if _lib is None:
        return x * 3 + 1
    return int(_lib.fn(x))

def stats(x: int) -> int:
    if _lib is None:
        val = x + 10
    else:
        val = int(_lib.stat(x))
    return val
"""

_BRIDGE_XLSX = """
from __future__ import annotations
import ctypes

_dll: ctypes.CDLL | None = None
_is_available = False

if True:
    try:
        _dll = ctypes.CDLL("missing_xlsx.dll")
        _is_available = True
    except Exception:
        _dll = None
        _is_available = False

def _to_buf(x: int) -> int:
    return ctypes.sizeof(ctypes.c_double) + x

def fast_sum(a: int, b: int) -> int:
    if _is_available and _dll is not None:
        try:
            return int(_dll.sum2(_to_buf(a), b))
        except Exception:
            pass
    return a + b
"""

_WIDGET_PATCH = """
from __future__ import annotations
import tkinter as tk

HAS_TTB = True

def _patch_style() -> None:
    \"\"\"Guard duplicate Style element creation.\"\"\"
    try:
        from tkinter import ttk as _ttk
        orig = getattr(_ttk.Style, "element_create", None)
        if orig:
            def _safe(self: object) -> None:
                return None
            _ttk.Style.element_create = _safe
    except Exception:
        pass

_patch_style()

def _ensure_theme() -> None:
    \"\"\"Ensure theme objects exist.\"\"\"
    _patch_style()
    if HAS_TTB:
        try:
            import ttkbootstrap as tb
            s = tb.Style()
            _ = s._theme_objects
        except Exception:
            pass

class Box:
    def __init__(self, n: int) -> None:
        _ensure_theme()
        self.n = n
"""


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage152_optional_ctypes_cdll_and_style_patch_win64(tmp_path: Path) -> None:
    proc = _build_and_run_dir(
        tmp_path,
        "s152_main",
        {
            "mod_docx.py": _BRIDGE_DOCX,
            "mod_xlsx.py": _BRIDGE_XLSX,
            "mod_wpatch.py": _WIDGET_PATCH,
            "s152_main.py": """
from mod_docx import compute, is_avail, stats
from mod_xlsx import fast_sum
from mod_wpatch import Box

def main() -> None:
    b = Box(42)
    print(is_avail(), compute(5), stats(7), fast_sum(11, 19), b.n)

if __name__ == "__main__":
    main()
""",
        },
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "False 16 17 30 42"


def test_stage152_soundness_rejects_unfallback_ctypes_and_strict(tmp_path: Path) -> None:
    (tmp_path / "strict_b.py").write_text(_BRIDGE_DOCX, encoding="utf-8")
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            "from strict_b import compute\ndef main() -> None:\n    print(compute(1))\n",
            filename=str(tmp_path / "entry_strict_b.py"),
            target="win64",
            compat=False,
        )

    (tmp_path / "strict_w.py").write_text(_WIDGET_PATCH, encoding="utf-8")
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            "from strict_w import Box\ndef main() -> None:\n    print(Box(1).n)\n",
            filename=str(tmp_path / "entry_strict_w.py"),
            target="win64",
            compat=False,
        )

    (tmp_path / "raw_ctypes.py").write_text(
        """
import ctypes
_lib = ctypes.CDLL("real.dll")
def call_it(x: int) -> int:
    return int(_lib.foo(x))
""",
        encoding="utf-8",
    )
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            "from raw_ctypes import call_it\ndef main() -> None:\n    print(call_it(1))\n",
            filename=str(tmp_path / "entry_raw.py"),
            target="win64",
            compat=True,
        )

    (tmp_path / "side_effect.py").write_text(
        """
def hello() -> None:
    print("hi")
hello()
""",
        encoding="utf-8",
    )
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            "from side_effect import hello\ndef main() -> None:\n    hello()\n",
            filename=str(tmp_path / "entry_side.py"),
            target="win64",
            compat=True,
        )


def test_stage152_linux64_cross_compile(tmp_path: Path) -> None:
    (tmp_path / "l64_bridge.py").write_text(_BRIDGE_DOCX, encoding="utf-8")
    src = """
from l64_bridge import compute, is_avail, stats

def main() -> None:
    print(is_avail(), compute(4), stats(9))
"""
    py_path = tmp_path / "s152_l64.py"
    out_path = tmp_path / "s152_l64"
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
