"""Stage 91 tests: JSON \\uXXXX/surrogates, WinINet raw-gzip fallback, SDK json_fast/net_https."""

from __future__ import annotations

import gzip
import http.server
import json
import os
import struct
import subprocess
import threading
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
def test_json_unicode_surrogate_and_bf_escapes_win64(tmp_path: Path) -> None:
    src = r'''
import json

def main() -> None:
    raw: str = '{"t":"\\u041f\\u0440\\u0438\\u0432\\u0435\\u0442 \\uD83D\\uDE00","b":"x\\by\\fz"}'
    doc = json.loads(raw)
    t: str = doc.get_str("t", "")
    b: str = doc.get_str("b", "")
    print(t, len(b), ord(b[1]), ord(b[3]))

if __name__ == "__main__":
    main()
'''
    exe, _ = _build_win64(tmp_path, "s91_json_u", src)
    proc = subprocess.run(
        [str(exe)], capture_output=True, text=True, encoding="utf-8", check=False
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "Привет 😀 5 8 12"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_requests_raw_gzip_stackoverflow_mock_win64(tmp_path: Path) -> None:
    """Offline loopback test mimicking StackExchange v2.3 (zero live API calls)."""
    payload = {
        "items": [
            {
                "question_id": 765398,
                "score": 42,
                "is_answered": True,
                "owner": {
                    "display_name": "Анна",
                    "link": "https://ru.stackoverflow.com/users/99",
                },
                "link": "https://ru.stackoverflow.com/questions/765398",
                "title": "Python \u041f\u0440\u0438\u0432\u0435\u0442 &#x2713; \uD83D\uDE00",
                "body": '<p>Fake "score": 999</p>',
            }
        ],
        "quota_remaining": 297,
        "quota_max": 300,
    }
    raw_gz = gzip.compress(json.dumps(payload, ensure_ascii=True).encode("utf-8"))
    err_gz = gzip.compress(
        json.dumps({"error_message": "throttle_violation", "backoff": 15}).encode("utf-8")
    )

    class _Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, _fmt: str, *_args: object) -> None:
            return

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path == "/2.3/search/advanced":
                qs = urllib.parse.parse_qs(parsed.query)
                if qs.get("q", [""])[0] == "limit":
                    self.send_response(429)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(err_gz)))
                    self.end_headers()
                    self.wfile.write(err_gz)
                    return
                # Intentionally omit Content-Encoding header to force 0x1F 0x8B fallback!
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw_gz)))
                self.end_headers()
                self.wfile.write(raw_gz)
                return
            self.send_response(404)
            self.end_headers()

    srv = http.server.HTTPServer(("127.0.0.1", 0), _Handler)
    port = int(srv.server_address[1])
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        src = f"""
import html
import json
import requests

def main() -> None:
    sess = requests.Session()
    sess.headers["Accept-Encoding"] = "gzip, deflate"
    r1 = sess.get(
        "http://127.0.0.1:{port}/2.3/search/advanced",
        params={{"site": "ru.stackoverflow", "q": "python"}},
        timeout=5,
    )
    doc = r1.json()
    item = doc.get("items").at(0)
    owner = item.get_obj("owner")
    print(
        r1.status_code,
        doc.get_int("quota_remaining", 0),
        item.get_int("score", 0),
        item.get_bool("is_answered", False),
        owner.get_str("display_name", ""),
        item.get_str("link", ""),
        html.unescape(item.get_str("title", "")),
    )
    r2 = sess.get(
        "http://127.0.0.1:{port}/2.3/search/advanced",
        params={{"site": "stackoverflow", "q": "limit"}},
        timeout=5,
    )
    err = json.loads(r2.text)
    print(r2.status_code, r2.ok, err.get_int("backoff", 0), err.get_str("error_message", ""))

if __name__ == "__main__":
    main()
"""
        exe, asm = _build_win64(tmp_path, "s91_req_gz", src)
        assert "FasmZlibInflateGzip" in asm
        proc = subprocess.run(
            [str(exe)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
            check=False,
        )
        assert proc.returncode == 0, proc.stderr
        lines = proc.stdout.strip().splitlines()
        assert lines[0] == (
            "200 297 42 True Анна https://ru.stackoverflow.com/questions/765398 "
            "Python Привет ✓ 😀"
        )
        assert lines[1] == "429 False 15 throttle_violation"
    finally:
        srv.shutdown()
        srv.server_close()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_sdk_json_fast_and_net_https_depth_aware(tmp_path: Path) -> None:
    """Direct FASM test of SDK json_fast.inc (depth-aware + \\uXXXX) & net_https.inc."""
    payload = {
        "items": [
            {
                "score": 42,
                "is_answered": True,
                "owner": {"link": "https://so.example/users/1"},
                "link": "https://so.example/questions/777",
                "title": "OK \u041f\u0440\u0438\u0432\u0435\u0442 \uD83D\uDE00",
                "body": 'fake "score": 999',
            }
        ],
        "quota_remaining": 299,
    }
    gz_body = gzip.compress(json.dumps(payload, ensure_ascii=True).encode("utf-8"))

    class _H(http.server.BaseHTTPRequestHandler):
        def log_message(self, _fmt: str, *_args: object) -> None:
            return

        def do_GET(self) -> None:
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(gz_body)))
            self.end_headers()
            self.wfile.write(gz_body)

    srv = http.server.HTTPServer(("127.0.0.1", 0), _H)
    port = int(srv.server_address[1])
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        out_bin = (tmp_path / "res.bin").as_posix()
        asm_src = f"""
format PE64 console
entry start
include 'win64a.inc'
include 'zlib_fast.inc'
include 'json_fast.inc'
include 'net_https.inc'

section '.text' code readable executable
start:
    sub rsp, 40
    lea rcx, [url]
    xor edx, edx
    lea r8, [rawBuf]
    mov r9, 65536
    sub rsp, 48
    mov qword [rsp+32], 5000
    lea rax, [stCode]
    mov [rsp+40], rax
    call HttpGetEx
    add rsp, 48
    mov [rawLen], rax

    lea rcx, [rawBuf]
    mov rdx, [rawLen]
    lea r8, [outBuf]
    mov r9, 65535
    sub rsp, 48
    lea rax, [outLen]
    mov [rsp+32], rax
    call HttpMaybeGunzip
    add rsp, 48
    mov [gzRc], eax
    mov rax, [outLen]
    mov byte [outBuf + rax], 0

    lea rcx, [outBuf]
    lea rdx, [kQuota]
    mov r8, -1
    call JsonGetInt
    mov [vQuota], rax

    lea rcx, [outBuf]
    lea rdx, [kItems]
    call JsonFindKey
    mov rcx, rax
    call JsonArrayFirst
    mov rbx, rax

    mov rcx, rbx
    lea rdx, [kScore]
    mov r8, -1
    call JsonGetInt
    mov [vScore], rax

    mov rcx, rbx
    lea rdx, [kAns]
    mov r8, -1
    call JsonGetBool
    mov [vAns], rax

    mov rcx, rbx
    lea rdx, [kLink]
    lea r8, [sLink]
    mov r9, 128
    call JsonGetStr

    mov rcx, rbx
    lea rdx, [kTitle]
    lea r8, [sTitle]
    mov r9, 128
    call JsonGetStr

    invoke CreateFileA, outFile, 40000000h, 0, 0, 2, 80h, 0
    mov rbx, rax
    invoke WriteFile, rbx, stCode, 4, wr, 0
    invoke WriteFile, rbx, gzRc, 4, wr, 0
    invoke WriteFile, rbx, vQuota, 8, wr, 0
    invoke WriteFile, rbx, vScore, 8, wr, 0
    invoke WriteFile, rbx, vAns, 8, wr, 0
    invoke WriteFile, rbx, sLink, 64, wr, 0
    invoke WriteFile, rbx, sTitle, 64, wr, 0
    invoke CloseHandle, rbx
    invoke ExitProcess, 0

section '.data' data readable writeable
url     db 'http://127.0.0.1:{port}/gz', 0
outFile db '{out_bin}', 0
kQuota  db 'quota_remaining', 0
kItems  db 'items', 0
kScore  db 'score', 0
kAns    db 'is_answered', 0
kLink   db 'link', 0
kTitle  db 'title', 0
stCode  dd 0
gzRc    dd 0
wr      dd 0
rawLen  dq 0
outLen  dq 0
vQuota  dq 0
vScore  dq 0
vAns    dq 0

section '.bss' readable writeable
rawBuf  rb 65536
outBuf  rb 65536
sLink   rb 128
sTitle  rb 128

section '.idata' import data readable writeable
library kernel32, 'KERNEL32.DLL', wininet, 'WININET.DLL'
import kernel32, \\
    CreateFileA, 'CreateFileA', \\
    WriteFile, 'WriteFile', \\
    CloseHandle, 'CloseHandle', \\
    ExitProcess, 'ExitProcess', \\
    GetLastError, 'GetLastError'
import wininet, \\
    InternetOpen, 'InternetOpenA', \\
    InternetSetOptionA, 'InternetSetOptionA', \\
    InternetConnectA, 'InternetConnectA', \\
    HttpOpenRequestA, 'HttpOpenRequestA', \\
    HttpSendRequestA, 'HttpSendRequestA', \\
    HttpQueryInfoA, 'HttpQueryInfoA', \\
    InternetReadFile, 'InternetReadFile', \\
    InternetCloseHandle, 'InternetCloseHandle'
"""
        asm_path = tmp_path / "s91_sdk.asm"
        exe_path = tmp_path / "s91_sdk.exe"
        asm_path.write_text(asm_src, encoding="utf-8")
        inc = f"{SDK_DIR / 'include' / 'core'};{SDK_DIR / 'include'}"
        env = dict(os.environ, INCLUDE=inc)
        comp = subprocess.run(
            [str(SDK_DIR / "bin" / "fasm.exe"), str(asm_path), str(exe_path)],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert comp.returncode == 0, comp.stdout + comp.stderr
        run = subprocess.run([str(exe_path)], timeout=10, check=False)
        assert run.returncode == 0
        data = (tmp_path / "res.bin").read_bytes()
        st, gzrc, quota, score, ans = struct.unpack_from("<iiqqq", data, 0)
        link = data[32:96].split(b"\x00")[0].decode("utf-8")
        title = data[96:160].split(b"\x00")[0].decode("utf-8")
        assert (st, gzrc, quota, score, ans) == (200, 0, 299, 42, 1)
        assert link == "https://so.example/questions/777"
        assert title == "OK Привет 😀"
    finally:
        srv.shutdown()
        srv.server_close()


def test_stage91_linux64_cross_compile() -> None:
    src = r'''
import json

def main() -> None:
    doc = json.loads('{"t":"\\u041f\\u0440\\u0438\\u0432\\u0435\\u0442"}')
    print(doc.get_str("t", ""))
'''
    _, emit_res = compile_to_asm(
        src, filename="s91_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
