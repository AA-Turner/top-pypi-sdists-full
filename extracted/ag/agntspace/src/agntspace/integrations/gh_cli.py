"""Finding the GitHub CLI (``gh``) on this computer.

``shutil.which("gh")`` searches the PATH of the server process, and that PATH is
not the one a person's terminal has. On macOS a server started by launchd (the
daemon, the desktop app) gets ``/usr/bin:/bin:/usr/sbin:/sbin``, so a ``gh``
installed with Homebrew in ``/opt/homebrew/bin`` or ``/usr/local/bin`` is not
found, and the page told the user the CLI "is not installed" while it was
(2026-12-05). This module looks on the PATH first and then in the places the
official installers put ``gh`` on each platform, so "not installed" means
nowhere this computer keeps it.
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path


def _known_locations() -> list[Path]:
    """Where the official installers put ``gh``, per platform."""
    if sys.platform == "darwin":
        return [Path("/opt/homebrew/bin/gh"), Path("/usr/local/bin/gh"), Path.home() / ".local/bin/gh"]
    if sys.platform == "win32":
        places: list[Path] = []
        for var in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
            base = os.environ.get(var)
            if base:
                places.append(Path(base) / "GitHub CLI" / "gh.exe")
        return places
    # Linux and other POSIX systems.
    return [
        Path("/usr/bin/gh"), Path("/usr/local/bin/gh"), Path("/home/linuxbrew/.linuxbrew/bin/gh"),
        Path("/snap/bin/gh"), Path.home() / ".local/bin/gh",
    ]


def find_gh() -> str | None:
    """The path of the ``gh`` executable, or None when this computer has none."""
    found = shutil.which("gh")
    if found:
        return found
    for place in _known_locations():
        if place.is_file() and os.access(place, os.X_OK):
            return str(place)
    return None
