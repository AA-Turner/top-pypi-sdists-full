"""``localhost`` is two addresses — the IPv6 twin of every loopback listener.

Measured 2026-09-10: a page at ``http://localhost:8000`` sat "not connected"
for the owner while ``http://127.0.0.1:8000`` connected at once. ``localhost``
resolves to ``::1`` first on every modern OS; the server listened on
``127.0.0.1`` only; the IPv6 refusal took two seconds on this Windows box;
the browser's page fetches fell back to IPv4, its WebSocket handshake did
not — it stayed CONNECTING with no close event, so the client's reconnect
never fired. The product hands out ``localhost`` itself (the boot print, the
Outlook add-in manifest). So: whenever an HTTP-serving process binds IPv4
loopback, it ALSO listens on ``::1`` at the same port — plain HTTP beside the
main port, TLS beside the HTTPS listener. Fail-open: a box without IPv6
loopback gets a log line and nothing else changes.
"""

from __future__ import annotations

import ipaddress
import logging
from pathlib import Path
from typing import Any

from agntspace.infra.https_listener import HttpsListener

log = logging.getLogger(__name__)

V6_LOOPBACK = "::1"


def wants_v6_twin(host: str) -> bool:
    """True for an IPv4 loopback bind (``127.0.0.1``, any ``127.x``, or the
    name ``localhost``) — the binds that leave ``localhost`` unanswered on
    IPv6. ``::1`` itself, wildcards and real addresses get no twin."""
    h = (host or "").strip().lower()
    if h == "localhost":
        return True
    try:
        addr = ipaddress.ip_address(h)
    except ValueError:
        return False
    return addr.version == 4 and addr.is_loopback


async def start_loopback_v6_twins(
    app: Any,
    *,
    host: str,
    port: int,
    https_port: int | None = None,
    cert: Path | None = None,
    key: Path | None = None,
) -> list[HttpsListener]:
    """Start the IPv6 loopback twins for a process bound to IPv4 loopback:
    a plain one on ``port`` and, when the HTTPS listener runs, a TLS one on
    ``https_port``. Returns the running twins (possibly none). Never raises."""
    twins: list[HttpsListener] = []
    if not wants_v6_twin(host):
        return twins
    plan: list[tuple[int, Path | None, Path | None]] = [(int(port), None, None)]
    if https_port and cert and key:
        plan.append((int(https_port), cert, key))
    for twin_port, twin_cert, twin_key in plan:
        listener = HttpsListener(app, host=V6_LOOPBACK, port=twin_port)
        try:
            await listener.start(twin_cert, twin_key)
        except Exception as exc:  # noqa: BLE001 — fail-open: IPv4 keeps serving
            log.info("loopback IPv6 twin on [::1]:%s not started (%s) — localhost answers on IPv4 only", twin_port, exc)
            continue
        twins.append(listener)
    return twins


async def stop_loopback_v6_twins(twins: list[HttpsListener]) -> None:
    for listener in twins:
        await listener.stop()
