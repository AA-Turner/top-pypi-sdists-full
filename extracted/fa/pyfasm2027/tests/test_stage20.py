"""Stage 20 tests: ImportError attr guards, new pure-FASM stdlib modules, and expanded Qt6."""

from __future__ import annotations

import ctypes
import json
import os
import socket
import struct
import subprocess
import time
import urllib.request
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import UnsupportedFeatureError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _build_win64(
    tmp_path: Path, name: str, src: str, *, compat: bool = False
) -> tuple[Path, str]:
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
    return res.assemble_result.output_path, res.emit_result.asm


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_try_import_missing_attr_in_existing_package(tmp_path: Path) -> None:
    src = """
try:
    from PyQt6 import sip
    has_sip: bool = True
except ImportError:
    has_sip = False

try:
    from PyQt6 import QtCore, missing_mod_xyz
    has_combo: bool = True
except ImportError:
    has_combo = False

def main() -> None:
    print(has_sip, has_combo)

if __name__ == "__main__":
    main()
"""
    exe, _ = _build_win64(tmp_path, "s20_imp_guard", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "False False"


def test_try_import_missing_attr_still_rejects_binary_ext(tmp_path: Path) -> None:
    pkg = tmp_path / "fake_bin"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("X: int = 1\n", encoding="utf-8")
    (pkg / "native_ext.pyd").write_bytes(b"MZ")
    entry = tmp_path / "entry.py"
    src = """
try:
    from fake_bin import native_ext
    ok: bool = True
except ImportError:
    ok = False

def main() -> None:
    print(ok)
"""
    entry.write_text(src, encoding="utf-8")
    with pytest.raises(UnsupportedFeatureError, match="Binary"):
        compile_to_asm(
            src,
            filename=str(entry),
            target="win64",
            sdk_path=SDK_DIR,
            lib_paths=(tmp_path,),
        )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stdlib_html_urllib_ipaddress_win64(tmp_path: Path) -> None:
    src = """
import html
import ipaddress
import urllib.parse

def main() -> None:
    esc: str = html.escape('<a href="x">A & B \\'c\\'</a>')
    print("esc", esc)
    print("unesc", html.unescape(esc + " &mdash; &#1071; &#x20AC; &#x2764;"))
    u = urllib.parse.urlparse("https://example.com:8443/a/b?k=1&q=%D0%9F%D1%80%D0%B8%D0%B2%D0%B5%D1%82#top")
    print("url", u.scheme, u.netloc, u.path, u.fragment)
    qs = urllib.parse.parse_qs(u.query)
    print("qs", qs["k"][0], qs["q"][0])
    print("qp", urllib.parse.quote_plus("hi Мир+1"))
    print("join", urllib.parse.urljoin("https://example.com/dir/page.html", "../img/a.png"))
    a = ipaddress.ip_address("192.168.1.42")
    g = ipaddress.ip_address("8.8.8.8")
    lo = ipaddress.ip_address("127.0.0.1")
    net = ipaddress.ip_network("192.168.1.0/24")
    print("ip", str(a), a.is_private, a.is_loopback, g.is_global, lo.is_loopback, len(a.packed))
    print(
        "net",
        str(net.network_address),
        str(net.netmask),
        str(net.broadcast_address),
        net.num_addresses,
        net.contains(a),
        net.contains(g),
    )

if __name__ == "__main__":
    main()
"""
    exe, _ = _build_win64(tmp_path, "s20_net_text", src)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert lines[0] == "esc &lt;a href=&quot;x&quot;&gt;A &amp; B &#x27;c&#x27;&lt;/a&gt;"
    assert lines[1] == "unesc <a href=\"x\">A & B 'c'</a> — Я € ❤"
    assert lines[2] == "url https example.com:8443 /a/b top"
    assert lines[3] == "qs 1 Привет"
    assert lines[4] == "qp hi+%D0%9C%D0%B8%D1%80%2B1"
    assert lines[5] == "join https://example.com/img/a.png"
    assert lines[6] == "ip 192.168.1.42 True False True True 4"
    assert lines[7] == "net 192.168.1.0 255.255.255.0 192.168.1.255 256 True False"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stdlib_datetime_argparse_shutil_win64(tmp_path: Path) -> None:
    src_file = tmp_path / "src.txt"
    dst_file = tmp_path / "dst.txt"
    mv_file = tmp_path / "moved.txt"
    src_file.write_text("pure-fasm-copy-ok", encoding="utf-8")
    src = f"""
import argparse
import datetime
import shutil

def main() -> None:
    epoch = datetime.datetime.fromtimestamp(0.0)
    leap = datetime.date(2024, 2, 29)
    dt = datetime.datetime(2026, 12, 21, 9, 5, 7, 123000)
    dt2 = dt.add_delta(datetime.timedelta(2, 3600))
    now_dt = datetime.datetime.now()
    print(
        "dt",
        epoch.isoformat(),
        leap.isoformat(),
        leap.weekday(),
        dt.strftime("%Y/%m/%d %H:%M:%S.%f"),
        dt2.day,
        now_dt.year >= 2026,
    )

    p = argparse.ArgumentParser("demo", "Stage 20 parser")
    p.add_argument("-p", "--port", type_name="int", default_int=8000, help_text="port")
    p.add_argument("--debug", action="store_true", help_text="debug mode")
    p.add_argument("target", help_text="target file")
    ns = p.parse_args(["--port=9090", "--debug", "main.py"])
    has_help_port: bool = "port" in p.format_help()
    print("arg", ns.get_int("port"), ns.get_bool("debug"), ns.get_str("target"), has_help_port)

    shutil.copyfile(r"{src_file}", r"{dst_file}")
    shutil.move(r"{dst_file}", r"{mv_file}")
    with open(r"{mv_file}", "r", encoding="utf-8") as rf:
        content: str = rf.read()
    print("shutil", content, len(shutil.which("cmd")) > 0)

if __name__ == "__main__":
    main()
"""
    exe, _ = _build_win64(tmp_path, "s20_dt_arg_sh", src)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert lines[0] == "dt 1970-01-01T00:00:00 2024-02-29 3 2026/12/21 09:05:07.123000 23 True"
    assert lines[1] == "arg 9090 True main.py True"
    assert lines[2] == "shutil pure-fasm-copy-ok True"
    assert not dst_file.exists()
    assert mv_file.read_text(encoding="utf-8") == "pure-fasm-copy-ok"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stdlib_socket_live_tcp_server(tmp_path: Path) -> None:
    port = _free_port()
    src = f"""
import socket

def main() -> None:
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", {port}))
    srv.listen(4)
    cli, _peer = srv.accept()
    req: bytes = cli.recv(4096)
    body: str = '{{"ok": true, "got_get": ' + ("true" if b"GET /ping" in req else "false") + '}}'
    resp: str = (
        "HTTP/1.1 200 OK\\r\\n"
        "Content-Type: application/json\\r\\n"
        "Content-Length: " + str(len(body)) + "\\r\\n"
        "Connection: close\\r\\n\\r\\n" + body
    )
    cli.sendall(resp.encode("utf-8"))
    cli.close()
    srv.close()

if __name__ == "__main__":
    main()
"""
    exe, asm = _build_win64(tmp_path, "s20_sock", src)
    assert "WS2_32.DLL" in asm
    proc = subprocess.Popen(
        [str(exe)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    )
    try:
        time.sleep(0.5)
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/ping", timeout=3) as r:
            assert r.status == 200
            assert json.loads(r.read().decode("utf-8")) == {"ok": True, "got_get": True}
        _out, err = proc.communicate(timeout=4)
        assert proc.returncode == 0, err
    finally:
        if proc.poll() is None:
            proc.kill()


def test_stage20_stdlib_linux64_cross_compile() -> None:
    src = """
import argparse
import datetime
import html
import ipaddress
import shutil
import socket
import urllib.parse

def main() -> None:
    print(html.escape("<ok>"), urllib.parse.quote("a b"), str(ipaddress.ip_address("10.0.0.1")))
    print(datetime.date(2026, 1, 1).isoformat(), shutil.which("sh"))
    p = argparse.ArgumentParser("l64")
    p.add_argument("--n", type_name="int", default_int=1)
    ns = p.parse_args(["--n=5"])
    print(ns.get_int("n"))
    s = socket.socket()
    s.bind(("127.0.0.1", 8080))
    s.close()
"""
    _, emit_res = compile_to_asm(
        src, filename="s20_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "_rt_tcp_listen:" in emit_res.asm
    assert "syscall" in emit_res.asm


def _smoke_gui_close(exe: Path) -> None:
    data = exe.read_bytes()
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    subsys = struct.unpack_from("<H", data, pe + 24 + 68)[0]
    assert subsys == 2
    assert exe.stat().st_size < 512 * 1024

    proc = subprocess.Popen([str(exe)])
    try:
        time.sleep(0.9)
        assert proc.poll() is None
        u32 = ctypes.WinDLL("user32")
        hwnd = 0
        cb_type = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

        def _find(h: int, _lp: int) -> bool:
            nonlocal hwnd
            pid = ctypes.c_ulong(0)
            u32.GetWindowThreadProcessId(ctypes.c_void_p(h), ctypes.byref(pid))
            if pid.value == proc.pid and u32.IsWindowVisible(ctypes.c_void_p(h)):
                hwnd = h
                return False
            return True

        u32.EnumWindows(cb_type(_find), 0)
        assert hwnd != 0
        u32.PostMessageW(ctypes.c_void_p(hwnd), 0x0010, 0, 0)  # WM_CLOSE
        assert proc.wait(timeout=4) == 0
    finally:
        if proc.poll() is None:
            proc.kill()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
@pytest.mark.parametrize("pkg", ["PyQt6", "PySide6"])
def test_qt6_expanded_widgets_win64(tmp_path: Path, pkg: str) -> None:
    sig_name = "pyqtSignal" if pkg == "PyQt6" else "Signal"
    src = f"""
import sys
from {pkg}.QtCore import QByteArray, QEvent, QStandardPaths, Qt, QUrl, {sig_name}
from {pkg}.QtGui import (
    QAction,
    QColor,
    QDesktopServices,
    QKeySequence,
    QPainter,
    QPixmap,
    QShortcut,
    QSyntaxHighlighter,
    QTextCharFormat,
)
from {pkg}.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QDialog,
    QFileDialog,
    QGroupBox,
    QHeaderView,
    QInputDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QPlainTextEdit,
    QScrollArea,
    QSplitter,
    QStackedWidget,
    QTabBar,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QToolButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

class ExpandedWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("{pkg} Expanded Stage 20")
        self.resize(840, 580)
        _ba = QByteArray(b"abc")
        _ev = QEvent(QEvent.Resize)
        _loc = QStandardPaths.writableLocation(QStandardPaths.TempLocation)
        _url = QUrl.fromUserInput("example.com/path?a=1")
        _sig = {sig_name}()
        _ks = QKeySequence(QKeySequence.Copy)
        _act = QAction("Open")
        _act.setShortcut(_ks.toString())
        _act.triggered.connect(self.on_action)
        _sc = QShortcut(QKeySequence.Find)
        _sc.activated.connect(self.on_action)
        _menu = QMenu("File")
        _menu.addAction(_act)
        _pm = QPixmap(32, 32)
        _pm.fill(QColor(15, 23, 42))
        _pt = QPainter(_pm)
        _pt.setPen(QColor(59, 130, 246), 2)
        _pt.drawRect(2, 2, 28, 28)
        _pt.end()
        _fmt = QTextCharFormat()
        _fmt.setForeground(QColor(96, 165, 250))
        _hl = QSyntaxHighlighter()
        _hl.setFormat(0, 4, _fmt)
        _dlg = QDialog(None)
        _dlg.accept()
        _f = QFileDialog.getOpenFileName(None, "Open", "", "*.py")
        _inp = QInputDialog.getText(None, "Input", "Name", "demo")
        _ok_u = QDesktopServices.openUrl(_url)

        tabs = QTabWidget()
        tabs.currentChanged.connect(self.on_tab)

        page1 = QWidget()
        p1_lay = QVBoxLayout(page1)
        gb = QGroupBox("Workspace")
        gb_lay = QVBoxLayout(gb)
        tb = QToolButton()
        tb.setText("Refresh")
        tb.clicked.connect(self.on_action)
        gb_lay.addWidget(tb)
        splitter = QSplitter(Qt.Horizontal)
        lst = QListWidget()
        lst.setSelectionMode(QAbstractItemView.SingleSelection)
        lst.addItem("alpha")
        lst.addItemObj(QListWidgetItem("beta"))
        lst.itemClicked.connect(self.on_action)
        splitter.addWidget(lst)
        tbl = QTableWidget(2, 2)
        tbl.setHorizontalHeaderLabels(["Key", "Value"])
        tbl.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        tbl.setItem(0, 0, QTableWidgetItem("host"))
        tbl.setCellText(0, 1, "127.0.0.1")
        tbl.setCellText(1, 0, "url")
        tbl.setCellText(1, 1, _url.host())
        splitter.addWidget(tbl)
        gb_lay.addWidget(splitter)
        p1_lay.addWidget(gb)

        tbar = QTabBar()
        tbar.addTab("Main")
        tbar.addTab("Details")
        p1_lay.addWidget(tbar)
        tabs.addTab(page1, "Overview")

        page2 = QWidget()
        p2_lay = QVBoxLayout(page2)
        tree = QTreeWidget()
        tree.setHeaderLabels(["Nodes"])
        root_it = QTreeWidgetItem("root")
        root_it.addChild(QTreeWidgetItem("child-1"))
        tree.addTopLevelItem(root_it)
        p2_lay.addWidget(tree)
        ed = QPlainTextEdit("Notes: " + _loc)
        p2_lay.addWidget(ed)
        scroll = QScrollArea()
        stack = QStackedWidget()
        stack.addWidget(QLabel("Stacked page 0"))
        scroll.setWidget(stack)
        p2_lay.addWidget(scroll)
        tabs.addTab(page2, "Tree & Logs")

        self.setCentralWidget(tabs)
        self.statusBar().showMessage("Ready")

    def on_action(self) -> None:
        self.statusBar().showMessage("Action triggered")

    def on_tab(self) -> None:
        self.statusBar().showMessage("Tab switched")

def main() -> None:
    app = QApplication(sys.argv)
    win = ExpandedWindow()
    win.show()
    app.run_widget(win)

if __name__ == "__main__":
    main()
"""
    exe, _ = _build_win64(tmp_path, f"s20_{pkg.lower()}_exp", src, compat=True)
    _smoke_gui_close(exe)
