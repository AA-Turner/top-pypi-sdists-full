"""retired_mark: no service starts for background work on this computer until a new sign-in (a login Probe refused
for good, or Probe uninstalled here)."""

from .refusal import get_retired_refusal
from .retired_mark import (
    LOGIN_REFUSED_NOTICE,
    OFF_HERE_NOTICE,
    UNINSTALLED_HERE,
    DepartedComputers,
    RetiredMark,
    TurnedOnHere,
    clear_retired_mark,
    clear_uninstalled_here_mark,
    describe_retired,
    explain_no_service,
    get_fingerprint,
    get_off_here_notice,
    get_retired_notice,
    is_uninstalled_here,
    load_departed_computers,
    load_retired_mark,
    save_retired_mark,
    save_uninstalled_here_mark,
)

__all__ = [
    "LOGIN_REFUSED_NOTICE",
    "OFF_HERE_NOTICE",
    "UNINSTALLED_HERE",
    "DepartedComputers",
    "RetiredMark",
    "TurnedOnHere",
    "clear_retired_mark",
    "clear_uninstalled_here_mark",
    "describe_retired",
    "explain_no_service",
    "get_fingerprint",
    "get_off_here_notice",
    "get_retired_notice",
    "get_retired_refusal",
    "is_uninstalled_here",
    "load_departed_computers",
    "load_retired_mark",
    "save_retired_mark",
    "save_uninstalled_here_mark",
]
