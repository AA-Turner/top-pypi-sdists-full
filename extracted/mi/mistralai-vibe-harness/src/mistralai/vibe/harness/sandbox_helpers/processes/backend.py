"""Operating-system boundary for the background-process server."""

import sys
from collections.abc import Callable, Mapping
from typing import Protocol

from .protocol import (
    PROCESS_STOP_GRACE_SECONDS,
    ProcessCommandEnvironment,
    ProcessEnvBase,
    ProcessStdio,
)


class ProcessHandle(Protocol):
    stdio: ProcessStdio
    stopping: bool
    # Set only for a pipes process: the last `STDERR_TAIL_BYTES` of its stderr, which is
    # not part of the output. Only the drain thread, through `read`, changes it.
    stderr_tail: bytearray | None

    def poll(self) -> int | None: ...

    def wait(self) -> int: ...

    def write(self, value: bytes) -> int: ...

    def read(self, max_bytes: int = 65_536) -> bytes | None: ...

    def read_stderr(self) -> None:
        """Move what a pipes process's stderr pipe holds into its tail, without waiting.

        The drain calls it after the end of the output, while it waits for the process and
        its group: a process that still writes stderr must not block on a full pipe.
        """
        ...

    def group_is_alive(self) -> bool: ...

    def wait_for_group_exit(self, timeout: float | None = None) -> bool: ...

    def stop(self, grace_seconds: float = PROCESS_STOP_GRACE_SECONDS) -> None: ...

    def close_terminal(self) -> None: ...


class ProcessBackend(Protocol):
    command_environments: frozenset[ProcessCommandEnvironment]
    env_bases: frozenset[ProcessEnvBase]

    def configure_process_server(self) -> None: ...

    def reap_orphans(self) -> None:
        """Reap the exited descendants the server adopted and no handle waits for.

        Every child the server forks must come from `start_process`: the exit
        status of any other child is reaped here. See the ADR "The Process
        Server Reaps Every Child It Did Not Start".
        """
        ...

    def lock_file(self, descriptor: int, *, blocking: bool) -> None: ...

    def watch_parent(self, parent_pid: int) -> Callable[[], bool]:
        """Return a check that tells whether `parent_pid`, the process that started this one,
        has ended. Call it in the server process, right after it starts."""
        ...

    def start_process(
        self,
        command: str,
        *,
        command_environment: ProcessCommandEnvironment,
        cwd: str,
        env: dict[str, str],
        base_env: Mapping[str, str] | None = None,
        env_base: ProcessEnvBase = "inherit",
        stdio: ProcessStdio = "terminal",
    ) -> ProcessHandle: ...

    def encode_controls(self, controls: list[str]) -> bytes: ...


def helper_python_command(*arguments: str) -> list[str]:
    """Return a command that runs ``arguments`` on this interpreter, loading what this helper
    process loads: isolated (`-I`), and with no packages of the interpreter's own (`-S`) when
    this process was started without them.

    The host starts the helper on the image's `python3` with `-I -S`, as that `python3` may be
    a project's: the process server and each process launcher stay as isolated from it.
    """

    return [sys.executable, "-I", *(["-S"] if sys.flags.no_site else []), *arguments]
