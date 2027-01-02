"""close, at interpreter exit or preemption, the runs the script never closed, writing the exit event."""

from __future__ import annotations
import os
from typing import TYPE_CHECKING, Any

from ...generated.timeline_event_kinds import TimelineEventExitVia, TimelineEventType
from ..guard import guard_function

if TYPE_CHECKING:

    from ..run.launch.preempt import Ending
    from ..run.run import Run


def _write_exit_event(
    run: "Run",
    code: int | None,
    via: TimelineEventExitVia | None,
    status: str,
    *,
    extra: dict | None = None,
    direct: bool = False,
) -> None:
    """The exit code, as a ``process`` event named ``exit``. Never raises.

    The crash email reads a run's exit code from its latest process event
    (`_EXIT_SQL`); without this an in-process run that ended with
    ``sys.exit(2)`` and no traceback could only say it "was marked failed".
    Non-blocking, like the diagnostic: it must never hold the close. The id is
    derived, so writing it twice addresses one row; the epoch keeps a reopened
    run's exit apart from the first attempt's, and the session one process's
    apart from another's: it is how Probe knows which of them a signal stopped.
    ``code`` None: told to stop, and ends its own way; a code written before it stays. ``direct``: sent now, never queued
    (a SIGTERMed run's close on a throwaway disk, whose queue is stuck behind
    data that will not arrive); a queued copy that lands too is the same row."""
    try:
        from ..run.metrics.values import _now

        rank = _nonzero_global_rank()
        key = f"exit:{run.write_epoch}" + (f":{run.session_id}" if run.session_id else "")
        attributes: dict[str, Any] = {**(extra or {}), "via": via}
        run._told_exit_code = run._told_exit_code if code is None else code
        if run._told_exit_code is not None:
            attributes["exit_code"] = run._told_exit_code
        if rank is not None:
            attributes["rank"] = rank
        now = _now()
        run.timeline_event(
            TimelineEventType.PROCESS,
            name="exit",
            external_key=key,
            parent_event_id=None,
            status=status,
            started_at=now,
            ended_at=now,
            attributes=attributes,
            strict=direct,
            blocking=False,
        )
    except Exception:  # noqa: BLE001 -- evidence never gates a close
        pass


def write_signal_event(run: "Run", ending: "Ending", status: str, *, is_direct: bool = False) -> None:
    """Of a process that a stop signal told to end. Its code is negative, as died on that signal (DESIGN.md); none while it
    ends its own way, whose code is not known yet."""
    code = None if ending.exit_code is None else -ending.signum
    _write_exit_event(run, code, TimelineEventExitVia.SIGNAL, status, extra=ending.facts(), direct=is_direct)


@guard_function("probe's close at exit")
def _finish_at_exit() -> None:
    """Close a run the script never closed.

    Without this, a script that simply ends leaves its run ``running`` until the
    server's reaper marks it ``crashed`` — the wrong answer for one that
    succeeded. atexit still runs after an unhandled exception (the traceback
    prints first), so guessing ``completed`` for every exit would be a lie;
    :func:`_excepthook` and the ``sys.exit`` wrapper are what tell them apart."""
    if not _in_hooks_process():
        # A forked child inherits this registration AND the parent's binding;
        # its exit must not close the parent's run.
        return
    _record_unhooked()
    try:
        binding = _binding(required=False)
        if binding is not None and binding.owner[0] == os.getpid():
            # A forked child that opened its own run with create_new is still
            # BOUND to the parent's run it inherited; its exit must not close it.
            _close_bound_at_exit(binding)
        _finish_unbound_at_exit()
    finally:
        _put_back_interrupt()


def _warn_not_closed_at_exit(run: "Run", exc: BaseException) -> None:
    """One line on stderr through the SDK's non-raising warning channel."""
    from ...foundation.safe_warn import safe_warn
    from ..delivery.outbox.waiter import DeliveryIncomplete

    if isinstance(exc, DeliveryIncomplete):
        # The run was closed (queued); what is missing is said, the exit code left alone (R8).
        safe_warn.warn(f"probe: {exc}", stacklevel=2)
        return

    try:
        detail = f"{type(exc).__name__}: {exc}"
    except Exception:  # noqa: BLE001 -- a hostile __str__ must not stop the report
        detail = safe_warn.describe(exc)
    try:
        label = run.slug or run.id
    except Exception:  # noqa: BLE001
        label = "?"
    safe_warn.warn(
        f"probe: run {label} was not closed at exit ({detail[:300]}); it will be reaped "
        "as crashed -- see `probe outbox status`",
        stacklevel=2,
    )


def _launcher_finalizes(run: "Run") -> bool:
    """A `probe exec` launcher runs this process and will close THIS run from
    its real exit code (`Run.execute(finalize=True)` names the run it closes;
    another run this process attached to has no such launcher)."""
    from ..run.launch.execute import EXEC_FINALIZES_ENV

    return (os.environ.get(EXEC_FINALIZES_ENV) or "").strip() == run.id


@guard_function("probe's close on SIGTERM")
def _close_for_preemption() -> None:
    """A SIGTERM is ending this process (:mod:`probe.sdk.run.launch.preempt`, on its
    worker thread): close what :func:`_finish_at_exit` would close, with the
    ending's verdict (``canceled`` or ``failed``). `Run.finish` adds the
    preemption's facts and holds each close to the budget."""
    if not _in_hooks_process():
        return
    from ..run.launch import preempt

    ending = preempt.ending()
    # Recorded, so a finalizing launcher's child still speaks (the launcher
    # never learns the SIGTERM), and no exit event from here: `Run.finish`
    # writes the preemption's own.
    _record_exit(ending.get_status() if ending is not None else "failed")
    _finish_at_exit()
from probe.sdk.fluent.attach import _nonzero_global_rank  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.fluent.exit import (  # noqa: E402 -- pieces need each other; the front door loads this one first
    _close_bound_at_exit,
    _finish_unbound_at_exit,
    _in_hooks_process,
    _put_back_interrupt,
    _record_exit,
    _record_unhooked,
)
from probe.sdk.fluent.reinit import _binding  # noqa: E402 -- pieces need each other; the front door loads this one first
