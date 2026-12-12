"""Old path for :mod:`testmu._executor_log` (shared by v3 and v4).

``testmu._helpers._executor_log`` resolves here through the alias table, so this module
IS the shared one: same object, same state, and a patch through either path
lands on the real module."""
import sys

from testmu import _executor_log as _shared

sys.modules[__name__] = _shared
