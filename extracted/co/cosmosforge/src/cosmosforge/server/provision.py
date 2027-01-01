"""Issue service-owned API tokens to the account on a local Unix socket."""

from __future__ import annotations

import os
import pwd
import socket
import socketserver
import struct
from pathlib import Path

from cosmosforge import config

SOCKET_PATH = config.SERVER_ROOT / "provision.sock"


class _Handler(socketserver.StreamRequestHandler):
    def handle(self) -> None:
        try:
            credentials = self.request.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12)
            _, uid, _ = struct.unpack("3i", credentials)
            account = pwd.getpwuid(uid).pw_name
            requested = self.rfile.readline(256).decode("ascii").strip()
            if requested != account:
                self.wfile.write(b"ERROR=account mismatch\n")
                return
            token_path = config.USERS_DIR / account / "token"
            token_path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            token_path.parent.chmod(0o700)
            try:
                fd = os.open(token_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            except FileExistsError:
                pass
            else:
                import secrets

                with os.fdopen(fd, "w") as stream:
                    stream.write(secrets.token_urlsafe(32))
            self.wfile.write(f"TOKEN={token_path.read_text().strip()}\n".encode("ascii"))
        except (OSError, UnicodeError, ValueError) as exc:
            self.wfile.write(f"ERROR={exc}\n".encode("utf-8", errors="replace"))


def serve(path: Path = SOCKET_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        with socket.socket(socket.AF_UNIX) as probe:
            try:
                probe.connect(str(path))
            except OSError:
                path.unlink()
            else:
                raise RuntimeError(f"provision service already running at {path}")
    with socketserver.ThreadingUnixStreamServer(str(path), _Handler) as server:
        os.chmod(path, 0o666)
        server.serve_forever()
