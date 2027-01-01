"""Tell operators about findings without making requests wait for delivery."""
from __future__ import annotations

from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from threading import Lock

from krepis.safe_errors import failure

from .serve import log


class Told:
    """Tell of each caller's rule once for each UTC day: rules come together in ever new sets, and a set is no news."""

    def __init__(self, publish: Callable[..., object] | None = None,
                 clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc)) -> None:
        self._publish = publish
        self._clock = clock
        self._worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="scan-alert")
        self._lock = Lock()
        self._told: set[tuple[str, str, date]] = set()

    def found(self, caller: str | None, route: str, rules: Sequence[str]) -> None:
        name, today = caller or "unnamed", self._clock().astimezone(timezone.utc).date()
        with self._lock:
            new = {(name, rule, today) for rule in rules} - self._told
            self._told |= new
        for key in sorted(new):
            try:
                self._worker.submit(self._tell, key, route)
            except Exception as error:  # noqa: BLE001 - alert failures must not refuse requests
                self._failed(key, route, error)

    def _tell(self, key: tuple[str, str, date], route: str) -> None:
        try:
            publish = self._publish
            if publish is None:
                from krepis.alerts import publish
            caller, rule, _ = key
            identity = f"request-scan:{caller}:{rule}"
            publish(
                f"Caller {caller} sent a secret on route {route}; rule: {rule}.",
                severity="warning", source="router-request-scan", alert_class=f"router-request-scan-{caller}-{rule}",
                dedup_key=identity, identity_key=identity, dedup_window_min=7 * 24 * 60,
                impact="A prompt contained a secret; the router removed it or refused the request.",
                action=f"Find where {caller} puts a secret in its prompt, take it out, "
                       "and rotate the secret if it was stored or sent before.",
                auto_fix="The router removes secrets it can redact and refuses the rest; "
                         "it cannot repair the caller or rotate its secrets.",
            )
        except Exception as error:  # noqa: BLE001 - exception text can contain secrets
            self._failed(key, route, error)

    def _failed(self, key: tuple[str, str, date], route: str, error: Exception) -> None:
        with self._lock:
            self._told.discard(key)
        log("scan_alert", route, "failed", caller=key[0], reason=failure(error))
