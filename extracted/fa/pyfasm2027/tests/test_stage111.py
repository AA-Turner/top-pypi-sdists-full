"""Stage 111 tests: copyfileobj, scandir, realpath/islink, urllib.request, ndarray, Qt6."""

from __future__ import annotations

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
def test_stage111_shutil_os_urllib_numpy_and_qt6_win64(tmp_path: Path) -> None:
    scan_dir = tmp_path / "scan_me"
    (scan_dir / "nested").mkdir(parents=True)
    (scan_dir / "one.txt").write_bytes(b"111")
    (scan_dir / "two.txt").write_bytes(b"222")
    scan_s = str(scan_dir).replace("\\", "/")

    out = _build_and_run(
        tmp_path,
        "s111_all",
        f"""
import io
import os
import shutil
import numpy as np
import urllib.request
from PyQt6.QtGui import QBrush, QColor, QPen
from PyQt6.QtWidgets import (
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsView,
    QSystemTrayIcon,
)

def main() -> None:
    src_b: io.BytesIO = io.BytesIO(b"stream-copy-payload-12345")
    dst_b: io.BytesIO = io.BytesIO()
    shutil.copyfileobj(src_b, dst_b, 8)
    n_files: int = 0
    n_dirs: int = 0
    for ent in os.scandir("{scan_s}"):
        if ent.is_dir(follow_symlinks=False):
            n_dirs += 1
        elif ent.is_file():
            n_files += 1
    rp: str = os.path.realpath("{scan_s}")
    lnk: bool = os.path.islink("{scan_s}")
    req: urllib.request.Request = urllib.request.Request(
        "https://example.test/api", "", {{"Accept": "application/json"}}, "GET"
    )
    req.add_header("X-Test", "1")
    resp: urllib.request.URLResponse = urllib.request.URLResponse(200, b"ok", req.get_full_url())
    arr: np.NdArray = np.zeros(4)
    arr.set(0, 3.0)
    is_nd: bool = isinstance(arr, np.NdArray)
    _ref: np.ndarray | None = None
    tray: QSystemTrayIcon = QSystemTrayIcon()
    tray.setToolTip("Browser")
    tray.show()
    sc: QGraphicsScene = QGraphicsScene()
    gv: QGraphicsView = QGraphicsView(sc)
    gv.scale(2.0, 3.0)
    ri: QGraphicsRectItem = QGraphicsRectItem(1.0, 2.0, 30.0, 40.0)
    ri.setBrush(QBrush(QColor(5, 6, 7, 255)))
    ri.setPen(QPen(QColor(8, 9, 10, 255), 2))
    print(dst_b.getvalue().decode("ascii"))
    print(n_dirs, n_files, len(rp) > 0, lnk)
    print(req.get_method(), req.get_full_url(), resp.status, resp.read().decode("ascii"))
    print(arr.get(0), is_nd, tray.isVisible(), tray.toolTip(), ri.rect().width(), ri.pen().width())

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    lines = out.splitlines()
    assert lines[0] == "stream-copy-payload-12345"
    assert lines[1] == "1 2 True False"
    assert lines[2] == "GET https://example.test/api 200 ok"
    assert lines[3] == "3.0 True True Browser 30.0 2"


def test_stage111_linux64_cross_compile() -> None:
    src = """
import io
import os
import shutil
import urllib.request

def main() -> None:
    src_b: io.BytesIO = io.BytesIO(b"abc")
    dst_b: io.BytesIO = io.BytesIO()
    shutil.copyfileobj(src_b, dst_b, 2)
    req: urllib.request.Request = urllib.request.Request("http://localhost/x")
    if len(req.get_full_url()) < 0:
        r = urllib.request.urlopen(req, 5)
        print(r.status)
    ents = os.scandir(".")
    print(len(dst_b.getvalue()), len(ents), len(os.path.realpath(".")), os.path.islink("."))
"""
    _, emit_res = compile_to_asm(
        src,
        filename="s111_l64.py",
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
