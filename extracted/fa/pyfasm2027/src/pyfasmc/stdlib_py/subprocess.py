"""Pure-FASM compiled `subprocess` stdlib module (`CreateProcessA` on Win64)."""

from __future__ import annotations

from _pyfasmc_native import proc_spawn

PIPE: int = -1
STDOUT: int = -2
DEVNULL: int = -3


def _quote_win_arg(arg: str) -> str:
    if len(arg) > 0 and " " not in arg and "\t" not in arg and '"' not in arg:
        return arg
    out: str = '"'
    bs: int = 0
    for ch in arg:
        if ch == "\\":
            bs += 1
        elif ch == '"':
            out = out + ("\\" * (bs * 2 + 1)) + '"'
            bs = 0
        else:
            if bs > 0:
                out = out + ("\\" * bs)
                bs = 0
            out = out + ch
    if bs > 0:
        out = out + ("\\" * (bs * 2))
    return out + '"'


def _join_cmd(args: list[str]) -> str:
    parts: list[str] = []
    for a in args:
        parts.append(_quote_win_arg(a))
    return " ".join(parts)


class TimeoutExpired:
    """Exception marker raised when a child process exceeds its timeout."""

    cmd: str
    timeout: float
    msg: str

    def __init__(self, cmd: str = "", timeout: float = 0.0, msg: str = "") -> None:
        self.cmd = cmd
        self.timeout = timeout
        self.msg = msg if len(msg) > 0 else f"Command '{cmd}' timed out after {timeout} seconds"


class CompletedProcess:
    """Result container returned by `subprocess.run`."""

    args: list[str]
    returncode: int
    stdout: str
    stderr: str

    def __init__(
        self,
        args: list[str],
        returncode: int,
        stdout: str = "",
        stderr: str = "",
    ) -> None:
        self.args = args
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


class Popen:
    """Spawned child process backed by Win64 `CreateProcessA`."""

    args: list[str]
    cwd: str
    pid: int
    returncode: int

    def __init__(
        self,
        args: list[str],
        cwd: str = "",
        stdout: int = 0,
        stderr: int = 0,
    ) -> None:
        _so: int = stdout
        _se: int = stderr
        self.args = args
        self.cwd = cwd
        cmd: str = _join_cmd(args)
        rc: int = proc_spawn(cmd, cwd, False)
        self.pid = rc if rc > 0 else 0
        self.returncode = 0 if rc > 0 else -1

    def poll(self) -> int:
        return self.returncode

    def wait(self) -> int:
        return self.returncode

    def terminate(self) -> None:
        return


def run(args: list[str], cwd: str = "", check: bool = False) -> CompletedProcess:
    cmd: str = _join_cmd(args)
    rc: int = proc_spawn(cmd, cwd, True)
    if check and rc != 0:
        raise RuntimeError("Subprocess failed")
    return CompletedProcess(args, rc, "", "")


def call(args: list[str], cwd: str = "") -> int:
    cmd: str = _join_cmd(args)
    return proc_spawn(cmd, cwd, True)


__all__ = [
    "DEVNULL",
    "PIPE",
    "STDOUT",
    "CompletedProcess",
    "Popen",
    "TimeoutExpired",
    "call",
    "run",
]
