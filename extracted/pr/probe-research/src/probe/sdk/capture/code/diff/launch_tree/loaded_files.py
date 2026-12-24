"""The source files this process has imported: code that ran, whatever git says of it."""

from __future__ import annotations

import os
import sys
import sysconfig

#: Where installed packages live, at any depth: the run's package list has them.
_PACKAGE_FOLDERS = frozenset({"site-packages", "dist-packages"})


def list_loaded_files() -> list[str]:
    """The `.py` files this process imported, installed packages and the standard library left out (an environment is
    often inside the repository)."""
    names = ("stdlib", "platstdlib", "purelib", "platlib")
    installed = tuple(os.path.join(sysconfig.get_path(name), "") for name in names if sysconfig.get_path(name))
    found: dict[str, None] = {}
    for module in list(sys.modules.values()):
        file = getattr(module, "__file__", None)
        if not isinstance(file, str) or not file.endswith(".py"):
            continue
        full = os.path.abspath(file)
        if not full.startswith(installed) and _PACKAGE_FOLDERS.isdisjoint(full.split(os.sep)):
            found[full] = None
    return list(found)
