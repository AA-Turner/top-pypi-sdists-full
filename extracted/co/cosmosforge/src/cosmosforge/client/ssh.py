"""SSH helpers: one-time bootstrap (`cf init`) and per-command tunnels."""

from __future__ import annotations

import contextlib
import socket
import subprocess
import time

DEFAULT_SERVER_CMD = "/data/cosmosforge/bin/cf-server"

_TUNNEL_CONNECT_TIMEOUT = 15.0


def provision_token(host: str, user: str, server_cmd: str = DEFAULT_SERVER_CMD) -> str:
    """Run `cf-server provision-user` over SSH (asks password interactively),
    return the API token."""
    proc = subprocess.run(
        ["ssh", f"{user}@{host}", f"{server_cmd} provision-user {user}"],
        text=True, capture_output=True, check=False,
    )
    for line in proc.stdout.splitlines():
        if line.startswith("TOKEN="):
            return line.removeprefix("TOKEN=").strip()
    raise SystemExit(
        f"failed to provision token (rc={proc.returncode}).\n"
        f"stderr: {proc.stderr.strip()[-500:]}"
    )


@contextlib.contextmanager
def tunnel(host: str, user: str, remote_port: int):
    """Yield a local port forwarded to remote_port on the server over SSH."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        local_port = s.getsockname()[1]

    proc = subprocess.Popen(
        [
            "ssh", "-N",
            "-L", f"{local_port}:127.0.0.1:{remote_port}",
            "-o", "ExitOnForwardFailure=yes",
            "-o", "ServerAliveInterval=30",
            "-o", "StrictHostKeyChecking=accept-new",
            f"{user}@{host}",
        ],
        stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True,
    )
    deadline = time.time() + _TUNNEL_CONNECT_TIMEOUT
    while time.time() < deadline:
        if proc.poll() is not None:
            stderr = (proc.stderr.read() or "").strip()[-500:]
            raise SystemExit(f"ssh tunnel failed (rc={proc.returncode}).\n{stderr}")
        try:
            socket.create_connection(("127.0.0.1", local_port), timeout=1).close()
            break
        except OSError:
            time.sleep(0.2)
    else:
        proc.terminate()
        raise SystemExit("ssh tunnel timed out")

    try:
        yield local_port
    finally:
        proc.terminate()
        with contextlib.suppress(subprocess.TimeoutExpired):
            proc.wait(timeout=5)
