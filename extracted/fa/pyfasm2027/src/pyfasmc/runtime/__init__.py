"""Runtime emitters for Win64 and Linux64 targets."""

from pyfasmc.runtime.win64_runtime import (
    emit_win64_runtime_tree_shaken,
    resolve_needed_runtime,
)

__all__ = ["emit_win64_runtime_tree_shaken", "resolve_needed_runtime"]
