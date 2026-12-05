from mistralai.agents import _silence

# Direct submodule imports (`from mistralai.agents.pattern.hook import ...`) bypass the parent
# package's lazy `__getattr__`, so they import through `sdk_imports()` here too.
with _silence.sdk_imports():
    from . import connector, hook, sandbox_hook, tool

__all__ = ["connector", "hook", "sandbox_hook", "tool"]
