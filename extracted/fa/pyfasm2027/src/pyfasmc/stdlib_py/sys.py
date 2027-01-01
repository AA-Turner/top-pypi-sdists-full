"""Pure-FASM compiled `sys` stdlib module."""

from __future__ import annotations

from _pyfasmc_native import (
    sys_cmdline,
    sys_exit,
    sys_stderr_write,
    sys_stdin_read,
    sys_stdin_readline,
)

maxsize: int = 9223372036854775807
platform: str = "win32"
version_info: tuple[int, int, int] = (3, 12, 0)


def _split_cmdline(raw: str) -> list[str]:
    out: list[str] = []
    n: int = len(raw)
    i: int = 0
    while i < n:
        while i < n and (raw[i] == " " or raw[i] == "\t"):
            i += 1
        if i >= n:
            break
        parts: list[str] = []
        in_q: bool = False
        while i < n:
            ch: str = raw[i]
            if ch == '"':
                in_q = not in_q
                i += 1
                continue
            if not in_q and (ch == " " or ch == "\t"):
                break
            parts.append(ch)
            i += 1
        out.append("".join(parts))
    if len(out) == 0:
        out.append("")
    return out


argv: list[str] = _split_cmdline(sys_cmdline())
executable: str = argv[0]
path: list[str] = ["."]


class _Stdout:
    """Minimal stdout sink delegating to print()."""

    def write(self, text: str) -> int:
        print(text, end="")
        return len(text)

    def flush(self) -> None:
        pass


class _Stderr:
    """Minimal stderr sink backed by OS STD_ERROR_HANDLE / fd 2."""

    def write(self, text: str) -> int:
        sys_stderr_write(text)
        return len(text)

    def flush(self) -> None:
        pass


class _Stdin:
    """Minimal stdin stream backed by OS STD_INPUT_HANDLE / fd 0."""

    def readline(self) -> str:
        return sys_stdin_readline().replace("\r\n", "\n")

    def read(self) -> str:
        return sys_stdin_read().replace("\r\n", "\n")


stdin: _Stdin = _Stdin()
stdout: _Stdout = _Stdout()
stderr: _Stderr = _Stderr()


def exit(code: int = 0) -> None:
    sys_exit(code)


_recursion_limit: int = 1000


def getrecursionlimit() -> int:
    return _recursion_limit


def setrecursionlimit(limit: int) -> None:
    global _recursion_limit
    if limit < 1:
        raise ValueError("recursion limit must be greater than or equal to 1")
    _recursion_limit = limit
