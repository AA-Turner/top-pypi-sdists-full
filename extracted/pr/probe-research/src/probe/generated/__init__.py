"""Files generated from the API schema and the shared contracts."""

from __future__ import annotations

import importlib


def __getattr__(name: str):
    """`probe.generated.models` after a bare `import probe`: the SDK used to load it, and scripts read it that way.
    Loaded on first use, since building the whole API costs over a second."""
    if name == "models":
        return importlib.import_module(f"{__name__}.models")
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
