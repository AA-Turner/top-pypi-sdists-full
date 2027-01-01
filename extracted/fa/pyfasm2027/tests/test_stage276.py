"""Stage 276 tests: os_filesize/os_filemtime + DirEntry.stat(), oct/hex/bin,
str.split(sep=/maxsplit=), ConnectionError/PermissionError/TimeoutError, and
compat/Qt6 lowerings introduced for main37.py (Nexus FTP/SSH Client v2.0).
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage276_strict_stat_bases_split_and_os_errors_win64(tmp_path: Path) -> None:
    sample_dir = tmp_path / "scan"
    sample_dir.mkdir()
    sample_file = sample_dir / "payload.bin"
    sample_file.write_bytes(b"0123456789ABCDEF\x00!")
    expected_sz = sample_file.stat().st_size
    expected_mt = int(sample_file.stat().st_mtime)
    dir_posix = str(sample_dir).replace("\\", "/")
    file_posix = str(sample_file).replace("\\", "/")

    src = f"""
import os


def main() -> None:
    sz: int = os.path.getsize("{file_posix}")
    mt: int = int(os.path.getmtime("{file_posix}"))
    print("SZ", sz)
    print("MT_DIFF", abs(mt - {expected_mt}) <= 2)
    entries: list[os.DirEntry] = os.scandir("{dir_posix}")
    print("CNT", len(entries))
    st = entries[0].stat(follow_symlinks=False)
    print("ENTRY", entries[0].name, st.st_size, abs(int(st.st_mtime) - {expected_mt}) <= 2)

    print("OCT", oct(0), oct(0o755), oct(-9))
    print("HEX", hex(0), hex(255), hex(-16))
    print("BIN", bin(0), bin(5), bin(-5))

    parts: list[str] = "a   b   c   d e".split(maxsplit=2)
    print("SPLIT_WS", len(parts), parts[0], parts[1], parts[2])
    kv: list[str] = "k:v:extra".split(sep=":", maxsplit=1)
    print("SPLIT_KW", len(kv), kv[0], kv[1])

    caught: int = 0
    try:
        raise ConnectionError("lost")
    except OSError:
        caught += 1
    try:
        raise PermissionError("denied")
    except PermissionError:
        caught += 1
    try:
        raise TimeoutError("late")
    except OSError:
        caught += 1
    print("EXC", caught)


