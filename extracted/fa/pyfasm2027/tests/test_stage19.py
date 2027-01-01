"""Stage 19 tests: pygame/CTk fixes, pure-FASM FastAPI (live TCP + TestClient), and Qt6."""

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
def test_pygame_fixes_draw_transform_mixer_utf8(tmp_path: Path) -> None:
    src = """
import array
import math
import pygame
from pygame._core import chr_utf8

def main() -> None:
    surf = pygame.Surface((40, 40), pygame.SRCALPHA)
    pygame.draw.line_rgba(surf, (200, 100, 50, 128), (0, 0), (20, 20), 1)
    r, g, b, a = surf.get_at_rgba(10, 10)
    # Alpha must be preserved (128), not forced to 255!
    print("diag", r, g, b, a)
    pygame.draw.polygon_rgba(surf, (10, 200, 30, 100), [(5, 30), (15, 30), (10, 38)], 1)
    pr, pg, pb, pa = surf.get_at_rgba(10, 30)
    print("poly", pr, pg, pb, pa)
    fl = pygame.transform.flip(surf, True, False)
    rz = pygame.transform.rotozoom(surf, 0.0, 0.5)
    cp = surf.copy()
    print("sz", fl.width, fl.height, rz.width, rz.height, cp.width, cp.height)
    r1 = pygame.Rect(0, 0, 20, 20)
    r2 = pygame.Rect(5, 5, 10, 10)
    r3 = r1.union(pygame.Rect(10, 10, 20, 20))
    cl = pygame.Rect(-5, 30, 8, 8).clamp(r1)
    print("rect", r1.contains(r2), r3.w, r3.h, cl.x, cl.y)
    buf = array.array("h")
    i: int = 0
    while i < 100:
        buf.append(int(math.sin(2.0 * math.pi * 440.0 * i / 44100.0) * 10000))
        i += 1
    snd = pygame.mixer.Sound(buffer=buf)
    orig_len: int = len(snd.wav_data)
    snd.set_volume(0.5)
    snd.stop()
    pygame.mixer.stop()
    print("snd", orig_len, len(snd.wav_data), snd.get_volume())
    print("utf8", chr_utf8(65), chr_utf8(1071), chr_utf8(916), chr_utf8(178))

if __name__ == "__main__":
    main()
"""
    exe, asm = _build_win64(tmp_path, "s19_pg", src)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert lines[0] == "diag 200 100 50 128"
    assert lines[1] == "poly 10 200 30 100"
    assert lines[2] == "sz 40 40 20 20 40 40"
    assert lines[3] == "rect True 30 30 0 12"
    assert lines[4] == "snd 244 244 0.5"
    assert lines[5] == "utf8 A Я Δ ²"
    assert "call    _rt_pg_surf_free" in asm


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_customtkinter_extended_widgets_compile(tmp_path: Path) -> None:
    src = """
import customtkinter as ctk

def main() -> None:
    bv = ctk.BooleanVar(True)
    iv = ctk.IntVar(42)
    dv = ctk.DoubleVar(0.5)
    app = ctk.CTk()
    app.title("CTk Extended")
    app.geometry("640x480")
    chk = ctk.CTkCheckBox(app, text="Enable", checked=bv.get())
    sw = ctk.CTkSwitch(app, text="Dark")
    sw.select()
    sl = ctk.CTkSlider(app, from_=0.0, to=100.0, value=float(iv.get()))
    pb = ctk.CTkProgressBar(app)
    pb.set(dv.get())
    om = ctk.CTkOptionMenu(app, values=["Alpha", "Beta"])
    om.set("Beta")
    ent = ctk.CTkEntry(app)
    ent.insert(0, "Привет")
    tb = ctk.CTkTextbox(app)
    tb.insert("1.0", "Line1")
    print(chk.get(), sw.get(), sl.get(), pb.get(), om.get(), ent.get(), tb.get())

if __name__ == "__main__":
    main()
"""
    exe, asm = _build_win64(tmp_path, "s19_ctk", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "1 1 42.0 0.5 Beta Привет Line1"
    assert "_rt_pg_surf_free" in asm


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_fastapi_testclient_and_live_tcp_server(tmp_path: Path) -> None:
    port = _free_port()
    src = f"""
from fastapi import FastAPI, HTTPException, TestClient
from fastapi.responses import HTMLResponse, PlainTextResponse
from pydantic import BaseModel
import uvicorn

class Item(BaseModel):
    name: str
    price: int

app = FastAPI(title="PyFASM API", version="1.0.0", description="Pure FASM REST")

@app.get("/health")
def health() -> dict[str, str]:
    return {{"status": "ok"}}

@app.get("/items/{{item_id}}")
async def read_item(item_id: int, q: str = "") -> dict[str, str]:
    if item_id <= 0:
        raise HTTPException(status_code=404, detail="item missing")
    return {{"id": str(item_id), "q": q}}

@app.post("/items")
def create_item(item: Item) -> Item:
    return item

@app.get("/hello")
def hello() -> HTMLResponse:
    return HTMLResponse("<h1>Hi</h1>", 200)

def main() -> None:
    client = TestClient(app)
    r1 = client.get("/health")
    r2 = client.get("/items/7?q=fast")
    r3 = client.get("/items/0")
    r4 = client.post("/items", '{{"name": "bolt", "price": 12}}')
    r5 = client.get("/openapi.json")
    print(r1.status_code, r1.text)
    print(r2.status_code, r2.text)
    print(r3.status_code, r3.text)
    print(r4.status_code, r4.text)
    print(r5.status_code, "PyFASM API" in r5.text)
    uvicorn.run(app, host="127.0.0.1", port={port}, max_requests=3)

if __name__ == "__main__":
    main()
"""
    exe, asm = _build_win64(tmp_path, "s19_api", src, compat=True)
    assert "WS2_32.DLL" in asm
    assert exe.stat().st_size < 512 * 1024

    proc = subprocess.Popen(
        [str(exe)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    )
    try:
        # Give Winsock2 listener a moment to bind.
        time.sleep(0.6)
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=3) as resp1:
            assert resp1.status == 200
            assert json.loads(resp1.read().decode("utf-8")) == {"status": "ok"}

        with urllib.request.urlopen(
            f"http://127.0.0.1:{port}/items/42?q=pure_fasm", timeout=3
        ) as resp2:
            assert resp2.status == 200
            assert json.loads(resp2.read().decode("utf-8")) == {"id": "42", "q": "pure_fasm"}

        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/items",
            data=json.dumps({"name": "nut", "price": 9}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=3) as resp3:
            assert resp3.status == 200
            assert json.loads(resp3.read().decode("utf-8")) == {"name": "nut", "price": 9}

        out, err = proc.communicate(timeout=5)
        assert proc.returncode == 0, err
        lines = out.strip().splitlines()
        assert lines[0] == '200 {"status": "ok"}'
        assert lines[1] == '200 {"id": "7", "q": "fast"}'
        assert lines[2] == '404 {"detail": "item missing"}'
        assert lines[3] == '200 {"name": "bolt", "price": 12}'
        assert lines[4] == "200 True"
    finally:
        if proc.poll() is None:
            proc.kill()


def test_fastapi_linux64_cross_compile() -> None:
    src = """
from fastapi import FastAPI
import uvicorn

app = FastAPI(title="Linux API")

@app.get("/ping")
def ping() -> dict[str, str]:
    return {"pong": "1"}

def main() -> None:
    uvicorn.run(app, host="127.0.0.1", port=8080, max_requests=1)
"""
    _, emit_res = compile_to_asm(
        src, filename="s19_api_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=True
    )
    assert "_rt_tcp_listen:" in emit_res.asm
    assert "syscall" in emit_res.asm


def _smoke_gui_close(exe: Path) -> None:
    with exe.open("rb") as f:
        data = f.read()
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
def test_qt6_gui_standalone_win64(tmp_path: Path, pkg: str) -> None:
    src = f"""
import sys
from {pkg}.QtCore import Qt, QTimer
from {pkg}.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QSlider,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

class DemoWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("{pkg} Pure FASM")
        self.resize(640, 480)
        central = QWidget()
        lay = QVBoxLayout(central)
        self.lbl = QLabel("Привет Qt6!")
        self.lbl.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.lbl)
        self.edit = QLineEdit("hello")
        self.edit.textChanged.connect(lambda t: self.lbl.setText(t))
        lay.addWidget(self.edit)
        row = QHBoxLayout()
        btn = QPushButton("Click")
        btn.clicked.connect(self.on_click)
        row.addWidget(btn)
        chk = QCheckBox("Enabled")
        chk.setChecked(True)
        row.addWidget(chk)
        rad = QRadioButton("Mode A")
        rad.setChecked(True)
        row.addWidget(rad)
        lay.addLayout(row)
        sl = QSlider(Qt.Horizontal)
        sl.setValue(40)
        lay.addWidget(sl)
        pb = QProgressBar()
        pb.setValue(65)
        lay.addWidget(pb)
        cb = QComboBox()
        cb.addItem("One")
        cb.addItem("Two")
        lay.addWidget(cb)
        sp = QSpinBox()
        sp.setRange(0, 10)
        sp.setValue(3)
        lay.addWidget(sp)
        te = QTextEdit("Notes")
        lay.addWidget(te)
        self.setCentralWidget(central)
        self.statusBar().showMessage("Ready")

    def on_click(self) -> None:
        self.lbl.setText("Clicked!")

def main() -> None:
    app = QApplication(sys.argv)
    win = DemoWindow()
    win.show()
    app.run_widget(win)

if __name__ == "__main__":
    main()
"""
    exe, _ = _build_win64(tmp_path, f"s19_{pkg.lower()}", src, compat=True)
    _smoke_gui_close(exe)
