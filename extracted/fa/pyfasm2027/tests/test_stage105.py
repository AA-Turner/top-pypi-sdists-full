"""Stage 105 tests: QEasingCurve, QRectF, sys.executable, ImageOps, Timer, socket, struct.unpack."""

from __future__ import annotations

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
def test_stage105_qt6_sys_imageops_threading_socket_struct_win64(tmp_path: Path) -> None:
    out = _build_and_run(
        tmp_path,
        "s105_all",
        """
import socket
import struct
import sys
import threading
from PIL import Image, ImageOps
from PyQt6.QtCore import QEasingCurve, QRectF
from PySide6.QtCore import QEasingCurve as SEasing, QRectF as SRectF

def main() -> None:
    ec = QEasingCurve(QEasingCurve.InOutQuad)
    sec = SEasing(SEasing.OutCubic)
    rc = QRectF(10.0, 20.0, 100.0, 50.0)
    src = SRectF(0.0, 0.0, 10.0, 10.0)

    img = Image.new("RGBA", (2, 1), (10, 20, 30, 255))
    img.putpixel_packed(1, 0, (255 << 24) | (200 << 16) | (100 << 8) | 50)
    inv = ImageOps.invert(img)
    mir = ImageOps.mirror(img)
    inv_r = (inv.getpixel_packed(0, 0) >> 16) & 255
    mir_r = (mir.getpixel_packed(0, 0) >> 16) & 255

    tm = threading.Timer(1.5)
    tm.cancel()

    packed = struct.pack("<BHi", 7, 1024, -42)
    unp = struct.unpack("<BHi", packed)

    print(ec.type(), sec.type(), rc.contains(50.0, 40.0), src.right())
    print(len(sys.executable) > 0, inv_r, mir_r, tm.cancelled)
    print(socket.SOCK_DGRAM, socket.AF_INET6, unp[0], unp[1], unp[2])

if __name__ == "__main__":
    main()
""",
    )
    lines = out.splitlines()
    assert lines[0] == "3 6 True 10.0"
    assert lines[1] == "True 245 200 True"
    assert lines[2] == "2 23 7 1024 -42"


def test_stage105_linux64_cross_compile() -> None:
    src = """
import socket
import struct
import sys
from PIL import Image, ImageOps
from PyQt6.QtCore import QEasingCurve, QRectF

def main() -> None:
    ec = QEasingCurve(QEasingCurve.Linear)
    rc = QRectF(0.0, 0.0, 5.0, 5.0)
    gs = ImageOps.grayscale(Image.new("RGBA", (2, 2), (10, 20, 30, 255)))
    u = struct.unpack(">HH", b"\\x00\\x01\\x00\\x02")
    print(ec.type(), rc.width(), gs.width, socket.SOCK_DGRAM, len(sys.executable), u[1])
"""
    _, emit_res = compile_to_asm(
        src, filename="s105_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
