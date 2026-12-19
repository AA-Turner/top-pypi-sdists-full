"""A queued write refused because its run token ended (401 `X-Probe-Run-Token: ended`, D19b): a dead letter never
sent again by itself (it is pinned to that token, X5), counted on the run's open handle, said once on stderr."""

from __future__ import annotations

from typing import Callable

from ....foundation.safe_warn import safe_warn
from ..ops.ops import RUN_TOKEN_ENDED_KEY

_listeners: list[Callable[[str], None]] = []
_said: set[str] = set()


def listen_ended_token(callback: Callable[[str], None]) -> None:
    """Call ``callback(run_ref)`` for each write refused for an ended token in this process. Once per callback."""
    if callback not in _listeners:
        _listeners.append(callback)


def is_run_token_ended(exc: BaseException) -> bool:
    """Set by the transport on the server's 401 for an ended token (`failures.RUN_TOKEN_ENDED_HEADER`)."""
    return bool(getattr(exc, "is_run_token_ended", False))


def get_hint(run_ref: object) -> str:
    return (f"its run token ended before it was sent, so it is not sent again: upload it again with a new token, "
            f"`probe run token {run_ref or '<run>'}` from a signed-in shell. Next time start the uploader before the "
            f"job's `finish()`, or connect it with `probe.init()`.")


def mark_ended_token(op: dict, exc: BaseException) -> None:
    """Stamp ``op`` (sticky: no automatic retry), tell the listeners, and say it once per run on stderr."""
    run_ref = str(op.get("run_ref") or "")
    op[RUN_TOKEN_ENDED_KEY] = True
    op["last_error"] = f"{type(exc).__name__}: {get_hint(run_ref)}"
    for callback in list(_listeners):
        try:
            callback(run_ref)
        except Exception:  # noqa: BLE001 -- a count never breaks the drain
            pass
    if run_ref not in _said:
        _said.add(run_ref)
        safe_warn.warn(f"probe: a queued write of run {run_ref or '(none)'} was refused: {get_hint(run_ref)}")
