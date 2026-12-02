"""Warnings that a block of local checks raises, shown once each."""

import contextlib
import warnings
from collections.abc import Generator


@contextlib.contextmanager
def warnings_once() -> Generator[None, None, None]:
    """Show each distinct warning raised inside the block once, when it ends.

    Python shows a warning once per place, but every ``catch_warnings`` a
    library enters resets that, so a model fitted by each local check warns
    once per check. The caller's filters still apply, ``error`` included.
    """
    caught: list[warnings.WarningMessage] | None = []
    try:
        with warnings.catch_warnings(record=True) as caught:
            yield
    finally:
        shown: set[tuple[type[Warning], str]] = set()
        for warning in caught or ():
            key = (warning.category, str(warning.message))
            if key not in shown:
                shown.add(key)
                warnings.warn_explicit(
                    warning.message,
                    warning.category,
                    warning.filename,
                    warning.lineno,
                    source=warning.source,
                )
