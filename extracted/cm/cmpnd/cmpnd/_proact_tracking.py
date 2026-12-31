"""Finds the package that records ``dspy.ProAct`` compiles as optimization runs.

The recording code ships apart from this SDK, as ``cmpnd_proact``. The SDK uses it
when it is installed, so a user neither imports nor registers it. The package offers
four functions:

- ``is_proact(optimizer)``: whether the package records this optimizer
- ``run_tracked_compile(...)``: records one compile, with the signature of
  ``_side_questions_patch._run_tracked_compile``
- ``patch_proact()`` and ``unpatch_proact()``: record each compile while
  ``cmpnd.auto_instrument()`` is on

Without the package, a compile runs and is not recorded.
"""

from __future__ import annotations

import importlib
import importlib.util
import logging
from typing import Any

logger = logging.getLogger(__name__)

_PACKAGE = "cmpnd_proact"
_FUNCTIONS = ("is_proact", "run_tracked_compile", "patch_proact", "unpatch_proact")

# Whether the warning about a package that does not work with this SDK was given.
_warned = False


def tracking_package() -> Any:
    """The installed ``cmpnd_proact``, or None when it is absent or does not work with this SDK.

    An installed package that does not work gets one warning per process, because the
    user expects their runs to be recorded.
    """
    if importlib.util.find_spec(_PACKAGE) is None:
        return None
    try:
        package = importlib.import_module(_PACKAGE)
        missing = [name for name in _FUNCTIONS if not callable(getattr(package, name, None))]
        if not missing:
            return package
        problem = f"it has no {', '.join(missing)}"
    except Exception as e:  # noqa: BLE001 — telemetry never fails the program
        problem = _describe(e)
    _warn_once(problem)
    return None


def _describe(error: Exception) -> str:
    return f"{type(error).__name__}: {error}"


def _warn_once(problem: str) -> None:
    global _warned
    if not _warned:
        _warned = True
        logger.warning(
            "cmpnd: cmpnd-proact does not work with this cmpnd, so ProAct runs are not recorded (%s)", problem
        )


def _call(name: str, *args: Any) -> Any:
    """Call one of the package's functions. None without the package, and when the function fails."""
    package = tracking_package()
    if package is None:
        return None
    try:
        return getattr(package, name)(*args)
    except Exception as e:  # noqa: BLE001 — telemetry never fails the program
        _warn_once(_describe(e))
        return None


def is_proact(optimizer: Any) -> bool:
    """Whether the installed package records ``optimizer``."""
    return bool(_call("is_proact", optimizer))


def run_tracked_compile(*args: Any, **kwargs: Any) -> Any:
    """Record one compile. Call it for an optimizer ``is_proact`` accepted.

    An error goes to the caller, as another optimizer's does. The compile may have run by
    then, so nothing here runs it again.
    """
    return tracking_package().run_tracked_compile(*args, **kwargs)


def patch_proact() -> None:
    """Record each compile from now on, when the package is installed."""
    _call("patch_proact")


def unpatch_proact() -> None:
    """Stop recording each compile, when the package is installed."""
    _call("unpatch_proact")
