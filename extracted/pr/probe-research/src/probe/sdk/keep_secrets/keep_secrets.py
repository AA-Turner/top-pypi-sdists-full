"""The one switch that says "keep this text as sent": why it is on, and for which writes (agent feedback FO-2).

Three ways on, narrowest first:
- `use_keep_reason(why)`: every write in the block (`probe --keep-secrets`, one create, a queued write's own reason).
- `set_run_keep_reason(run, why)`: every write naming that run (`probe.init(keep_secrets=)`, `PROBE_KEEP_SECRETS`).
- off: nothing sends the header.
"""

from __future__ import annotations

import functools
import os
from collections.abc import Callable, Iterator
from contextlib import contextmanager, nullcontext
from contextvars import ContextVar
from typing import Any

from ...foundation.keep_secrets import KEEP_SECRETS_FEATURE, KeepReasonError, format_keep_reason, parse_keep_reason
from ...foundation.request_identity.surface import Surface
from ...foundation.safe_warn import safe_warn
from .. import errors

KEEP_SECRETS_ENV = "PROBE_KEEP_SECRETS"
#: The CLI's global flag (`shared/command_rules/keep_option.py` takes it out of an argv).
KEEP_SECRETS_FLAG = "--keep-secrets"

#: No `use_keep_reason` block in force here. None in its place is a real answer: this write asked for nothing.
_UNSET: Any = object()
_block_reason: ContextVar[Any] = ContextVar("probe_keep_secrets", default=_UNSET)
#: `use_keep_reason(is_whole_process=True)`: a CLI command's reason, for the threads it starts too.
_process_reason: str | None = None
#: Run id or `local:` ref -> why. One entry per run this process opened or joined with the switch on.
_run_reasons: dict[str, str] = {}


def to_keep_reason(why: str) -> str:
    """``why`` as it is stored and sent: one line, at most 200 characters, itself scrubbed (it is shown to the team).
    Raises `KeepReasonError` when nothing is left to read."""
    from ..redaction import scrub_string

    try:
        return parse_keep_reason(format_keep_reason(scrub_string(str(why))))
    except KeepReasonError:
        raise KeepReasonError("say why the text is kept: the reason is recorded") from None


@contextmanager
def use_keep_reason(why: str | None, *, is_whole_process: bool = False) -> Iterator[None]:
    """Keep the text of every write in this block, for ``why``; None: this block keeps nothing, whatever is on around
    it (a drained write that never asked). ``is_whole_process``: the block's threads too, for a process that is one
    command. Raises `KeepReasonError` on an empty reason."""
    global _process_reason
    reason = None if why is None else to_keep_reason(why)
    if is_whole_process:
        before, _process_reason = _process_reason, reason
        try:
            yield
        finally:
            _process_reason = before
        return
    token = _block_reason.set(reason)
    try:
        yield
    finally:
        _block_reason.reset(token)


def set_run_keep_reason(run: object, why: str | None) -> None:
    """Keep the text of every later write that names ``run`` (its id, or an offline run's `local:` ref). None: no
    change."""
    if why is not None and run:
        _run_reasons[str(run)] = to_keep_reason(why)


def copy_run_reason(ref: object, run: object) -> None:
    """A run opened while Probe was down (``ref``, its `local:` id) is now known by its id, ``run``: its later writes
    name that, and keep their text for the same reason."""
    set_run_keep_reason(run, _run_reasons.get(str(ref)))


def can_server_keep(client: Any) -> bool | None:
    """Whether ``client``'s server keeps text on request (`GET /v1/server/features`); None when it did not answer."""
    try:
        return bool(client.supports_feature(KEEP_SECRETS_FEATURE))
    except Exception:  # noqa: BLE001 -- a check of the switch never fails a write
        return None


def get_keep_reason(*runs: object) -> str | None:
    """Why this write's text is kept, or None: the block's answer, else the command's, else the reason of the first of
    ``runs`` (the runs the write names) that has one."""
    reason = _block_reason.get()
    if reason is not _UNSET:
        return reason
    if _process_reason is not None:
        return _process_reason
    return next((_run_reasons[str(run)] for run in runs if run is not None and str(run) in _run_reasons), None)


def is_text_kept() -> bool:
    """Does the write in hand keep its text? For a check that sees only a file (`secret_gate.strict_policy`): a run's
    own switch reaches it through `keep_run_text`."""
    return get_keep_reason() is not None


def keep_run_text(method: Callable[..., Any]) -> Callable[..., Any]:
    """A Run method whose file checks answer for its run: `is_text_kept` inside it is this run's switch."""

    @functools.wraps(method)
    def call_method(self: Any, *args: Any, **kwargs: Any) -> Any:
        reason = get_keep_reason(self.id)
        with use_keep_reason(reason) if reason is not None else nullcontext():
            return method(self, *args, **kwargs)

    return call_method


def load_job_reason() -> str | None:
    """`PROBE_KEEP_SECRETS`, for a job's own run. Never read for a CLI command: an exported variable must not keep
    keys on every command after it. Blank: off. One with nothing to read warns, and is off: it never stops a job."""
    raw = os.environ.get(KEEP_SECRETS_ENV, "")
    if not raw.strip():
        return None
    try:
        return to_keep_reason(raw)
    except KeepReasonError as exc:
        safe_warn.warn(f"probe: {KEEP_SECRETS_ENV} is ignored: {exc}")
        return None


@contextmanager
def use_run_reason(why: str | None, *, surface: object = Surface.SDK.value) -> Iterator[None]:
    """For opening one run: keep its text for ``why`` (its `keep_secrets=`), else for a job's `PROBE_KEEP_SECRETS`,
    else change nothing. Raises `BadArgument` on an unusable ``why``."""
    if why is not None:
        try:
            reason = to_keep_reason(why) if isinstance(why, str) else to_keep_reason("")
        except KeepReasonError as exc:
            raise errors.BadArgument(f"keep_secrets= must {exc}", argument="keep_secrets") from None
    else:
        reason = load_job_reason() if surface == Surface.SDK.value and get_keep_reason() is None else None
    with use_keep_reason(reason) if reason is not None else nullcontext():
        yield


def adopt_run(run: object, client: object) -> None:
    """A handle on ``run`` was made here: its later writes keep their text when this block, or this job, does."""
    reason = get_keep_reason(run)
    if reason is None and getattr(getattr(client, "transport", None), "surface", None) == Surface.SDK.value:
        reason = load_job_reason()
    set_run_keep_reason(run, reason)


def get_job_reason() -> str | None:
    """`get_keep_reason`, else the environment's: for what a job reads before its run is open (a trainer's config)."""
    reason = get_keep_reason()
    return reason if reason is not None or _block_reason.get() is not _UNSET else load_job_reason()


def set_job_reason() -> str | None:
    """For a command that launches a job (`probe exec`): its own reason, else `PROBE_KEEP_SECRETS`, put in the
    environment the job inherits."""
    reason = get_job_reason()
    if reason is not None:
        os.environ[KEEP_SECRETS_ENV] = reason
    return reason
