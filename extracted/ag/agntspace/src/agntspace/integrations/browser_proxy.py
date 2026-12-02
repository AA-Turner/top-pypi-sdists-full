"""Reach the browser owner from a sibling process (bots B2, 2026-09-03).

Only one process owns Chromium (``process_mode.should_own_browser_runtime``).
A ``browser_read`` issued inside the worker (a delegated task) or the
scheduler (a routine) has no pool of its own, so it calls the owner's
``POST /api/browser/read`` over loopback — the same route the dock and the
CLI use, so there is ONE read path and one audit shape. The call carries
the acting agent's key so the owner builds the screen from that agent's
slice of the profile, and the correlation id so the owner's decision row
joins the caller's chain.
"""

from __future__ import annotations

import logging
from typing import Any

log = logging.getLogger(__name__)

__all__ = ["BrowserProxy"]


class BrowserProxy:
    """Thin httpx client to the owner process. Every failure is a structured
    refusal the tool hands back verbatim — never a raised exception the
    model would smooth over."""

    def __init__(self, port: int, *, timeout_seconds: float = 90.0) -> None:
        # 127.0.0.1, never localhost: on Windows `localhost` resolves to ::1
        # first and the server binds IPv4 (the Ollama lesson, 2026-08-16).
        self._base = f"http://127.0.0.1:{int(port)}"
        self._timeout = float(timeout_seconds)

    async def post(self, path: str, payload: dict[str, Any], *, correlation_id: str = "") -> dict[str, Any]:
        try:
            import httpx
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "reason": "browser_runtime_elsewhere", "message": f"httpx unavailable in this process ({exc})."}
        headers = {"X-Agntspace-Internal": "browser-proxy"}
        if correlation_id:
            headers["X-Correlation-Id"] = correlation_id
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                res = await client.post(self._base + path, json=payload, headers=headers)
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "reason": "browser_runtime_elsewhere",
                    "message": f"The browser lives in the web process, which did not answer on {self._base} ({type(exc).__name__}). Nothing was read."}
        try:
            body = res.json()
        except Exception:  # noqa: BLE001
            body = {"detail": res.text[:300]}
        if res.status_code >= 400:
            detail = body.get("detail") if isinstance(body, dict) else body
            if isinstance(detail, dict):
                return {"ok": False, "reason": str(detail.get("error") or f"http_{res.status_code}"), "message": str(detail.get("message") or detail)}
            return {"ok": False, "reason": f"http_{res.status_code}", "message": str(detail)[:300]}
        return body if isinstance(body, dict) else {"ok": False, "reason": "bad_response", "message": "owner returned a non-object"}
