"""An HTTP CONNECT proxy that can simulate an outage.

While the file DOWN_FILE exists, the proxy cuts every open tunnel and answers
new CONNECTs according to MODE: 'refuse' closes at once, 'hang' never answers.

usage: python -m tests.load.sender.outage_proxy PORT DOWN_FILE MODE
"""

from __future__ import annotations

import os
import socket
import sys
import threading
import time

port, down_file, mode = int(sys.argv[1]), sys.argv[2], sys.argv[3]
tunnels: set[socket.socket] = set()
lock = threading.Lock()


def down() -> bool:
    return os.path.exists(down_file)


def pump(a: socket.socket, b: socket.socket) -> None:
    try:
        while True:
            data = a.recv(65536)
            if not data:
                break
            b.sendall(data)
    except OSError:
        pass
    finally:
        for s in (a, b):
            try:
                s.close()
            except OSError:
                pass


def handle(c: socket.socket) -> None:
    head = b""
    while b"\r\n\r\n" not in head:
        chunk = c.recv(4096)
        if not chunk:
            c.close()
            return
        head += chunk
    if down():
        if mode == "hang":
            while down():
                time.sleep(0.2)
        c.close()
        return
    host, _, p = head.split()[1].decode().partition(":")
    u = socket.create_connection((host, int(p or 443)), timeout=10)
    u.settimeout(None)
    c.sendall(b"HTTP/1.1 200 Connection established\r\n\r\n")
    with lock:
        tunnels.update((c, u))
    threading.Thread(target=pump, args=(c, u), daemon=True).start()
    threading.Thread(target=pump, args=(u, c), daemon=True).start()


def cutter() -> None:
    while True:
        if down():
            with lock:
                for s in list(tunnels):
                    try:
                        s.shutdown(socket.SHUT_RDWR)
                        s.close()
                    except OSError:
                        pass
                tunnels.clear()
        time.sleep(0.1)


threading.Thread(target=cutter, daemon=True).start()
srv = socket.socket()
srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind(("127.0.0.1", port))
srv.listen(128)
print("proxy ready", flush=True)
while True:
    conn, _ = srv.accept()
    threading.Thread(target=handle, args=(conn,), daemon=True).start()
