"""Point a warning that an answer raises at the caller's own line.

The SDK reads some answers in httpx response hooks, such as the client floor,
a deprecated kernel line or a caller notice. httpx calls a hook from inside its
own send, so a fixed ``stacklevel`` names a line in httpx or in the SDK. The
caller needs the line that made the call.
"""

from __future__ import annotations

import os
import sys

import httpx


def _folder(path: str) -> str:
    return os.path.dirname(os.path.abspath(path)) + os.sep


_INGEST = _folder(__file__)
# cmpnd_ingest never imports cmpnd, and the two packages ship side by side.
_SKIPPED = (_INGEST, os.path.join(os.path.dirname(_INGEST.rstrip(os.sep)), "cmpnd") + os.sep, _folder(httpx.__file__))


def stacklevel() -> int:
    """The ``stacklevel`` that points a warning at the first frame outside the SDK and httpx.

    Call it from the frame that calls ``warnings.warn``.
    """
    # Level 1 is the frame that calls warnings.warn, this function's caller.
    level = 1
    frame = sys._getframe(1)
    while frame.f_back is not None and frame.f_code.co_filename.startswith(_SKIPPED):
        frame = frame.f_back
        level += 1
    return level
