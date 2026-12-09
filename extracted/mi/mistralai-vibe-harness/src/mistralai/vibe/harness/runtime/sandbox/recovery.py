"""Recognize a sandbox that can no longer start processes, and describe its recovery.

A `bash` call whose helper could not start the command because the sandbox's file table, a
process's file limit, its memory or its process limit is full says so: the helper exits with
``COMMAND_NOT_STARTED_EXIT_CODE`` and names the error. Every later call fails the same way until
something frees them. The sandbox tools then stop the processes the tools' commands started there,
and run the call once more; when that does not help, the call fails and the sandbox keeps its
files (``SandboxHelperRoute``).

Only the helper's own signal counts, never text in its stderr: a command's failure, or a path the
model chose, cannot pass for an exhausted sandbox.
"""

import re
from functools import cache
from typing import TYPE_CHECKING, Annotated, Literal

from pydantic import Field

from ... import sandbox_helpers
from ...sandbox_helpers.partial_result_frames import remove_frames
from ..logging import replaying
from ..model import RuntimeModel

# Imported at module level so the module is also safe in a sandboxed workflow.
try:
    from opentelemetry import metrics as _otel_metrics
except ImportError:  # OpenTelemetry is optional.
    _otel_metrics = None

if TYPE_CHECKING:
    from opentelemetry.metrics import Counter as MetricCounter

type SandboxExhaustion = Literal["enfile", "emfile", "enomem", "eagain"]
"""What the sandbox ran out of: ``enfile`` its open file table, ``emfile`` one process's open file
limit, ``enomem`` its memory, ``eagain`` the processes it may start."""

type SandboxRecoveryOutcome = Literal["retried", "failed", "open_file_limit", "not_reset"]
"""``retried``: the call ran again after the reset. ``failed``: the reset did not help, so the
call failed and the sandbox was kept. ``open_file_limit``: a
process's own open file limit, which nothing recovers, so the call failed. ``not_reset``: this
Session does not recover the sandbox, as a borrower, so the call failed."""

type ProcessReset = Literal["this_session", "owning_session", "none"]
"""Who stops the processes of a sandbox that can no longer start processes: ``this_session``, the
Session that owns a sandbox of its own; ``owning_session``, that Session, for a Session that
borrows its sandbox; ``none``, nobody, for a sandbox whose processes may not be stopped."""

PROCESS_RESET_OPERATION_NAME = "sandbox_helper.reset_processes"
"""The ``operation_name`` of the command that stops the sandbox's processes."""

UNHEALTHY_SANDBOX_METRIC = "agents_platform.agent_runtime.sandbox.unhealthy.total"


class SandboxRecoverySettings(RuntimeModel):
    """How the sandbox tools recover a sandbox that can no longer start processes."""

    reset_attempts: Annotated[int, Field(ge=1, le=5)] = 2
    """How many times to try to stop the sandbox's processes: the command that does may not start
    either, in a sandbox that cannot start processes."""
    reset_retry_delay_seconds: Annotated[float, Field(ge=0, le=30)] = 1.0
    """How long to wait before trying again."""
    stop_grace_seconds: Annotated[float, Field(ge=0, le=10)] = 1.0
    """How long a process has to exit after SIGTERM before it gets SIGKILL."""
    reported_processes: Annotated[int, Field(ge=0, le=20)] = 5
    """How many processes, those with the most open files, the diagnostics name."""


class ProcessCount(RuntimeModel):
    """How many processes of one program."""

    program: str
    count: int


class OpenFiles(RuntimeModel):
    """How many files one process holds open."""

    pid: int
    program: str
    open_files: int


