"""Old path for :mod:`testmu._custom_execution_query` (shared by v3 and v4).

``testmu._helpers.custom_execution_query`` resolves here through the alias table, so this module
IS the shared one: same object, same state, and a patch through either path
lands on the real module."""
import sys

from testmu import _custom_execution_query as _shared

sys.modules[__name__] = _shared
