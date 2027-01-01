"""Stage 21 tests: requests (local loopback, zero external API calls), bs4, pygments, CTk tabs."""

from __future__ import annotations

import ctypes
import gzip
import http.server
import json
import os
import struct
import subprocess
import threading
import time
import urllib.parse
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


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
def test_requests_loopback_get_post_gzip_and_404(tmp_path: Path) -> None:
    class _Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, _fmt: str, *_args: object) -> None:
            return

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            qs = urllib.parse.parse_qs(parsed.query)
            if parsed.path == "/search/advanced":
                payload = {
                    "items": [{"question_id": 42, "title": "Pure FASM"}],
                    "site": qs.get("site", [""])[0],
                    "q": qs.get("q", [""])[0],
                    "hdr": self.headers.get("X-Test-Hdr", ""),
                    "quota_remaining": 299,
                }
                raw = json.dumps(payload).encode("utf-8")
                ae = self.headers.get("Accept-Encoding", "")
                if "gzip" in ae.lower():
                    body = gzip.compress(raw)
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Encoding", "gzip")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                else:
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                return
            err = json.dumps({"error_message": "not found"}).encode("utf-8")
            self.send_response(404)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(err)))
            self.end_headers()
            self.wfile.write(err)

        def do_POST(self) -> None:
            n = int(self.headers.get("Content-Length", "0"))
            data = self.rfile.read(n)
            self.send_response(201)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    srv = http.server.HTTPServer(("127.0.0.1", 0), _Handler)
    port = int(srv.server_address[1])
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        src = f"""
import requests

def main() -> None:
    sess = requests.Session()
    sess.headers["X-Test-Hdr"] = "ok-hdr"
    sess.headers["Accept-Encoding"] = "gzip, deflate"
    r1 = sess.get(
        "http://127.0.0.1:{port}/search/advanced",
        params={{"site": "stackoverflow", "q": "python"}},
        timeout=5,
    )
    print("r1", r1.status_code, r1.ok, r1.reason, "Pure FASM" in r1.text, "ok-hdr" in r1.text)
    r2 = sess.get("http://127.0.0.1:{port}/missing", timeout=5)
    print("r2", r2.status_code, r2.ok, "not found" in r2.text)
    r3 = sess.post("http://127.0.0.1:{port}/echo", data="hello-post", timeout=5)
    print("r3", r3.status_code, r3.text)

if __name__ == "__main__":
    main()
"""
        exe, asm = _build_win64(tmp_path, "s21_req", src)
        assert "WININET.DLL" in asm
        proc = subprocess.run(
            [str(exe)], capture_output=True, text=True, encoding="utf-8", timeout=15, check=False
        )
        assert proc.returncode == 0, proc.stderr
        lines = proc.stdout.strip().splitlines()
        assert lines[0] == "r1 200 True OK True True"
        assert lines[1] == "r2 404 False True"
        assert lines[2] == "r3 201 hello-post"
    finally:
        srv.shutdown()
        srv.server_close()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_bs4_html_parsing_stackoverflow_snippet(tmp_path: Path) -> None:
    src = """
from bs4 import BeautifulSoup, NavigableString

def main() -> None:
    raw: str = (
        '<p>Use <strong>async</strong> &mdash; see '
        '<a href="https://example.com?a=1&amp;b=2">docs</a>&#x27;s guide.</p>'
        '<!-- ignore -->'
        '<pre><code>x = 1</code></pre>'
    )
    soup = BeautifulSoup(raw, "html.parser")
    link = soup.find("a")
    href: str = link.get("href", "") if link is not None else ""
    for tag in soup.find_all_tags(["pre", "code"]):
        tag.decompose()
    parts: list[str] = [p for p in soup.get_text().split(" ") if len(p) > 0]
    txt: str = " ".join(parts)
    ns = NavigableString("  hi  ")
    print("href", href)
    print("txt", txt)
    print("ns", ns.strip())

if __name__ == "__main__":
    main()
"""
    exe, _ = _build_win64(tmp_path, "s21_bs4", src)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert lines[0] == "href https://example.com?a=1&b=2"
    assert lines[1] == "txt Use async — see docs's guide."
    assert lines[2] == "ns hi"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_pygments_lexers_and_tokenize(tmp_path: Path) -> None:
    src = """
from pygments import lex
from pygments.lexers import TextLexer, get_lexer_by_name, guess_lexer
from pygments.token import Token

def main() -> None:
    py_lex = get_lexer_by_name("py")
    toks = lex("def f(): # hi\\n    return 42", py_lex)
    has_kw: bool = False
    has_num: bool = False
    has_com: bool = False
    for tk, tv in toks:
        if tk == Token.Keyword and tv == "def":
            has_kw = True
        elif tk == Token.Number and tv == "42":
            has_num = True
        elif tk == Token.Comment_Single and tv == "# hi":
            has_com = True
    gl = guess_lexer("SELECT id FROM users WHERE id = 1")
    tl = TextLexer()
    print(py_lex.name, has_kw, has_num, has_com, gl.name, tl.name)

if __name__ == "__main__":
    main()
"""
    exe, _ = _build_win64(tmp_path, "s21_pyg", src)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "Python True True True SQL Text"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_queue_threading_traceback_webbrowser_win64(tmp_path: Path) -> None:
    src = """
import queue
import threading
import traceback
import webbrowser

def main() -> None:
    q = queue.Queue()
    q.put("first")
    q.put("second")
    lk = threading.Lock()
    a1: bool = lk.acquire()
    a2: bool = lk.acquire()
    lk.release()
    th = threading.Thread("worker", True)
    th.start()
    print(
        q.qsize(),
        q.get_nowait(),
        q.get(),
        q.empty(),
        a1,
        a2,
        lk.locked(),
        len(traceback.format_exc()),
    )
    if False:
        webbrowser.open("https://example.com")

if __name__ == "__main__":
    main()
"""
    exe, asm = _build_win64(tmp_path, "s21_misc", src)
    assert "ShellExecuteW" in asm
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "2 first second True True False False 0"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_ctk_tabview_scrollable_scrollbar_win64(tmp_path: Path) -> None:
    src = """
import customtkinter as ctk

def main() -> None:
    ctk.set_appearance_mode("Dark")
    ctk.set_default_color_theme("blue")
    app = ctk.CTk()
    app.title("CTk Stage 21")
    app.geometry("640x440")
    tv = ctk.CTkTabview(app, 600, 380)
    t1 = tv.add("English")
    t2 = tv.add("Russian")
    sf = ctk.CTkScrollableFrame(t1, 560, 300)
    sb = ctk.CTkScrollbar(t1, "vertical", 12, 240)
    sb.set(0.1, 0.5)
    lbl = ctk.CTkLabel(sf, "Mode: " + ctk.get_appearance_mode())
    lbl.pack(pady=8)
    sf.pack(pady=6)
    sb.pack(pady=6)
    lbl2 = ctk.CTkLabel(t2, "Вкладка RU")
    lbl2.pack(pady=8)
    tv.pack(pady=10)
    app.mainloop()

if __name__ == "__main__":
    main()
"""
    exe, _ = _build_win64(tmp_path, "s21_ctk_tabs", src, compat=True)
    data = exe.read_bytes()
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    subsys = struct.unpack_from("<H", data, pe + 24 + 68)[0]
    assert subsys == 2
    assert exe.stat().st_size < 512 * 1024
    proc = subprocess.Popen([str(exe)])
    try:
        time.sleep(0.8)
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
        u32.PostMessageW(ctypes.c_void_p(hwnd), 0x0010, 0, 0)
        assert proc.wait(timeout=4) == 0
    finally:
        if proc.poll() is None:
            proc.kill()


def test_stage21_linux64_cross_compile() -> None:
    src = """
from bs4 import BeautifulSoup
from pygments import lex
from pygments.lexers import get_lexer_by_name
import queue
import requests
import threading
import traceback
import webbrowser

def main() -> None:
    soup = BeautifulSoup("<p>hi</p>")
    print(soup.get_text())
    print(len(lex("def a(): pass", get_lexer_by_name("py"))))
    q = queue.Queue()
    q.put("x")
    lk = threading.Lock()
    print(q.get(), lk.acquire(), len(traceback.format_exc()), webbrowser.open("https://example.com"))
    if False:
        requests.get("https://example.com")
"""
    _, emit_res = compile_to_asm(
        src, filename="s21_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "_rt_http_request:" in emit_res.asm
    assert "_rt_browser_open:" in emit_res.asm