class ProcessResetReport(RuntimeModel):
    """What the process reset saw before it stopped anything, and what it stopped."""

    file_nr: list[int] | None
    """``/proc/sys/fs/file-nr``: allocated file handles, free ones, and the maximum."""
    processes: int
    """How many processes ran."""
    top_open_files: list[OpenFiles]
    """The processes with the most open files."""
    stopped: int
    """How many processes it stopped."""
    stopped_programs: list[ProcessCount]
    """The programs it stopped, the most frequent first."""
    not_permitted: int
    """How many processes it was not allowed to stop, such as another user's."""


def sandbox_exhaustion(exit_code: int, stderr: str) -> SandboxExhaustion | None:
    """What the sandbox ran out of before a helper run could start its operation, or None.

    Only two sources say so, and neither holds text the model chose, such as a path. The helper
    exits with ``COMMAND_NOT_STARTED_EXIT_CODE`` and names the error on its last stderr line when it
    could not start a `bash` command. A shell that could not start the helper's interpreter at all
    exits with 126 or 127 and names only that interpreter. Any other helper exit, whatever its
    stderr says, is no exhaustion: a command's own failure, or a path the model chose, cannot pass
    for one.
    """

    text = remove_frames(stderr).strip()
    if exit_code == sandbox_helpers.COMMAND_NOT_STARTED_EXIT_CODE:
        lines = text.splitlines()
        match = _NOT_STARTED_LINE.match(lines[-1]) if lines else None
        return _EXHAUSTION_BY_ERRNO[match["errno"]] if match is not None else None
    if exit_code not in _SHELL_COULD_NOT_RUN_EXIT_CODES:
        return None
    # Before the per-process limit: its message starts the same.
    if "Too many open files in system" in text:
        return "enfile"
    if "Too many open files" in text:
        return "emfile"
    if "Cannot allocate memory" in text:
        return "enomem"
    if "Resource temporarily unavailable" in text:
        return "eagain"
    return None


def open_file_limit(stderr: str) -> int | None:
    """The open file limit of a process that the helper names when it hit it, or None."""

    lines = remove_frames(stderr).strip().splitlines()
    match = _NOT_STARTED_LINE.match(lines[-1]) if lines else None
    if match is None or match["limit"] is None:
        return None
    return int(match["limit"])


_EXHAUSTION_BY_ERRNO: dict[str, SandboxExhaustion] = {
    "ENFILE": "enfile",
    "EMFILE": "emfile",
    "ENOMEM": "enomem",
    "EAGAIN": "eagain",
}
_NOT_STARTED_LINE = re.compile(
    rf"^{re.escape(sandbox_helpers.COMMAND_NOT_STARTED_MESSAGE)}: "
    r"(?P<errno>ENFILE|EMFILE|ENOMEM|EAGAIN)(?: limit=(?P<limit>\d+))?: "
)


# The exit codes of a shell that could not run the helper's interpreter.
_SHELL_COULD_NOT_RUN_EXIT_CODES = frozenset({126, 127})


_EXHAUSTION_WORDING: dict[SandboxExhaustion, str] = {
    "enfile": "ran out of file handles",
    "emfile": "hit the open file limit of a process",
    "enomem": "ran out of memory",
    "eagain": "could not start more processes",
}
# How many stopped programs a reset reports and a notice names; the stopped count covers the rest.
NAMED_PROGRAMS = 10


def recovery_notice(exhaustion: SandboxExhaustion, report: ProcessResetReport) -> str:
    """Tell the model what the recovery stopped, so it can start again what it still needs."""

    restart = " Start again those still needed." if report.stopped else ""
    return (
        f"The sandbox {_EXHAUSTION_WORDING[exhaustion]}; {_stopped(report)}. "
        f"The command was run again.{restart}"
    )


