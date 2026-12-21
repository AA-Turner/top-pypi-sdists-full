"""Start the helper the sandbox ships, or the copy a Workflow host installed.

The host's run command imports this module from the first place whose `BUNDLE_DIGEST` is the
host's: the packages of an interpreter the sandbox names for the helper, or the image's harness
directory. Otherwise it imports this module from the install directory. It then calls `run`, so
the command itself stays short.
Each call assumes the copy is whole and checks none of its files. A copy that lost a file fails
to import it, and `run` makes that happen before the operation starts. Such a copy exits with
`NOT_INSTALLED_EXIT_CODE`. The host then installs it again and runs the call once more, never
after its operation ran.
"""

import importlib.util
import sys
from pathlib import Path

from . import PROCESS_OPERATIONS, main

NOT_INSTALLED_EXIT_CODE = 3
"""How a helper run exits when the sandbox has no whole helper. The helper itself exits only
with 0, 1, 2 (a usage error), `COMMAND_NOT_STARTED_EXIT_CODE`, `OUTPUT_FILES_NOT_CREATED_EXIT_CODE`
or 128 plus a signal number."""

NOT_INSTALLED_MESSAGE = "sandbox helper is not installed"
"""What such a run writes on stderr, with the install directory and the reason."""


def run() -> int:
    """Run the operation the command line names, once the modules it needs are imported.

    Importing this module imported every module the file operations and `bash` use. The
    process operations import the `processes` package only when they run, and start a process
    server that imports its own module: both are loaded or found here, before the operation.
    """

    operation = sys.argv[1] if len(sys.argv) > 1 else ""
    if operation in PROCESS_OPERATIONS:
        try:
            # A lost __init__.py leaves a namespace package with no execute.
            from .processes import execute  # noqa: F401

            if importlib.util.find_spec(f"{__package__}.processes.server") is None:
                raise ImportError("the process server module is missing")
        except ImportError as error:
            return _not_installed(str(error))
    return main()


def _not_installed(reason: str) -> int:
    # This file is <home>/mistralai/vibe/harness/sandbox_helpers/installed.py: one directory per
    # part of its module name.
    home = Path(__file__).absolute().parents[__name__.count(".")]
    sys.stderr.write(f"{NOT_INSTALLED_MESSAGE} in {home}: {reason}\n")
    return NOT_INSTALLED_EXIT_CODE
