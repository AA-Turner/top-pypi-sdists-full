"""Deprecation of the Redis lock stores that ``AtomicRedisLockStore`` replaces.

``RedisLockStore`` and ``ConcurrentRedisLockStore`` stay available, so code
that builds on them keeps working. Creating one of them, or a subclass, warns
once per process and class.
"""

from __future__ import annotations

import threading
from typing import Set, Text

from rasa.shared.utils.io import raise_warning

DEPRECATED_SINCE_VERSION = "3.23.0"
ATOMIC_DEFAULT_VERSION = "3.24.0"
# Why switching between the stores cannot be rolled out instance by instance.
SWITCHING_CONDITION = (
    "Switching needs all instances of an agent updated at once, because the "
    "stores use different Redis keys."
)

_warned_classes: Set[type] = set()
_warned_lock = threading.Lock()


def warn_deprecated_lock_store(store_cls: type, deprecated_name: Text) -> None:
    """Warn that ``store_cls`` is, or builds on, the deprecated ``deprecated_name``.

    Warns once per process for each class, and not for a class that
    :func:`mark_deprecation_reported` already covered.
    """
    if not _claim(store_cls):
        return
    if store_cls.__name__ == deprecated_name:
        subject = f"'{deprecated_name}' is deprecated"
    else:
        subject = (
            f"'{store_cls.__module__}.{store_cls.__qualname__}' builds on "
            f"'{deprecated_name}', which is deprecated"
        )
    raise_warning(
        f"{subject} since Rasa {DEPRECATED_SINCE_VERSION}. 'AtomicRedisLockStore' "
        f"(lock store type 'atomic_redis') replaces it. {SWITCHING_CONDITION}",
        FutureWarning,
        stacklevel=4,
    )


def mark_deprecation_reported(store_cls: type) -> bool:
    """Record that the caller reports the deprecation of ``store_cls`` itself.

    Returns:
        False if the deprecation of ``store_cls`` was already reported in this
        process, so the caller should not report it again.
    """
    return _claim(store_cls)


def _claim(store_cls: type) -> bool:
    with _warned_lock:
        if store_cls in _warned_classes:
            return False
        _warned_classes.add(store_cls)
        return True