def reset_meanwhile_notice(
    exhaustion: SandboxExhaustion, report: ProcessResetReport, *, resets: int = 1
) -> str | None:
    """Tell the model that ``resets`` resets ran while its command ran, the last of which
    ``report`` describes, and may have stopped it."""

    if report.stopped == 0 and resets == 1:
        return None
    ran_out = f"While this command ran, the sandbox {_EXHAUSTION_WORDING[exhaustion]}"
    rerun = "run it again if it did not finish."
    if resets == 1:
        return f"{ran_out}; {_stopped(report)}, which may include this command's: {rerun}"
    if report.stopped == 0:
        return (
            f"{ran_out} and was reset {resets} times. The last reset found no process its commands "
            f"started running, but an earlier one may have stopped this command's: {rerun}"
        )
    return (
        f"{ran_out} and was reset {resets} times; at the last reset, {_stopped(report)}, which "
        f"may include this command's: {rerun}"
    )


def unrecovered_here_notice(exhaustion: SandboxExhaustion, *, borrowed: bool) -> str:
    """Tell the model that this Session cannot recover the sandbox, and what may, so it does not
    retry."""

    remedy = (
        "This Session borrows the sandbox: the Session that owns it frees it when one of its own "
        "commands fails the same way."
        if borrowed
        else "Nothing in this Session frees it: what holds its resources must stop, outside it."
    )
    return (
        f"The sandbox {_EXHAUSTION_WORDING[exhaustion]}, so the command did not run. {remedy} "
        "Do not retry this call now: tell the user."
    )


def kept_notice(exhaustion: SandboxExhaustion, report: ProcessResetReport | None) -> str:
    """Tell the model that the reset did not help, and that the sandbox is kept, with its files."""

    return (
        f"{_not_recovered(exhaustion, report)} The command did not run. The sandbox and its files "
        "stay as they are for now, but its commands may keep failing until the Session has been "
        "idle long enough, possibly hours, to free the sandbox, and changes made since its last "
        "checkpoint may then be lost. A new Session gets a fresh sandbox right away. Do not retry "
        "this call now: tell the user."
    )


def _not_recovered(exhaustion: SandboxExhaustion, report: ProcessResetReport | None) -> str:
    if report is None:
        return (
            f"The sandbox {_EXHAUSTION_WORDING[exhaustion]}, and the processes its commands "
            "started could not be stopped."
        )
    return f"The sandbox {_EXHAUSTION_WORDING[exhaustion]}; {_stopped(report)}, which did not help."


def _stopped(report: ProcessResetReport) -> str:
    if report.stopped == 0:
        return "no process its commands started was running"
    named = ", ".join(
        entry.program if entry.count == 1 else f"{entry.program} ({entry.count})"
        for entry in report.stopped_programs[:NAMED_PROGRAMS]
    )
    if report.stopped == 1:
        return f"1 process its commands started was stopped ({named})"
    return f"{report.stopped} processes its commands started were stopped ({named})"


@cache
def _unhealthy_counter() -> "MetricCounter | None":
    if _otel_metrics is None:
        return None
    return _otel_metrics.get_meter("mistralai.vibe.harness").create_counter(
        UNHEALTHY_SANDBOX_METRIC,
        unit="{call}",
        description="Sandbox calls that found the sandbox unable to start processes, by recovery.",
    )


def record_unhealthy_sandbox(
    exhaustion: SandboxExhaustion, outcome: SandboxRecoveryOutcome
) -> None:
    # Recorded in Workflow code: count each recovery once, not again on every replay.
    if replaying() or (counter := _unhealthy_counter()) is None:
        return
    counter.add(1, {"exhaustion": exhaustion, "outcome": outcome})


__all__ = [
    "NAMED_PROGRAMS",
    "PROCESS_RESET_OPERATION_NAME",
    "ProcessReset",
    "UNHEALTHY_SANDBOX_METRIC",
    "OpenFiles",
    "ProcessCount",
    "ProcessResetReport",
    "SandboxExhaustion",
    "SandboxRecoveryOutcome",
    "SandboxRecoverySettings",
    "kept_notice",
    "open_file_limit",
    "record_unhealthy_sandbox",
    "recovery_notice",
    "reset_meanwhile_notice",
    "unrecovered_here_notice",
    "sandbox_exhaustion",
]