if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s276_strict.py"
    exe = tmp_path / "s276_strict.exe"
    entry.write_text(src, encoding="utf-8")
    res = build_file(
        entry,
        exe,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=False,
    )
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
        timeout=15,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip().splitlines() == [
        f"SZ {expected_sz}",
        "MT_DIFF True",
        "CNT 1",
        f"ENTRY payload.bin {expected_sz} True",
        "OCT 0o0 0o755 -0o11",
        "HEX 0x0 0xff -0x10",
        "BIN 0b0 0b101 -0b101",
        "SPLIT_WS 3 a b c   d e",
        "SPLIT_KW 2 k v:extra",
        "EXC 3",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage276_compat_qt_and_ftplib_lowerings_win64(tmp_path: Path) -> None:
    scan_dir = tmp_path / "items"
    scan_dir.mkdir()
    (scan_dir / "alpha.txt").write_text("hello", encoding="utf-8")
    dir_posix = str(scan_dir).replace("\\", "/")

    src = f"""
import ftplib
import io
import os
import re
from dataclasses import dataclass
from typing import Callable, List, Optional

try:
    import nonexistent_optional_ssh_pkg_276
    SSH_OK = True
except ImportError:
    nonexistent_optional_ssh_pkg_276 = None
    SSH_OK = False

try:
    from PyQt6.QtCore import QPoint, Qt, QThread, pyqtSignal
    from PyQt6.QtGui import QAction, QBrush, QColor, QIcon, QPainter, QPen, QPixmap, QPolygon
    from PyQt6.QtWidgets import (
        QGridLayout,
        QLabel,
        QListWidget,
        QListWidgetItem,
        QPushButton,
        QTableWidget,
        QTableWidgetItem,
        QTabWidget,
        QTextEdit,
        QWidget,
    )
except ImportError:
    raise SystemExit(2)


@dataclass
class Profile:
    name: str
    port: int = 21


@dataclass
class EntryObj:
    name: str
    size: int = 0


class AnsiStrip:
    TAG_RE = re.compile(r"<[^>]+>")

    def __init__(self) -> None:
        self.count: int = 0

    def clean(self, s: str) -> str:
        self.count += 1
        return self.TAG_RE.sub("", s)


class _DummyOptWorker(QThread):
    def __init__(self, client: "nonexistent_optional_ssh_pkg_276.Client"):
        super().__init__()
        self.client = client

    def run(self) -> None:
        self.client.invoke()


class AsyncTaskThread(QThread):
    finished_ok = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, fn: Callable, *args, **kwargs):
        super().__init__()
        self._fn = fn
        self._args = args
        self._kwargs = kwargs

    def run(self) -> None:
        try:
            res = self._fn(*self._args, **self._kwargs)
            self.finished_ok.emit(res)
        except Exception as exc:
            self.failed.emit(str(exc))


class Reader:
    def __init__(self) -> None:
        self.ftp: Optional[ftplib.FTP] = None

    def read_text(self, path: str, max_bytes: int = 1024) -> str:
        if not self.ftp:
            raise ConnectionError("offline")
        buf = io.BytesIO()

        def _collect(chunk: bytes):
            if buf.tell() + len(chunk) > max_bytes:
                raise ValueError("too big")
            buf.write(chunk)

        self.ftp.retrbinary(f"RETR {{path}}", _collect, blocksize=4096)
        return buf.getvalue().decode("utf-8", errors="replace")

    def upload_file(
        self,
        local_path: str,
        remote_path: str,
        progress_cb: Optional[Callable[[int, int], None]] = None,
    ) -> None:
        if progress_cb:
            progress_cb(1, 1)


class Panel(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.log: str = ""
        self.btn_up = QPushButton("Up")
        self._wire_btn(self.btn_up, True)
        self._wire_btn(QPushButton("Local"), False)
        self.plist = QListWidget()
        it = QListWidgetItem("srv")
        it.setData(Qt.ItemDataRole.UserRole, "prod")
        self.plist.addItem(it)

        self.tbl = QTableWidget(1, 2)
        entries: List[EntryObj] = [EntryObj(name="alpha.txt", size=5)]
        for e in entries:
            ni = QTableWidgetItem(e.name)
            ni.setData(Qt.ItemDataRole.UserRole, e)
            self.tbl.setItem(0, 0, ni)

        grid = QGridLayout()
        grid.addWidget(QLabel("x"), 0, 0, alignment=Qt.AlignmentFlag.AlignCenter)
        te = QTextEdit()
        te.setReadOnly(True)
        tabs = QTabWidget()
        tabs.setContentsMargins(2, 2, 2, 2)
        px = QPixmap(16, 16)
        p = QPainter(px)
        pen = QPen(QColor("#34D399"))
        pen.setWidthF(1.5)
        p.setPen(pen)
        pts = [QPoint(1, 1), QPoint(10, 1), QPoint(5, 10)]
        p.drawPolygon(QPolygon(pts))
        p.end()
        _ic = QIcon(px)
        _act = QAction(_ic, "Act", self)
        _b = QBrush(QColor("#34D399").darker(140))

    def _wire_btn(self, btn: QPushButton, is_remote: bool) -> None:
        btn.clicked.connect(self.on_remote if is_remote else self.on_local)

    def _run_async(
        self, fn: Callable, on_ok: Callable, on_err: Optional[Callable] = None, *args, **kwargs
    ) -> None:
        thr = AsyncTaskThread(fn, *args, **kwargs)
        thr.finished_ok.connect(on_ok)
        if on_err:
            thr.failed.connect(on_err)
        thr.start()

    def on_remote(self) -> None:
        self.log = "remote"

    def on_local(self) -> None:
        self.log = "local"

    def trigger_async(self) -> None:
        self._run_async(
            lambda: 42,
            lambda val: self._set_log(f"ok:{{val}}"),
            lambda err: self._set_log(f"err:{{err}}"),
        )

    def _set_log(self, msg: str) -> None:
        self.log = msg

    def read_entry_name(self) -> str:
        item = self.tbl.item(0, 0)
        if not item:
            return ""
        entry: Optional[EntryObj] = item.data(Qt.ItemDataRole.UserRole)
        return entry.name if entry else ""

    def read_profile_key(self) -> str:
        item = self.plist.item(0)
        return item.data(Qt.ItemDataRole.UserRole) if item else ""

    def check_opt(self, c: "nonexistent_optional_ssh_pkg_276.Client") -> None:
        w = _DummyOptWorker(c)
        w.run()


def main() -> None:
    d = {{"name": "demo", "port": 2121}}
    prof = Profile(**d)
    print("PROF", prof.name, prof.port)

    a = AnsiStrip()
    print("ANSI", a.clean("<b>hi</b>"), a.count)

    names: List[str] = []
    with os.scandir("{dir_posix}") as it:
        for entry in it:
            names.append(entry.name)
    print("SCAN", len(names), names[0])

    r = Reader()
    try:
        r.read_text("/x")
    except ConnectionError:
        print("FTP_OFFLINE")
    r.upload_file("a", "b")
    print("UP_OK")

    panel = Panel()
    panel.trigger_async()
    print("ASYNC", panel.log)
    print("LIST_STR", panel.read_profile_key())
    print("TBL_OBJ", panel.read_entry_name())
    try:
        panel.check_opt(None)
        print("OPT_NOERR")
    except RuntimeError:
        print("OPT_ERR")
    print("SSH_OK", SSH_OK)


if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s276_compat.py"
    exe = tmp_path / "s276_compat.exe"
    entry.write_text(src, encoding="utf-8")
    res = build_file(
        entry,
        exe,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=True,
    )
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
        timeout=15,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip().splitlines() == [
        "PROF demo 2121",
        "ANSI hi 1",
        "SCAN 1 alpha.txt",
        "FTP_OFFLINE",
        "UP_OK",
        "ASYNC ok:42",
        "LIST_STR prod",
        "TBL_OBJ alpha.txt",
        "OPT_ERR",
        "SSH_OK False",
    ]


def test_stage276_linux64_cross_compile_stat_bases_split() -> None:
    src = """
import os


def main() -> None:
    sz: int = os.path.getsize("/tmp/demo.bin")
    mt: int = int(os.path.getmtime("/tmp/demo.bin"))
    print(sz, mt, oct(0o644), hex(255), bin(5), "a b c".split(maxsplit=1)[1])


if __name__ == "__main__":
    main()
"""
    _ir, res = compile_to_asm(src, target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=False)
    assert "format ELF64" in res.asm
    assert "_rt_os_filesize:" in res.asm
    assert "_rt_os_filemtime:" in res.asm
    assert "qword [rsp + 48]" in res.asm
    assert "qword [rsp + 88]" in res.asm
    assert "_rt_int_to_base" in res.asm
