"""Help with no service (D15, anthrogen 12-17 J): `probe <cmd> --help` printed by a local child that writes nothing.

The shim stays stdlib-only and public, so the CLI's own parser decides in the child, a private module it starts by
name (`probe.cli.help_child`); the shim only skips calls with no `--help` word at all. Stdlib only.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

#: Set on the help child: `probe.cli.main` prints help and returns before any start-up write, and a shim
#: entered under it never starts another child (no loop).
HELP_ONLY_ENV = "PROBE_HELP_ONLY"
#: The help child's exit when the parser says the call is not help (`notes delete --note --help`): it printed nothing.
NOT_HELP_EXIT = 99
HELP_FLAG = "--help"
#: The help child, in the private CLI package: started by name, never imported (this package is public, and the SDK
#: alone has no CLI: no child then, and the shim says its own error).
HELP_CHILD_MODULE = "probe.cli.help_child"


def can_be_help(argv: list[str]) -> bool:
    """Could `probe <argv>` be help? Only with a `--help` before `--` (the parser decides the rest), and never
    inside a help child (HELP_ONLY_ENV): it would start another."""
    words = argv[: argv.index("--")] if "--" in argv else argv
    return not os.environ.get(HELP_ONLY_ENV) and HELP_FLAG in words


def run_local_help(argv: list[str]) -> int | None:
    """0 once the help child printed help on this terminal. None: not help (nothing printed), or the child
    could not start or failed (an install that cannot import): the shim then says its own error. Run from the folder `probe` loads from, so a `probe/` in the working
    folder cannot stand in for it."""
    if not can_be_help(argv) or not _has_cli_package():
        return None
    home = str(Path(__file__).resolve().parents[3])  # the folder holding `probe/`
    try:
        status = subprocess.call([sys.executable, "-m", HELP_CHILD_MODULE, *argv], cwd=home,
                                 env={**os.environ, HELP_ONLY_ENV: "1"})
    except OSError:
        return None
    except KeyboardInterrupt:  # Ctrl-C while help prints: the shell's usual end, never a traceback
        return 130
    return 0 if status == 0 else None  # only help printed is help: anything else keeps the shim's own error


def _has_cli_package() -> bool:
    """Is the private CLI package installed beside this one? Looked up, never imported."""
    import importlib.util

    try:
        return importlib.util.find_spec(HELP_CHILD_MODULE.rpartition(".")[0]) is not None
    except (ImportError, ValueError):
        return False
