"""TCP port facts — who listens on a port, and whether it is free yet.

The ONE port → PID lookup (it lived as ``WhatsAppChannel._find_pids_on_port``
from the bridge's stale-process cleanup; the multiplexer needed the same
answer on 2026-09-08 and a second copy was the wrong fix). And the
complement every supervisor needs: **a launcher's exit is not the server's
exit** — the only evidence that nothing is alive on a port is that the port
refuses a connection. Measured live: a group restart terminated the three
launchers (``agntspace web --no-supervise`` → ``start``), the two
``pythonw`` servers under them kept 8001/8002, every respawn died at bind
time, the crash-loop breaker fired and the multiplexer shut the stack down.

Deterministic, never raises (Rule 12 has no say here — there is no policy,
only the OS).
"""

from __future__ import annotations

import contextlib
import re
import shutil
import socket
import subprocess
import sys
import time

from agntspace.infra.process_flags import no_window_kwargs

_PROBE_TIMEOUT_SECONDS = 0.5


def pids_listening_on(port: int) -> list[int]:
    """PIDs of the processes LISTENING on a TCP port, any bind address.

    ``netstat -ano`` on Windows (the local-address column, so a
    ``0.0.0.0``/``[::]`` bind counts — a node listening on the network is
    exactly the case), ``lsof`` on macOS/Linux with an ``ss`` fallback for
    minimal containers. Empty on any failure — never raises.
    """
    pids: list[int] = []
    try:
        if sys.platform == "win32":
            result = subprocess.run(
                ["netstat", "-ano"],
                capture_output=True, text=True, timeout=5,
                **no_window_kwargs(),
            )
            suffix = f":{port}"
            for line in result.stdout.splitlines():
                parts = line.split()
                if len(parts) >= 5 and parts[0] == "TCP" and parts[1].endswith(suffix) and parts[3] == "LISTENING":
                    with contextlib.suppress(ValueError):
                        pids.append(int(parts[-1]))
            if pids:
                return sorted(set(pids))
            # Some Windows hosts expose a listener as TCP state 0, which
            # netstat omits. Prove ownership through a fresh connection's
            # server endpoint instead. Matching BOTH endpoints avoids naming
            # our client or an unrelated connection on the same port. No
            # application bytes are sent; a free port simply refuses us.
            for host in ("127.0.0.1", "::1"):
                try:
                    with socket.create_connection((host, port), timeout=_PROBE_TIMEOUT_SECONDS) as probe:
                        local = probe.getpeername()
                        peer = probe.getsockname()
                        server_endpoint = f"[{local[0]}]:{local[1]}" if ":" in local[0] else f"{local[0]}:{local[1]}"
                        client_endpoint = f"[{peer[0]}]:{peer[1]}" if ":" in peer[0] else f"{peer[0]}:{peer[1]}"
                        observed = subprocess.run(
                            ["netstat", "-ano"], capture_output=True, text=True, timeout=5,
                            **no_window_kwargs(),
                        )
                        for line in observed.stdout.splitlines():
                            parts = line.split()
                            if (len(parts) >= 5 and parts[0] == "TCP"
                                    and parts[1] == server_endpoint and parts[2] == client_endpoint
                                    and parts[3] == "ESTABLISHED"):
                                with contextlib.suppress(ValueError):
                                    pids.append(int(parts[-1]))
                except OSError:
                    continue
            return sorted(set(pids))

        lsof = shutil.which("lsof")
        if lsof:
            result = subprocess.run(
                [lsof, "-ti", f"tcp:{port}", "-sTCP:LISTEN"],
                capture_output=True, text=True, timeout=5,
                **no_window_kwargs(),
            )
            for line in result.stdout.strip().splitlines():
                with contextlib.suppress(ValueError):
                    pids.append(int(line.strip()))
            return pids

        ss = shutil.which("ss")
        if ss:
            result = subprocess.run(
                [ss, "-ltnp", f"sport = :{port}"],
                capture_output=True, text=True, timeout=5,
                **no_window_kwargs(),
            )
            for line in result.stdout.splitlines():
                for match in re.finditer(r"pid=(\d+)", line):
                    with contextlib.suppress(ValueError):
                        pids.append(int(match.group(1)))
    except Exception:  # noqa: BLE001 — a lookup helper never raises
        pass
    return sorted(set(pids))


def probe_host(host: str) -> str:
    """The address to CONNECT to for a bind host — a wildcard bind answers on loopback."""
    return "127.0.0.1" if host in ("", "0.0.0.0", "::", "*") else host


def port_is_free(host: str, port: int) -> bool:
    """True when nothing accepts a TCP connection on host:port right now."""
    try:
        with socket.create_connection((probe_host(host), port), timeout=_PROBE_TIMEOUT_SECONDS):
            return False
    except OSError:
        return True


def wait_port_free(host: str, port: int, *, timeout: float, interval: float = 0.25) -> bool:
    """Poll until the port refuses connections; False when it is still
    accepting at the deadline. This is the supervisor's proof that the
    server — not merely its launcher — is gone."""
    deadline = time.monotonic() + timeout
    while True:
        if port_is_free(host, port):
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(interval)
