"""A cache key for "this app" that can never collide with another app.

Several routes keep small module-level caches per app (the pipeline summary,
goals progress, finance summary and analytics, capabilities) so that test
fixtures and multiple apps in one process do not share entries. They used to
key them by ``id(request.app)``, but Python reuses an object's id once the
object is garbage-collected. A new app could then be served a dead app's cached
answer. Measured 2026-11-02: inside a large test run, a healthy pipeline
watcher was shown the previous test's "no free disk space" explanation.

``app_cache_key`` gives each app a number from a counter that only goes up,
stored on ``app.state`` the first time it is asked, so no two apps in a
process ever share a key.
"""

from __future__ import annotations

import itertools
import threading
from typing import Any

_COUNTER = itertools.count(1)
_LOCK = threading.Lock()
_ATTR = "_agntspace_cache_key"


def app_cache_key(app: Any) -> int:
    """This app's cache key: unique for the life of the process, never reused."""
    state = getattr(app, "state", None)
    key = getattr(state, _ATTR, None) if state is not None else None
    if key is None:
        with _LOCK:
            key = getattr(state, _ATTR, None) if state is not None else None
            if key is None:
                key = next(_COUNTER)
                if state is not None:
                    setattr(state, _ATTR, key)
    return int(key)
