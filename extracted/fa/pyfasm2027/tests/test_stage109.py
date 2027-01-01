"""Stage 109 tests: native os.listdir/rmdir/walk, shutil, hmac.new, struct.unpack_from, Qt6."""

from __future__ import annotations

import hashlib as py_hashlib
import hmac as py_hmac
import os
import struct as py_struct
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
def test_stage109_fs_hmac_struct_and_qt6_win64(tmp_path: Path) -> None:
    src_dir = tmp_path / "src_tree"
    (src_dir / "sub" / "deep").mkdir(parents=True)
    (src_dir / "empty_dir").mkdir()
    (src_dir / "a.txt").write_bytes(b"alpha")
    (src_dir / "sub" / "b.txt").write_bytes(b"beta12")
    (src_dir / "sub" / "deep" / "c.txt").write_bytes(b"gamma")
    dst_dir = tmp_path / "dst_tree"
    src_s = str(src_dir).replace("\\", "/")
    dst_s = str(dst_dir).replace("\\", "/")
    empty_s = str(src_dir / "empty_dir").replace("\\", "/")

    expected_hmac = py_hmac.new(b"secret-key", b"hello world", py_hashlib.sha256).hexdigest()
    packed_buf = b"\xaa\xbb" + py_struct.pack("<IHb", 0x12345678, 513, -7)
    packed_lit = repr(packed_buf)

    out = _build_and_run(
        tmp_path,
        "s109_all",
        f"""
import hmac
import os
import shutil
import struct
from PyQt6.QtGui import QDropEvent, QFontDatabase, QPainterPath, QPixmap
from PyQt6.QtWidgets import QGraphicsPixmapItem, QLayoutItem, QSizePolicy
from PySide6.QtGui import QPainterPath as SPath

def main() -> None:
    empty_entries: list[str] = os.listdir("{empty_s}")
    shutil.copytree("{src_s}", "{dst_s}")
    top_entries: list[str] = os.listdir("{dst_s}")
    walked_files: int = 0
    walked_dirs: int = 0
    for root, dirs, files in os.walk("{dst_s}"):
        _r: str = root
        walked_dirs += len(dirs)
        walked_files += len(files)
    shutil.rmtree("{dst_s}")
    dst_exists_after: bool = os.path.exists("{dst_s}")
    h = hmac.new(b"secret-key", b"hello ", "sha256")
    h.update(b"world")
    h_copy = h.copy()
    buf: bytes = {packed_lit}
    vals: list[int] = struct.unpack_from("<IHb", buf, 2)
    fams: list[str] = QFontDatabase.families()
    de: QDropEvent = QDropEvent()
    de.acceptProposedAction()
    pp: QPainterPath = QPainterPath()
    pp.moveTo(0.0, 0.0)
    pp.lineTo(10.0, 5.0)
    pp.addRect(1.0, 2.0, 3.0, 4.0)
    pp.closeSubpath()
    sp_p: SPath = SPath()
    sp_p.quadTo(1.0, 2.0, 3.0, 4.0)
    pol: QSizePolicy = QSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
    pol.setHorizontalStretch(3)
    li: QLayoutItem = QLayoutItem()
    gpi: QGraphicsPixmapItem = QGraphicsPixmapItem(QPixmap(16, 8))
    gpi.setPos(4.0, 9.0)
    gpi.setOpacity(0.5)
    print(len(empty_entries), len(top_entries), walked_dirs, walked_files, dst_exists_after)
    print(h.hexdigest(), h_copy.digest() == h.digest())
    print(vals[0], vals[1], vals[2])
    print(len(fams) >= 1, de.isAccepted(), pp.elementCount(), sp_p.elementCount())
    print(pol.horizontalPolicy(), pol.horizontalStretch(), li.isEmpty(), gpi.pixmap().width())

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    lines = out.splitlines()
    assert lines[0] == "0 3 3 3 False"
    assert lines[1] == f"{expected_hmac} True"
    assert lines[2] == f"{0x12345678} 513 -7"
    assert lines[3] == "True True 7 2"
    assert lines[4] == "7 3 True 16"
    assert not dst_dir.exists()


def test_stage109_linux64_cross_compile() -> None:
    src = """
import hmac
import os
import shutil
import struct
from PyQt6.QtGui import QDropEvent, QFontDatabase, QPainterPath
from PyQt6.QtWidgets import QSizePolicy

def main() -> None:
    entries: list[str] = os.listdir(".")
    if len(entries) < 0:
        shutil.copytree("a", "b")
        shutil.rmtree("b")
        os.rmdir("b")
    h = hmac.new(b"k", b"m")
    v: list[int] = struct.unpack_from("<H", b"\\x01\\x02", 0)
    pp: QPainterPath = QPainterPath()
    pp.lineTo(1.0, 2.0)
    print(
        len(entries),
        len(h.hexdigest()),
        v[0],
        len(QFontDatabase.families()),
        QDropEvent().isAccepted(),
        pp.elementCount(),
        QSizePolicy().horizontalPolicy(),
    )
"""
    _, emit_res = compile_to_asm(
        src,
        filename="s109_l64.py",
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
