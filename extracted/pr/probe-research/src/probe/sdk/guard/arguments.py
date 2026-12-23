"""Arguments Probe cannot use (Revision 5, "Unknown / wrong argument to a Probe call"): each is dropped with one warning
naming it, and the call goes on without it. `PROBE_STRICT=1` and the CLI raise as before."""

from __future__ import annotations

import sys
from collections.abc import Collection

from .. import errors
from ...foundation.safe_warn import safe_warn as _diagnostics
from .guard import is_strict


def drop_unknown_arguments(call: str, kw: dict, known: Collection[str]) -> list[str]:
    """Drop from ``kw`` every name ``call`` does not take, one warning each, before anything runs. The names dropped."""
    if is_strict():
        return []
    dropped = sorted(set(kw) - set(known))
    for name in dropped:
        kw.pop(name)
        warn_dropped(call, name, f"{call} takes no argument of that name")
    return dropped


def drop_bad_argument(call: str, kw: dict, exc: BaseException) -> bool:
    """Whether ``exc`` refused one of ``kw``'s arguments before anything was sent (`errors.BadArgument`); it is
    dropped from ``kw`` with a warning, and the caller tries again without it."""
    name = getattr(exc, "argument", None)
    if is_strict() or not isinstance(exc, errors.BadArgument) or exc.status is not None or name not in kw:
        return False
    kw.pop(name)
    warn_dropped(call, name, str(exc))
    return True


def warn_dropped(call: str, name: str, why: str) -> None:
    """Say ``call`` ignored ``name``, at the script's line."""
    _diagnostics.warn(f"probe: {call} ignored {name}= ({why}); it goes on without it.",
                      stacklevel=_find_script_level())


def _find_script_level() -> int:
    """The ``stacklevel`` from `warn_dropped` to the first frame outside Probe: the line that called it, however many
    of Probe's own calls (a `probe.log` handing on to `run.log`) sit between. The guard's wrappers are not counted."""
    frame = sys._getframe(2)  # `warn_dropped`'s caller
    level = 2
    while frame is not None and str(frame.f_globals.get("__name__", "")).startswith("probe."):
        frame = frame.f_back
        while frame is not None and _diagnostics.is_wrapper_code(frame.f_code):
            frame = frame.f_back
        level += 1
    return level
