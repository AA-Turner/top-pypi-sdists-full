"""Recognize a sandbox that can no longer start processes, and describe its recovery.

A `bash` call whose helper could not start the command because the sandbox's file table, a
process's file limit, its memory or its process limit is full says so: the helper exits with
``COMMAND_NOT_STARTED_EXIT_CODE`` and names the error. Every later call fails the same way until
something frees them. The sandbox tools then stop the processes the tools' commands started there,
and run the call once more; when that does not help, the call fails and the sandbox keeps its
files, unless the reset itself could not start, for the call's own reason, in enough recoveries in
a row, which replaces the sandbox (``SandboxHelperRoute``).

Only what the helper, the shell or interpreter that starts it, or the sandbox's command runner
says before any operation ran counts (``sandbox_exhaustion``): a command's failure, or a path the
model chose, cannot pass for an exhausted sandbox.
"""

import re
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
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

type SandboxRecoveryOutcome = Literal[
    "retried", "failed", "open_file_limit", "not_reset", "replaced"
]
"""``retried``: the call ran again after the reset. ``failed``: the reset did not help, so the
call failed and the sandbox was kept. ``open_file_limit``: a
process's own open file limit, which nothing recovers, so the call failed. ``not_reset``: this
Session does not recover the sandbox, as a borrower, so the call failed. ``replaced``: the reset
could not start, for the call's own reason, in enough recoveries in a row, so the sandbox was
replaced and the call failed as lost."""

type ProcessReset = Literal["this_session", "owning_session", "none"]
"""Who stops the processes of a sandbox that can no longer start processes: ``this_session``, the
Session that owns a sandbox of its own; ``owning_session``, that Session, for a Session that
borrows its sandbox; ``none``, nobody, for a sandbox whose processes may not be stopped."""

PROCESS_RESET_OPERATION_NAME = "sandbox_helper.reset_processes"
"""The ``operation_name`` of the command that stops the sandbox's processes."""

UNHEALTHY_SANDBOX_METRIC = "agents_platform.agent_runtime.sandbox.unhealthy.total"

_recovers_unstartable: ContextVar[bool] = ContextVar("sandbox_recovers_unstartable", default=False)


@contextmanager
def recovering_unstartable_commands(recovers: bool = True) -> Iterator[None]:
    """Let the sandbox commands that the block runs come back as a result when the sandbox could not
    start them: the sandbox tools read that result (``sandbox_exhaustion``) and recover the sandbox
    themselves, so a sandbox driver must not fail it as a loss first. ``recovers=False`` turns this
    off for a step of theirs that reads no such result."""

    token = _recovers_unstartable.set(recovers)
    try:
        yield
    finally:
        _recovers_unstartable.reset(token)


