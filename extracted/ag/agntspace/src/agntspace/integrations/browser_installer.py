"""Install Playwright's Chromium on the user's click (bots B2, 2026-09-03).

A ~300 MB download is not something the app does on its own; it is the
``auto`` remedy behind the ``chromium_missing`` catalog rule — one button
in Settings → Computer, one endpoint, one background subprocess. Windowless
(``no_window_kwargs``), list-form, ``shell=False``; the log tail is kept so
a failed install explains itself (Rule 26).
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import subprocess
import sys
import threading
import time
from typing import Any

from agntspace.infra.process_flags import no_window_kwargs

log = logging.getLogger(__name__)

__all__ = ["BrowserInstaller"]

_TAIL_LINES = 40


class BrowserInstaller:
    """One install at a time; ``status()`` is what the UI polls."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._state = "idle"  # idle | running | done | failed
        self._detail = ""
        self._started_at: float | None = None
        self._finished_at: float | None = None
        self._tail: list[str] = []
        self._proc: subprocess.Popen[bytes] | None = None

    def status(self) -> dict[str, Any]:
        with self._lock:
            return {
                "state": self._state,
                "detail": self._detail,
                "started_at": self._started_at,
                "finished_at": self._finished_at,
                "log_tail": list(self._tail[-_TAIL_LINES:]),
            }

    def start(self) -> dict[str, Any]:
        with self._lock:
            if self._state == "running":
                return {"ok": False, "reason": "already_running", "message": "Chromium is already being installed."}
            self._state, self._detail, self._tail = "running", "", []
            self._started_at, self._finished_at = time.time(), None
        thread = threading.Thread(target=self._run, name="agntspace-browser-install", daemon=True)
        thread.start()
        return {"ok": True, "state": "running"}

    def _run(self) -> None:
        argv = [sys.executable, "-m", "playwright", "install", "chromium"]
        try:
            proc = subprocess.Popen(  # noqa: S603 — list-form, shell=False, fixed argv
                argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                **no_window_kwargs(),
            )
        except Exception as exc:  # noqa: BLE001
            with self._lock:
                self._state, self._detail, self._finished_at = "failed", f"{type(exc).__name__}: {exc}", time.time()
            return
        self._proc = proc
        assert proc.stdout is not None
        try:
            for raw in proc.stdout:
                line = raw.decode("utf-8", "replace").rstrip()
                if line:
                    with self._lock:
                        self._tail.append(line[:300])
                        del self._tail[:-200]
            code = proc.wait()
        except Exception as exc:  # noqa: BLE001
            code = -1
            with self._lock:
                self._tail.append(f"{type(exc).__name__}: {exc}")
        with contextlib.suppress(Exception):
            proc.stdout.close()
        with self._lock:
            self._finished_at = time.time()
            if code == 0:
                self._state, self._detail = "done", "Chromium installed."
            else:
                self._state, self._detail = "failed", f"playwright install chromium exited {code}"
        try:
            from agntspace.integrations.browser_screens import invalidate_chromium_status

            invalidate_chromium_status()
        except Exception:  # noqa: BLE001
            pass
        log.info("browser install finished: %s", self._detail)

    async def wait(self, timeout: float = 600.0) -> dict[str, Any]:
        """Test/CLI helper: poll until the install ends."""
        deadline = time.time() + timeout
        while time.time() < deadline:
            st = self.status()
            if st["state"] != "running":
                return st
            await asyncio.sleep(0.5)
        return self.status()
