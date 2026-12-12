"""Old path for :mod:`testmu._execute_custom_script` (shared by v3 and v4).

``testmu._helpers.execute_custom_script`` resolves here through the alias table, so this module
IS the shared one: same object, same state, and a patch through either path
lands on the real module."""
import sys

from testmu import _execute_custom_script as _shared

sys.modules[__name__] = _shared
