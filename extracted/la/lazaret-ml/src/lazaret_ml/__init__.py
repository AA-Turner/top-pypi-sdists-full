"""lazaret: a gate between Hugging Face and a trusted model bucket."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("lazaret-ml")
except PackageNotFoundError:  # pragma: no cover - running from a bare source tree
    __version__ = "0.0.0"

__all__ = ["__version__"]
