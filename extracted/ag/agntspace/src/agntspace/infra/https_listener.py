"""The HTTPS listener as an object — so a certificate re-issue can restart it
(remote-access program half 2, 2026-09-07; ``tasks/plan-remote-access.md`` D8.2).

Until half 2 the lifespan in ``main.py`` created a second ``uvicorn.Server``
inline and kept two locals for it. That was enough while the certificate
never changed after boot. Now ``PUT /api/access/tls`` re-issues the leaf with
new names, and a listener still serving the OLD certificate would make the
route's "done" a lie until the next process restart (Rule 16). So the
listener is a small object with ``start`` / ``stop`` / ``restart``, held on
``app.state.https_listener``; the lifespan and the route share it.

Every property of the original inline server is preserved and load-bearing:
the SAME ``app`` object (a second ``create_app()`` would run the lifespan
twice), ``lifespan="off"`` (the app's lifespan is already running), the same
event loop (``app.state`` is not thread-safe).
"""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

__all__ = ["HttpsListener"]

_STARTUP_WAIT_S = 8.0
_STOP_WAIT_S = 5.0
_REBIND_ATTEMPTS = 12
_REBIND_SLEEP_S = 0.25


class HttpsListener:
    """One TLS listener over the app, restartable on a new certificate."""

    def __init__(self, app: Any, *, host: str, port: int, log_level: str = "warning") -> None:
        self.app = app
        self.host = host
        self.port = int(port)
        self.log_level = log_level
        self._server: Any = None
        self._task: asyncio.Task | None = None
        self.cert: Path | None = None
        self.key: Path | None = None

    # ── state ──────────────────────────────────────────────────────────
    @property
    def running(self) -> bool:
        return self._task is not None and not self._task.done()

    def status(self) -> dict[str, Any]:
        return {
            "running": self.running,
            "host": self.host,
            "port": self.port,
            "certificate": str(self.cert) if self.cert else "",
        }

    # ── lifecycle ──────────────────────────────────────────────────────
    async def start(self, cert: Path | None = None, key: Path | None = None) -> None:
        """Bind and serve. Raises ``RuntimeError`` when the port cannot be
        bound within the startup window — the caller decides whether that is
        fatal (the lifespan says no: the add-in and remote HTTPS become
        unavailable, everything else keeps working). Without a certificate
        the listener serves PLAIN HTTP — the IPv6 loopback twin of the main
        port uses it that way (infra/loopback_v6.py, 2026-09-10)."""
        if self.running:
            return
        import uvicorn

        tls = {"ssl_certfile": str(cert), "ssl_keyfile": str(key)} if cert and key else {}
        config = uvicorn.Config(
            self.app,
            host=self.host,
            port=self.port,
            lifespan="off",
            log_level=self.log_level,
            ws="websockets-sansio",
            **tls,
        )
        server = uvicorn.Server(config)
        task = asyncio.create_task(server.serve(), name="agntspace-https-listener")
        deadline = asyncio.get_running_loop().time() + _STARTUP_WAIT_S
        while not getattr(server, "started", False):
            if task.done():
                exc = task.exception() if not task.cancelled() else None
                raise RuntimeError(f"HTTPS listener on {self.host}:{self.port} did not start" + (f": {exc}" if exc else ""))
            if asyncio.get_running_loop().time() > deadline:
                server.should_exit = True
                raise RuntimeError(f"HTTPS listener on {self.host}:{self.port} did not start within {_STARTUP_WAIT_S:.0f}s")
            await asyncio.sleep(0.05)
        self._server, self._task = server, task
        self.cert, self.key = (Path(cert) if cert else None), (Path(key) if key else None)

    async def stop(self) -> None:
        """Stop accepting; wait briefly for in-flight requests. Never raises."""
        server, task = self._server, self._task
        self._server, self._task = None, None
        if server is None or task is None:
            return
        try:
            server.should_exit = True
            await asyncio.wait_for(task, timeout=_STOP_WAIT_S)
        except (TimeoutError, asyncio.CancelledError, Exception):  # noqa: BLE001
            log.debug("https listener did not stop cleanly", exc_info=True)
            if not task.done():
                task.cancel()

    async def restart(self, cert: Path, key: Path) -> None:
        """Serve a NEW certificate on the same address. The old server is
        stopped first; the port is re-bound with a bounded retry because the
        previous socket can linger for a moment on some platforms."""
        await self.stop()
        last: Exception | None = None
        for _ in range(_REBIND_ATTEMPTS):
            try:
                await self.start(cert, key)
                return
            except RuntimeError as exc:  # bind race with the socket we just closed
                last = exc
                await asyncio.sleep(_REBIND_SLEEP_S)
        raise RuntimeError(f"HTTPS listener could not re-bind {self.host}:{self.port}: {last}")
