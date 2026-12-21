"""Turn a ``SystemExit`` raised inside a command into the command's exit code."""

from __future__ import annotations

from typing import TextIO


def exit_status(error: SystemExit, stderr: TextIO) -> int:
    """Return the exit code Python itself would use for ``error``.

    ``None`` exits 0 and an int exits with that int. Anything else, such as
    the message from ``sys.exit("Set BITFAB_API_KEY")``, is printed to
    ``stderr`` and exits 1.
    """
    code = error.code
    if code is None:
        return 0
    if isinstance(code, int):
        return code
    print(code, file=stderr)
    return 1
