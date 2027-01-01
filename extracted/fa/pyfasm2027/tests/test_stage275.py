"""Stage 275 tests: native client tcp_connect (getaddrinfo+connect / sys_connect),
binary tcp_send_bytes / tcp_recv_bytes, socket.create_connection, and real RFC 959
ftplib.FTP client tested live against an in-process loopback FTP server (including
binary NUL-byte RETR/STOR, PASV, MLSD, PWD/CWD, MKD/RMD, RNFR/RNTO, SIZE, DELE,
honest FTP_TLS rejection, and Linux64 ELF64 cross-compile).
"""

from __future__ import annotations

import os
import socket
import subprocess
import threading
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


class _MiniFTPServer:
    """Minimal RFC 959 PASV loopback server for verifying real wire compatibility."""

    def __init__(self) -> None:
        self.files: dict[str, bytes] = {
            "/hello.bin": b"ABC\x00XYZ\xff\x01",
        }
        self.dirs: set[str] = {"/"}
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(4)
        self.port: int = self.sock.getsockname()[1]
        self._stop = False
        self._thr = threading.Thread(target=self._serve, daemon=True)
        self._thr.start()

    def _serve(self) -> None:
        self.sock.settimeout(0.2)
        while not self._stop:
            try:
                conn, _ = self.sock.accept()
            except TimeoutError:
                continue
            except OSError:
                break
            threading.Thread(target=self._handle, args=(conn,), daemon=True).start()

    def _handle(self, conn: socket.socket) -> None:
        cwd = "/"
        rnfr = ""
        data_srv: socket.socket | None = None
        try:
            conn.sendall(b"220-Welcome to MiniFTP\r\n220 Ready\r\n")
            buf = b""
            while True:
                chunk = conn.recv(4096)
                if not chunk:
                    break
                buf += chunk
                while b"\n" in buf:
                    raw, buf = buf.split(b"\n", 1)
                    line = raw.decode("utf-8", "replace").rstrip("\r")
                    parts = line.split(" ", 1)
                    cmd = parts[0].upper()
                    arg = parts[1] if len(parts) > 1 else ""
                    if cmd == "USER":
                        conn.sendall(b"331 Password required\r\n")
                    elif cmd == "PASS":
                        conn.sendall(b"230 Logged in\r\n")
                    elif cmd == "TYPE":
                        conn.sendall(b"200 Type set\r\n")
                    elif cmd == "PWD":
                        conn.sendall(f'257 "{cwd}" is current directory\r\n'.encode())
                    elif cmd == "CWD":
                        nxt = arg if arg.startswith("/") else (cwd.rstrip("/") + "/" + arg)
                        if nxt in self.dirs:
                            cwd = nxt
                            conn.sendall(b"250 OK\r\n")
                        else:
                            conn.sendall(b"550 Not found\r\n")
                    elif cmd == "CDUP":
                        cwd = "/"
                        conn.sendall(b"250 OK\r\n")
                    elif cmd == "MKD":
                        tgt = arg if arg.startswith("/") else (cwd.rstrip("/") + "/" + arg)
                        self.dirs.add(tgt)
                        conn.sendall(f'257 "{tgt}" created\r\n'.encode())
                    elif cmd == "RMD":
                        tgt = arg if arg.startswith("/") else (cwd.rstrip("/") + "/" + arg)
                        self.dirs.discard(tgt)
                        conn.sendall(b"250 Removed\r\n")
                    elif cmd == "RNFR":
                        rnfr = arg if arg.startswith("/") else (cwd.rstrip("/") + "/" + arg)
                        conn.sendall(b"350 Ready\r\n")
                    elif cmd == "RNTO":
                        dst = arg if arg.startswith("/") else (cwd.rstrip("/") + "/" + arg)
                        if rnfr in self.files:
                            self.files[dst] = self.files.pop(rnfr)
                        conn.sendall(b"250 Renamed\r\n")
                    elif cmd == "DELE":
                        tgt = arg if arg.startswith("/") else (cwd.rstrip("/") + "/" + arg)
                        self.files.pop(tgt, None)
                        conn.sendall(b"250 Deleted\r\n")
                    elif cmd == "SIZE":
                        tgt = arg if arg.startswith("/") else (cwd.rstrip("/") + "/" + arg)
                        if tgt in self.files:
                            conn.sendall(f"213 {len(self.files[tgt])}\r\n".encode())
                        else:
                            conn.sendall(b"550 Not found\r\n")
                    elif cmd == "PASV":
                        if data_srv is not None:
                            data_srv.close()
                        data_srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                        data_srv.bind(("127.0.0.1", 0))
                        data_srv.listen(1)
                        dp = data_srv.getsockname()[1]
                        p1, p2 = divmod(dp, 256)
                        conn.sendall(
                            f"227 Entering Passive Mode (127,0,0,1,{p1},{p2})\r\n".encode()
                        )
                    elif cmd == "MLSD" and data_srv is not None:
                        conn.sendall(b"150 Opening data\r\n")
                        dc, _ = data_srv.accept()
                        rows: list[str] = []
                        for fp, blob in sorted(self.files.items()):
                            nm = fp.lstrip("/")
                            rows.append(f"type=file;size={len(blob)}; {nm}\r\n")
                        dc.sendall("".join(rows).encode("utf-8"))
                        dc.close()
                        data_srv.close()
                        data_srv = None
                        conn.sendall(b"226 Transfer complete\r\n")
                    elif cmd == "RETR" and data_srv is not None:
                        tgt = arg if arg.startswith("/") else (cwd.rstrip("/") + "/" + arg)
                        conn.sendall(b"150 Opening binary\r\n")
                        dc, _ = data_srv.accept()
                        dc.sendall(self.files.get(tgt, b""))
                        dc.close()
                        data_srv.close()
                        data_srv = None
                        conn.sendall(b"226 Complete\r\n")
                    elif cmd == "STOR" and data_srv is not None:
                        tgt = arg if arg.startswith("/") else (cwd.rstrip("/") + "/" + arg)
                        conn.sendall(b"150 Ready for data\r\n")
                        dc, _ = data_srv.accept()
                        chunks: list[bytes] = []
                        while True:
                            part = dc.recv(4096)
                            if not part:
                                break
                            chunks.append(part)
                        self.files[tgt] = b"".join(chunks)
                        dc.close()
                        data_srv.close()
                        data_srv = None
                        conn.sendall(b"226 Stored\r\n")
                    elif cmd == "QUIT":
                        conn.sendall(b"221 Bye\r\n")
                        return
                    else:
                        conn.sendall(b"502 Not implemented\r\n")
        finally:
            if data_srv is not None:
                data_srv.close()
            conn.close()

    def close(self) -> None:
        self._stop = True
        self.sock.close()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage275_live_tcp_connect_and_rfc959_ftp_win64(tmp_path: Path) -> None:
    srv = _MiniFTPServer()
    try:
        src = f"""
import ftplib
import socket


def main() -> None:
    c: socket.socket = socket.create_connection(("localhost", {srv.port}))
    banner: bytes = c.recv(256)
    print("BANNER", banner.startswith(b"220-"))
    c.sendall(b"QUIT\\r\\n")
    bye: bytes = c.recv(128)
    print("BYE", bye.startswith(b"221"))
    c.close()

    ftp: ftplib.FTP = ftplib.FTP()
    w: str = ftp.connect("127.0.0.1", {srv.port})
    print("MULTI", "Ready" in w)
    ftp.login("alice", "secret")
    print("PWD", ftp.pwd())
    print("SIZE", ftp.size("/hello.bin"))
    got: bytes = ftp.retrbinary_bytes("RETR /hello.bin")
    print("RETR", len(got), got.hex())
    ftp.storbinary_bytes("STOR /up.bin", b"P\\x00Q\\xfe")
    items: list[tuple[str, dict[str, str]]] = ftp.mlsd_list()
    print("MLSD", len(items), items[0][0], items[1][0], items[1][1].get("size", ""))
    ftp.rename("/up.bin", "/moved.bin")
    print("REN_SIZE", ftp.size("/moved.bin"))
    ftp.mkd("/sub")
    ftp.cwd("/sub")
    print("CWD", ftp.pwd())
    ftp.cwd("..")
    ftp.rmd("/sub")
    ftp.delete("/moved.bin")
    ftp.quit()

    tls: ftplib.FTP_TLS = ftplib.FTP_TLS()
    try:
        tls.auth()
        print("TLS_NOERR")
    except OSError:
        print("TLS_REJECTED")


if __name__ == "__main__":
    main()
"""
        entry = tmp_path / "s275_ftp.py"
        exe = tmp_path / "s275_ftp.exe"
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
            "BANNER True",
            "BYE True",
            "MULTI True",
            "PWD /",
            "SIZE 9",
            "RETR 9 4142430058595aff01",
            "MLSD 2 hello.bin up.bin 4",
            "REN_SIZE 4",
            "CWD /sub",
            "TLS_REJECTED",
        ]
        assert list(srv.files.keys()) == ["/hello.bin"]
    finally:
        srv.close()


def test_stage275_linux64_tcp_connect_and_ftplib_cross_compile() -> None:
    src = """
import ftplib
import socket


def main() -> None:
    s: socket.socket = socket.create_connection(("127.0.0.1", 21))
    b: bytes = s.recv(64)
    s.sendall(b"QUIT\\r\\n")
    s.close()
    f: ftplib.FTP = ftplib.FTP()
    print(len(b), len(f.pwd()))
"""
    _ir, res = compile_to_asm(src, target="linux64", sdk_path=SDK_DIR, compat=False)
    assert "format ELF64" in res.asm
    assert "_rt_tcp_connect" in res.asm
    assert "_rt_tcp_recv_bytes" in res.asm
    assert "_rt_tcp_send_bytes" in res.asm
