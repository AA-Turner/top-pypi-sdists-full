"""Stop a command together with every process that it started, on Windows too.

On POSIX, a command leads a process group, and a signal to the group reaches all of it.
Windows has no such group. There, the command starts suspended, joins a Job Object, which
every process that it starts also joins, and a stop terminates the job. When Windows
refuses the job, the stop falls back to `taskkill /T`, which reaches only the processes
whose parent still runs: a program that Git Bash starts has a parent that has ended.

The sandbox helper and the local host driver both start and stop their command through
this module, so the native Windows tests of the helper also cover what the driver calls.
"""

import contextlib
import os
import subprocess
import sys
from collections.abc import Callable, Mapping
from typing import TYPE_CHECKING

from .shell import windows_process_tree_kill_args

if TYPE_CHECKING:
    from .processes.windows import ProcessTreeJob

HAS_WINDOWS_JOBS = sys.platform == "win32"
"""Whether Job Objects exist here: they need the Windows API itself, not only Windows rules."""

TREE_KILL_TIMEOUT_SECONDS = 5
"""How long a stop waits for `taskkill`, so that a stop never hangs on it."""

PROCESS_SERVER_PARENT_ENV = "MISTRALAI_SANDBOX_PROCESS_SERVER_PARENT"
"""The ID of the process that a process server started on Windows is a child of.

A stop of a command terminates its job, which holds every process that the command starts. A
process server is the Session's, not the command's: the host names a process outside the job,
its own, so that the server and the Session's background processes outlive the command.
"""


def merge_env_case_insensitive(
    base: Mapping[str, str], overrides: Mapping[str, str]
) -> dict[str, str]:
    """Merge overrides into base as Windows does: names fold case, so an override wins by case."""
    return dict(
        {
            key.casefold(): (key, value)
            for source in (base, overrides)
            for key, value in source.items()
        }.values()
    )


def windows_command_env(env: Mapping[str, str] | None) -> dict[str, str]:
    """Return `env`, else this process's environment, for a command that this process starts
    on Windows: with this process as the parent of a process server that the command starts."""
    return {**(os.environ if env is None else env), PROCESS_SERVER_PARENT_ENV: str(os.getpid())}


def windows_creation_flags() -> int:
    """Return the creation flags of a command started on Windows.

    No console window, and suspended when a job is to hold the command: it then cannot
    start a process before `contain` puts it in the job.
    """
    no_window = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    if not HAS_WINDOWS_JOBS:
        return no_window
    from .processes.windows import CREATE_SUSPENDED  # noqa: PLC0415  (Windows only)

    return no_window | CREATE_SUSPENDED


def contain(
    process_id: int, on_refused: Callable[[OSError], None] | None = None
) -> "ProcessTreeJob | None":
    """Put the command that `windows_creation_flags` started suspended in a job, then resume it.

    None without Job Objects, or when Windows refuses the job: `on_refused` then gets the
    error, and the stop falls back to `taskkill /T`. An error to resume the command
    propagates, so that the caller kills it.
    """
    if not HAS_WINDOWS_JOBS:
        return None
    from .processes.windows import ProcessTreeJob  # noqa: PLC0415  (Windows only)

    return ProcessTreeJob.contain_suspended(process_id, on_refused=on_refused)


def stop_windows_tree(
    process_id: int,
    job: "ProcessTreeJob | None",
    *,
    timeout_seconds: float = TREE_KILL_TIMEOUT_SECONDS,
) -> None:
    """End every process that the command `process_id` started, through `job` when it has one.

    Without a job, or when Windows fails to terminate it, `taskkill /T` ends the processes
    that it reaches, within `timeout_seconds`. The caller still kills `process_id` itself.
    """
    if job is not None:
        try:
            job.terminate()
        except OSError:
            pass
        else:
            return
    with contextlib.suppress(OSError, subprocess.SubprocessError):
        subprocess.run(  # noqa: S603
            windows_process_tree_kill_args(process_id),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=timeout_seconds,
            check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
