"""Stage 104 tests: PBKDF2-HMAC-SHA256, sys.path, threading RLock/Event, ImageFilter, Qt6."""

from __future__ import annotations

import hashlib
import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_and_run(tmp_path: Path, name: str, src: str) -> str:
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
    )
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    return proc.stdout.strip()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage104_pbkdf2_hmac_matches_cpython_win64(tmp_path: Path) -> None:
    expected = hashlib.pbkdf2_hmac("sha256", b"password", b"salt", 2, 32).hex()
    expected_long = hashlib.pbkdf2_hmac("sha256", b"password", b"salt", 3, 40).hex()
    out = _build_and_run(
        tmp_path,
        "s104_pbkdf2",
        """
import hashlib

def main() -> None:
    dk1 = hashlib.pbkdf2_hmac("sha256", b"password", b"salt", 2, 32)
    dk2 = hashlib.pbkdf2_hmac("sha256", b"password", b"salt", 3, 40)
    print(dk1.hex())
    print(dk2.hex())

if __name__ == "__main__":
    main()
""",
    )
    lines = out.splitlines()
    assert lines[0] == expected
    assert lines[1] == expected_long


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage104_sys_threading_imagefilter_qt6_win64(tmp_path: Path) -> None:
    out = _build_and_run(
        tmp_path,
        "s104_misc",
        """
import sys
import threading
from PIL import ImageFilter
from PyQt6.QtCore import QObject, QPointF, QPropertyAnimation, QThread
from PyQt6.QtGui import QPolygon
from PySide6.QtCore import QPointF as SPointF

def main() -> None:
    rl = threading.RLock()
    ev = threading.Event()
    ok1 = rl.acquire()
    ok2 = rl.acquire()
    rl.release()
    still_locked = rl.locked()
    rl.release()
    ev.set()

    gb = ImageFilter.GaussianBlur(3.5)

    obj = QObject()
    obj.setObjectName("root")
    thr = QThread(obj)
    anim = QPropertyAnimation(obj, "opacity")
    anim.setDuration(400)
    pt = QPointF(1.5, 2.5)
    spt = SPointF(3.0, 4.0)
    poly = QPolygon([(0, 0), (10, 5)])

    print(len(sys.path), ok1, ok2, still_locked, rl.locked(), ev.is_set())
    print(gb.name, ImageFilter.BLUR.name, obj.objectName(), thr.isRunning(), anim.duration())
    print(pt.x(), spt.y(), poly.size())

if __name__ == "__main__":
    main()
""",
    )
    lines = out.splitlines()
    assert lines[0] == "1 True True True False True"
    assert lines[1] == "GaussianBlur BLUR root False 400"
    assert lines[2] == "1.5 4.0 2"


def test_stage104_linux64_cross_compile() -> None:
    src = """
import hashlib
import sys
import threading
from PyQt6.QtCore import QPointF, QPropertyAnimation

def main() -> None:
    dk = hashlib.pbkdf2_hmac("sha256", b"pw", b"st", 1, 16)
    ev = threading.Event()
    ev.set()
    anim = QPropertyAnimation()
    print(len(dk), len(sys.path), ev.is_set(), QPointF(1.0, 2.0).x(), anim.duration())
"""
    _, emit_res = compile_to_asm(
        src, filename="s104_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
