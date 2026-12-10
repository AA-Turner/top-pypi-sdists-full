"""`probe.init()`'s file exclusions, read once before any retry: one it cannot read never leaves the run capturing
with fewer exclusions than the script asked for (Revision 5; review of PR #6925, finding 5)."""

from __future__ import annotations

from ...foundation.safe_warn import safe_warn
from ..guard import is_strict
from ..recording_rules import recording_rules as _rules

#: Words in an argument name that read as a mistyped file exclusion (`ignores=`, `ignore_patterns=`, `exclude=`).
_EXCLUSION_WORDS = ("ignor", "exclu")
#: What a run captures from disk: turned off together when its exclusions cannot be read.
_CAPTURE_SWITCHES = ("capture_outputs", "capture_reads", "snapshot")


def settle_capture_exclusions(kw: dict, dropped: list[str]) -> None:
    """Read ``kw["ignore"]`` once, as patterns: each one it can is kept, the rest named in a warning. With none it can
    read, or a dropped argument (``dropped``) that reads as a mistyped exclusion, the run captures no files or code,
    so nothing the script meant to leave out is uploaded. `PROBE_STRICT=1` raises as before (init reads it later)."""
    if is_strict():
        return
    unread = [name for name in dropped if any(word in name.lower() for word in _EXCLUSION_WORDS)]
    if kw.get("ignore") is not None:
        kept, refused, is_readable = _rules.read_ignore_argument(kw["ignore"])
        if refused and kept:
            safe_warn.warn(f"probe: probe.init left out {len(refused)} entr{'y' if len(refused) == 1 else 'ies'} of "
                           f"ignore= that {'is' if len(refused) == 1 else 'are'} not a pattern "
                           f"({safe_warn.join(safe_warn.describe(item) for item in refused[:3])}); the rest apply.",
                           stacklevel=4)
        if is_readable and (kept or not refused):
            kw["ignore"] = kept
        else:
            kw.pop("ignore")
            unread.append("ignore")
    if unread:
        for name in _CAPTURE_SWITCHES:
            kw[name] = False
        safe_warn.warn(f"probe: probe.init could not read {', '.join(f'{name}=' for name in unread)} as file "
                       "exclusions, so this run captures no files or code (nothing it meant to leave out is "
                       "uploaded). Pass ignore= as gitignore-style patterns.", stacklevel=4)
