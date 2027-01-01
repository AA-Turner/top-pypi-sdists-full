"""User-facing failures with a known remedy (standard library only).

The command line prints these messages without a traceback. API callers can
still catch the built-in base classes.
"""

from __future__ import annotations

STRUCTURAL_BACKEND_HINT = (
    "Default structural mode on CPU or pre-Ada GPUs requires optional PyTorch weights support. "
    'Install with: pip install "parallax-align[torch]"  '
    "(or pass --fast for pure-CPU mode with zero GPU/PyTorch required)."
)


class OptionalDependencyError(ImportError):
    """A selected execution path needs an optional package that is not installed."""


class DownloadError(OSError):
    """Pretrained weights or a prebuilt database could not be fetched."""


def missing_structural_backend(exc: ImportError) -> OptionalDependencyError | None:
    """Translate an absent torch/transformers package; leave a broken installation visible."""
    if isinstance(exc, OptionalDependencyError):
        return exc
    package = str(exc.name or "").partition(".")[0]
    if isinstance(exc, ModuleNotFoundError) and package in ("torch", "transformers"):
        return OptionalDependencyError(STRUCTURAL_BACKEND_HINT, name=package)
    return None
