"""runtime.json as the CLI writes it: `start.write_runtime` (which the tap also carries), plus what only the CLI knows of
itself. The front door's `write_runtime` is this one."""

from __future__ import annotations

from pathlib import Path

from probe.foundation.service_api import start
from probe.foundation.version.version import VERSION, is_older

#: runtime.json's word that the CLI takes `--manual` (`session_marker.RUNTIME_MANUAL_FLAG`, restated: a lower layer). A
#: plugin newer than the CLI asks before it names the flag (`session_marker.rewrite_manual_flag`).
MANUAL_FLAG_KEY = "manual_flag"


def write_runtime(python: str, cli_version: str, *, root: Path | None = None, **notes: bool) -> bool:
    """Record the CLI's interpreter for every client. This release and any newer one takes `--manual`; an older one says so
    itself once it runs, if it does. True when the file was written."""
    if cli_version == VERSION or is_older(VERSION, cli_version):
        notes[MANUAL_FLAG_KEY] = True
    return start.write_runtime(python, cli_version, root=root, **notes)
