"""Stage 108 tests: gzip, datetime.timezone, socket.gethostname, os.path.getsize, Qt6 widgets."""

from __future__ import annotations

import gzip as py_gzip
import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_and_run(
    tmp_path: Path,
    name: str,
    src: str,
    *,
    compat: bool = False,
) -> str:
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
def test_stage108_gzip_datetime_socket_os_and_qt6_win64(tmp_path: Path) -> None:
    payload = b"Hello pure FASM gzip RFC 1952! " * 8
    gz_in = tmp_path / "cpython.gz"
    gz_in.write_bytes(py_gzip.compress(payload))
    gz_out = tmp_path / "fasm.gz"
    raw_file = tmp_path / "sample.bin"
    raw_file.write_bytes(b"0123456789ABCDEF")
    gz_in_s = str(gz_in).replace("\\", "/")
    gz_out_s = str(gz_out).replace("\\", "/")
    raw_s = str(raw_file).replace("\\", "/")

    out = _build_and_run(
        tmp_path,
        "s108_all",
        f"""
import gzip
import os
import socket
from datetime import datetime, timedelta, timezone
from PyQt6.QtCore import QFile, QSize
from PyQt6.QtGui import QColor, QDragEnterEvent, QImage, QPalette, QPen
from PyQt6.QtWidgets import QGraphicsDropShadowEffect, QToolBar
from PySide6.QtGui import QPolygon

def main() -> None:
    raw: bytes = b"pyfasm2027-gzip-ok"
    comp: bytes = gzip.compress(raw)
    decomp: bytes = gzip.decompress(comp)
    with gzip.open("{gz_in_s}", "rb") as rf:
        from_cp: bytes = rf.read()
    with gzip.open("{gz_out_s}", "wb") as wf:
        wf.write(raw)
    sz: int = os.path.getsize("{raw_s}")
    hn: str = socket.gethostname()
    now_utc: datetime = datetime.now(timezone.utc)
    tz3: timezone = timezone(timedelta(hours=3))
    tb: QToolBar = QToolBar("Main")
    tb.setIconSize(QSize(24, 24))
    tb.addActionText("Open")
    tb.addSeparator()
    ev: QDragEnterEvent = QDragEnterEvent()
    ev.acceptProposedAction()
    img: QImage = QImage(32, 16)
    img2: QImage = img.scaled(64, 32)
    pen: QPen = QPen(QColor(11, 22, 33, 255), 3)
    pal: QPalette = QPalette()
    pal.setColor(QPalette.Highlight, QColor(9, 8, 7, 255))
    fx: QGraphicsDropShadowEffect = QGraphicsDropShadowEffect()
    fx.setBlurRadius(12.5)
    fx.setOffset(2.0, 4.0)
    qf: QFile = QFile("{raw_s}")
    ok_open: bool = qf.open(QFile.ReadOnly)
    qtxt: str = qf.readAll().data().decode("ascii")
    qf.close()
    poly: QPolygon = QPolygon()
    print(decomp.decode("ascii"), len(from_cp), sz, len(hn) > 0)
    print(tz3.tzname(), now_utc.year >= 2024)
    print(len(tb.actions()), tb.iconSize().width(), ev.isAccepted())
    print(img2.width(), img2.height(), pen.width(), pal.color(QPalette.Highlight).r)
    print(fx.blurRadius(), fx.xOffset(), ok_open, qtxt, poly.size())

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    lines = out.splitlines()
    assert lines[0] == f"pyfasm2027-gzip-ok {len(payload)} 16 True"
    assert lines[1] == "UTC+03:00 True"
    assert lines[2] == "2 24 True"
    assert lines[3] == "64 32 3 9"
    assert lines[4] == "12.5 2.0 True 0123456789ABCDEF 0"
    assert py_gzip.decompress(gz_out.read_bytes()) == b"pyfasm2027-gzip-ok"


def test_stage108_linux64_cross_compile() -> None:
    src = """
import gzip
import os
import socket
from datetime import timedelta, timezone
from PyQt6.QtGui import QImage, QPen

def main() -> None:
    b: bytes = gzip.decompress(gzip.compress(b"ok"))
    tz: timezone = timezone(timedelta(hours=-5))
    print(
        len(b),
        tz.tzname(),
        len(socket.gethostname()),
        os.path.sep,
        QImage(1, 1).width(),
        QPen().width(),
    )
"""
    _, emit_res = compile_to_asm(
        src,
        filename="s108_l64.py",
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
