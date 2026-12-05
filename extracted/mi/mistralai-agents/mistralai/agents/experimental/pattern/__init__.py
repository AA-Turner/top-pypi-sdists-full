"""Experimental ready-made capabilities, grouped as in ``mistralai.agents.pattern``.

A minor release may change or remove them; promoting one drops the ``experimental.`` prefix.
"""

from mistralai.agents import _silence

# Direct submodule imports (`from mistralai.agents.experimental.pattern.tool import ...`) bypass the
# parent package's lazy `__getattr__`, so they import through `sdk_imports()` here too.
with _silence.sdk_imports():
    from . import connector, tool

__all__ = ["connector", "tool"]
