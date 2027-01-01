"""Backend package and factory for target code generators."""

from __future__ import annotations

from pathlib import Path

from pyfasmc.backend.base import TargetBackend
from pyfasmc.backend.emitter import AsmEmitter, EmitResult, SourceMap
from pyfasmc.backend.linux64 import Linux64Backend
from pyfasmc.backend.win64 import Win64Backend

_BACKENDS: dict[str, type[TargetBackend]] = {
    "win64": Win64Backend,
    "linux64": Linux64Backend,
}


def get_backend(
    target: str,
    *,
    sdk_path: Path | None = None,
    opt_level: int = 1,
) -> TargetBackend:
    """Instantiate the TargetBackend registered for `target`."""
    cls = _BACKENDS.get(target)
    if cls is None:
        supported = ", ".join(sorted(_BACKENDS))
        raise ValueError(f"Unsupported target '{target}' (expected one of: {supported})")
    return cls(sdk_path=sdk_path, opt_level=opt_level)


__all__ = [
    "AsmEmitter",
    "EmitResult",
    "Linux64Backend",
    "SourceMap",
    "TargetBackend",
    "Win64Backend",
    "get_backend",
]