def recovers_unstartable_commands() -> bool:
    """Whether the sandbox command that runs now is one the sandbox tools recover when the sandbox
    could not start it (``recovering_unstartable_commands``)."""

    return _recovers_unstartable.get()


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
    replace_after_fruitless_recoveries: Annotated[int, Field(ge=1, le=10)] = 2
    """After how many recoveries in a row that could not free the sandbox, for the same reason as
    the call, the sandbox is replaced: their reset could not start, or stopped none of the tools'
    processes and the call failed the same way again. Once may be a passing peak, as a build that
    briefly fills the process limit, and a replacement loses anything the last checkpoint does not
    hold."""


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

    Only these sources say so, and none holds text the model chose, such as a path. The helper
    exits with ``COMMAND_NOT_STARTED_EXIT_CODE`` and names the error on its last stderr line when it
    could not start a `bash` command. A shell that could not start the helper's interpreter at all
    exits with 126 or 127 and names only that interpreter, or the library the dynamic loader could
    not open, by errno number. Koyeb's command runner that could not start the command at all
    answers only ``Failed to start command``, as exit 1: it names no reason, but a missing command
    or working directory fails otherwise, so it counts as ``eagain``, a sandbox that could not
    start a process. A helper that started exits 1 only with its own traceback, so a command cannot
    make it say only that. Any other helper exit, whatever its stderr says, is no exhaustion: a
    command's own failure, or a path the model chose, cannot pass for one.
    """

    text = remove_frames(stderr).strip()
    if exit_code == sandbox_helpers.COMMAND_NOT_STARTED_EXIT_CODE:
        lines = text.splitlines()
        match = _NOT_STARTED_LINE.match(lines[-1]) if lines else None
        return _EXHAUSTION_BY_ERRNO[match["errno"]] if match is not None else None
    if exit_code == _INTERPRETER_FAILED_EXIT_CODE:
        return "eagain" if text == _RUNNER_COULD_NOT_START else None
    if exit_code not in _SHELL_COULD_NOT_RUN_EXIT_CODES:
        return None
    exhaustion = _named_exhaustion(text)
    if exhaustion is not None:
        return exhaustion
    loader = _LOADER_COULD_NOT_OPEN.search(text)
    return _EXHAUSTION_BY_LINUX_ERRNO.get(int(loader["errno"])) if loader is not None else None


def _named_exhaustion(text: str) -> SandboxExhaustion | None:
    """What the sandbox ran out of, as the C library words the error anywhere in ``text``."""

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


def helper_run_exhaustion(exit_code: int, stderr: str) -> SandboxExhaustion | None:
    """What the sandbox ran out of before a helper run could start its operation, or None.

    Besides what ``sandbox_exhaustion`` reads, the helper's interpreter can start and then die
    while it loads, before any code of the helper runs: its traceback ends in the ``OSError`` that
    stopped it, such as ``[Errno 23] Too many open files in system`` on a module of its own
    library. Nothing of the model's is in it then: the request is not read yet. A traceback with a
    frame of the helper's own code is not one: the operation may have run, so it is no exhaustion,
    and the call is never run again.
    """

    exhaustion = sandbox_exhaustion(exit_code, stderr)
    if exhaustion is not None or exit_code != _INTERPRETER_FAILED_EXIT_CODE:
        return exhaustion
    text = remove_frames(stderr)
    if _TRACEBACK_START not in text or _HELPER_FRAME.search(text):
        return None
    errors = list(_OS_ERROR.finditer(text))
    if not errors:
        return None
    # Only the exception the interpreter died on: nothing raised after it.
    rest = text[errors[-1].end() :]
    if _TRACEBACK_START in rest:
        return None
    return _EXHAUSTION_BY_LINUX_ERRNO.get(int(errors[-1]["errno"]))


def host_script_exhaustion(exit_code: int, stderr: str) -> SandboxExhaustion | None:
    """What the sandbox ran out of when a script of the platform's own failed, or None.

    A script such as the Sandbox Proxy renewal holds no text the model chose, and runs shell
    commands as well as interpreters, so besides what ``host_command_exhaustion`` reads, the error
    any of its commands names in the C library's words counts. Beyond what ``sandbox_exhaustion``
    reads, only a failed fork names one that is temporarily unavailable: a network read, in an
    interpreter or a shell command, can say the same.
    """

    exhaustion = sandbox_exhaustion(exit_code, stderr)
    if exhaustion is not None or exit_code == 0:
        return exhaustion
    text = remove_frames(stderr)
    for read in (host_command_exhaustion(exit_code, stderr), _named_exhaustion(text)):
        if read is not None and (read != "eagain" or "fork" in text):
            return read
    return None


def host_command_exhaustion(exit_code: int, stderr: str) -> SandboxExhaustion | None:
    """What the sandbox ran out of when a command of the host's own failed, or None.

    The helper install and the process reset hold no text the model chose and run none of its
    code, so besides what ``sandbox_exhaustion`` reads, the error their interpreter died on
    counts, also during its startup: the last ``OSError`` of its traceback.
    """

    exhaustion = sandbox_exhaustion(exit_code, stderr)
    if exhaustion is not None or exit_code != _INTERPRETER_FAILED_EXIT_CODE:
        return exhaustion
    errors = list(_OS_ERROR.finditer(remove_frames(stderr)))
    return _EXHAUSTION_BY_LINUX_ERRNO.get(int(errors[-1]["errno"])) if errors else None


def not_started_stderr(exhaustion: SandboxExhaustion, what: str) -> str:
    """The stderr line, as the helper writes it, of ``what``, a command of the host's own that the
    sandbox could not start for ``exhaustion``: the sandbox tools recover the sandbox from it as
    from a helper that could not start its command."""

    name = _ERRNO_BY_EXHAUSTION[exhaustion]
    return f"{sandbox_helpers.COMMAND_NOT_STARTED_MESSAGE}: {name}: {what} did not start\n"


def stderr_tail(stderr: str) -> str:
    """The end of a command's stderr, without its frame lines, as the sandbox tools and the Sandbox
    Proxy renewal log it."""

    return remove_frames(stderr).strip()[-_STDERR_TAIL_CHARS:]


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


# The sandbox's numbers, not this host's: the loader that cannot open libc has no error names.
_EXHAUSTION_BY_LINUX_ERRNO: dict[int, SandboxExhaustion] = {
    23: "enfile",
    24: "emfile",
    12: "enomem",
    11: "eagain",
}
_LOADER_COULD_NOT_OPEN = re.compile(r"cannot open shared object file: Error (?P<errno>\d+)$", re.M)


_ERRNO_BY_EXHAUSTION: dict[SandboxExhaustion, str] = {
    exhaustion: name for name, exhaustion in _EXHAUSTION_BY_ERRNO.items()
}
# Not anchored to lines: Koyeb may join a command's stderr lines with nothing between them.
_OS_ERROR = re.compile(r"OSError: \[Errno (?P<errno>\d+)\] ")
_TRACEBACK_START = "Traceback (most recent call last):"
# A frame of the helper's own code: once one runs, its operation may have run.
_HELPER_FRAME = re.compile(r"[\\/]sandbox_helpers[\\/]")
_INTERPRETER_FAILED_EXIT_CODE = 1
# All that Koyeb's command runner says when it could not start a command.
_RUNNER_COULD_NOT_START = "Failed to start command"


# The exit codes of a shell that could not run the helper's interpreter.
_SHELL_COULD_NOT_RUN_EXIT_CODES = frozenset({126, 127})

_STDERR_TAIL_CHARS = 2_000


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


def kept_notice(
    exhaustion: SandboxExhaustion, report: ProcessResetReport | None, *, replaces: bool
) -> str:
    """Tell the model that the reset did not help, that the sandbox is kept with its files for
    now, and what frees it: the replacement this failure counts toward (`replaces`), or else
    the Session's release of an idle sandbox."""

    kept = (
        f"{_not_recovered(exhaustion, report)} The command did not run. The sandbox and its files "
        "stay as they are for now, but"
    )
    lost = "anything its last checkpoint does not hold is then lost, every file if it keeps none."
    ends = (
        "A new Session gets a fresh sandbox right away. Do not retry this call now: tell the user."
    )
    if replaces:
        return (
            f"{kept} if stopping the processes keeps failing for the same reason, the sandbox is "
            f"replaced with a new one: {lost} {ends}"
        )
    return (
        f"{kept} its commands may keep failing until the Session has been idle long enough, "
        f"possibly hours, to free the sandbox: {lost} {ends}"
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
    "helper_run_exhaustion",
    "host_command_exhaustion",
    "host_script_exhaustion",
    "kept_notice",
    "not_started_stderr",
    "open_file_limit",
    "record_unhealthy_sandbox",
    "recovering_unstartable_commands",
    "recovers_unstartable_commands",
    "recovery_notice",
    "reset_meanwhile_notice",
    "unrecovered_here_notice",
    "sandbox_exhaustion",
    "stderr_tail",
]
