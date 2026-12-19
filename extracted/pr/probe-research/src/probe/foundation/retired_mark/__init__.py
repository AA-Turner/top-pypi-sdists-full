"""retired_mark: no service starts for background work on this computer until a new sign-in (a login Probe refused
for good, or Probe uninstalled here)."""

from .retired_mark import (
    UNINSTALLED_HERE,
    DepartedComputers,
    RetiredMark,
    TurnedOnHere,
    clear_retired_mark,
    clear_uninstalled_here_mark,
    get_fingerprint,
    is_uninstalled_here,
    load_departed_computers,
    load_retired_mark,
    save_retired_mark,
    save_uninstalled_here_mark,
)

__all__ = [
    "UNINSTALLED_HERE",
    "DepartedComputers",
    "RetiredMark",
    "TurnedOnHere",
    "clear_retired_mark",
    "clear_uninstalled_here_mark",
    "get_fingerprint",
    "is_uninstalled_here",
    "load_departed_computers",
    "load_retired_mark",
    "save_retired_mark",
    "save_uninstalled_here_mark",
]
