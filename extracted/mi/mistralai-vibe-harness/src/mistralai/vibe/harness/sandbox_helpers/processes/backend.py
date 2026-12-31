"""Operating-system boundary for the background-process server."""

import os
import subprocess
import sys
from collections.abc import Callable, Mapping
from typing import Protocol

from .protocol import (
    PROCESS_STOP_GRACE_SECONDS,
    ProcessCommandEnvironment,
    ProcessEnvBase,
    ProcessProtocolError,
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


def _is_executable(path: str) -> bool:
    return os.path.isfile(path) and os.access(path, os.F_OK | os.X_OK)


def _windows_extensions(name: str, pathext: str | None) -> list[str]:
    raw_exts = [ext for ext in (pathext or ".COM;.EXE;.BAT;.CMD").split(";") if ext]
    exts = raw_exts or [".COM", ".EXE", ".BAT", ".CMD"]
    suffix = os.path.splitext(name)[1]
    if suffix:
        if any(suffix.lower() == ext.lower() for ext in exts):
            return [""]
        return ["", *exts]
    return exts


def _is_absolute_path(path: str, *, is_windows: bool) -> bool:
    if not path or not os.path.isabs(path):
        return False
    if is_windows:
        return bool(os.path.splitdrive(path)[0])
    return True


def _is_drive_relative(name: str) -> bool:
    if len(name) >= 2 and name[0].isalpha() and name[1] == ":":
        return len(name) == 2 or name[2] not in ("/", "\\")
    drive, _ = os.path.splitdrive(name)
    return bool(drive) and not os.path.isabs(name)


def resolve_direct_program(name: str, *, cwd: str, path: str, pathext: str | None = None) -> str:
    is_windows = sys.platform == "win32"
    extensions = _windows_extensions(name, pathext) if is_windows else [""]
    if is_windows and _is_drive_relative(name):
        raise ProcessProtocolError(
            "command_not_found", f"command not found: {name}", details={"command": name}
        )
    if os.path.dirname(name):
        if not _is_absolute_path(name, is_windows=is_windows):
            if not cwd:
                raise ProcessProtocolError(
                    "command_not_found", f"command not found: {name}", details={"command": name}
                )
            base = os.path.join(cwd, name)
        else:
            base = name
        for ext in extensions:
            candidate = base + ext
            if _is_executable(candidate):
                return os.path.abspath(candidate)
    else:
        # Ignore relative PATH entries (same boundary as `sandbox_helpers.shell`) so an
        # untrusted workspace cannot hijack bare command lookups when cwd is the workspace.
        for raw_entry in path.split(os.pathsep):
            entry = raw_entry.strip('"') if is_windows else raw_entry
            if not _is_absolute_path(entry, is_windows=is_windows):
                continue
            for ext in extensions:
                candidate = os.path.join(entry, name + ext)
                if _is_executable(candidate):
                    return os.path.abspath(candidate)
    raise ProcessProtocolError(
        "command_not_found", f"command not found: {name}", details={"command": name}
    )


def is_windows_batch_script(program: str) -> bool:
    return program.lower().endswith((".cmd", ".bat"))


def quote_cmd_batch_arg(arg: str) -> str:
    if any(char in arg for char in ("\r", "\n", "\x00")):
        raise ProcessProtocolError(
            "invalid_request",
            "batch script arguments must not contain CR, LF, or NUL",
        )
    # Match Rust std::sys::args::windows::append_bat_arg (CVE-2024-24576 / BatBadBut):
    # `cmd.exe /e:ON /v:OFF /d /s /c` strips the outer quote pair, toggles quoting on every
    # `"`, and expands `%VAR%` even inside quotes. Neutralizing `%` as `%%cd:~,%` (requires
    # `/e:ON`), doubling embedded `"` as `""` (preserving cmd.exe quote parity across arguments
    # while keeping MSVC backslash-before-quote doubling), and rejecting CR/LF/NUL keeps
    # arguments inert through cmd.exe into the child launched by a `.cmd`/`.bat` shim.
    if not arg:
        return '""'
    needs_quotes = arg.endswith("\\") or any(char in ' \t\v"&|<>()^!;,=%' for char in arg)
    if not needs_quotes:
        return arg
    out: list[str] = ['"']
    backslashes = 0
    for char in arg:
        if char == "\\":
            backslashes += 1
            continue
        if char == '"':
            out.append("\\" * (backslashes * 2))
            out.append('""')
            backslashes = 0
            continue
        if backslashes:
            out.append("\\" * backslashes)
            backslashes = 0
        if char == "%":
            out.append("%%cd:~,%")
        else:
            out.append(char)
    if backslashes:
        out.append("\\" * (backslashes * 2))
    out.append('"')
    return "".join(out)


def build_windows_batch_command_line(program: str, arguments: list[str], *, comspec: str) -> str:
    if any(char in program for char in ("\r", "\n", "\x00", '"')):
        raise ProcessProtocolError(
            "invalid_request",
            "batch script path must not contain quotes, CR, LF, or NUL",
        )
    escaped_program = f'"{program}"'
    if any(char in program for char in "%&|<>()^!"):
        escaped_program = quote_cmd_batch_arg(program)
    escaped_args = " ".join(quote_cmd_batch_arg(arg) for arg in arguments)
    inner = f"{escaped_program} {escaped_args}" if escaped_args else escaped_program
    return f'{subprocess.list2cmdline([comspec])} /e:ON /v:OFF /d /s /c "{inner}"'
