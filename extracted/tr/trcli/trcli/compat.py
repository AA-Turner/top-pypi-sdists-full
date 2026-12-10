"""Compatibility shims for third-party dependencies that rely on private CPython APIs.

This module must be imported before any dependency that is affected (see ``trcli/__init__.py``).
"""

import dataclasses


def ensure_dataclasses_missing_type() -> bool:
    """Provide ``dataclasses._MISSING_TYPE`` when the running Python no longer has it.

    Python 3.15 replaced the type behind ``dataclasses.MISSING`` with a ``sentinel`` and removed the private
    ``dataclasses._MISSING_TYPE``. pyserde (all releases up to and including 0.32.2) still uses that private
    name at import time, so ``import serde`` raises ``AttributeError`` and every trcli command fails.

    The replacement is a small stand-in with the two behaviours pyserde relies on:
      * ``isinstance(value, dataclasses._MISSING_TYPE)`` is true only for ``dataclasses.MISSING``
      * ``dataclasses._MISSING_TYPE()`` returns ``dataclasses.MISSING``

    This is a no-op on Python versions that still provide ``dataclasses._MISSING_TYPE`` (3.10 - 3.14), so
    their behaviour is unchanged.

    TODO: remove once the minimum supported pyserde no longer references ``dataclasses._MISSING_TYPE``.

    :returns: True if the stand-in was installed, False if the attribute already existed.
    """
    if hasattr(dataclasses, "_MISSING_TYPE"):
        return False

    class _MissingMeta(type):
        def __instancecheck__(cls, instance):
            return instance is dataclasses.MISSING

    class _MISSING_TYPE(metaclass=_MissingMeta):
        def __new__(cls):
            return dataclasses.MISSING

    dataclasses._MISSING_TYPE = _MISSING_TYPE
    return True
