"""Accio Agent Server."""

import tomllib
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path


def _stable_version():
    # Editable installs can retain stale distribution metadata after a version bump.
    source = Path(__file__).resolve().parents[1]
    if source.name == "src" and (source.parent / "pyproject.toml").is_file():
        return tomllib.loads((source.parent / "pyproject.toml").read_text())["project"]["version"]
    for package in ("stable", "accio-stable"):
        try:
            return version(package)
        except PackageNotFoundError:
            pass
    return "unknown"


__version__ = _stable_version()
