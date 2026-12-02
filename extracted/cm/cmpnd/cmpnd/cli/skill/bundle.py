"""The skill files this package ships, and the version they carry."""

from __future__ import annotations

import hashlib
import importlib.metadata
import importlib.resources
from importlib.resources.abc import Traversable

#: SKILL.md holds this where it states its version. The installer writes the
#: package version in its place, so the source never needs a version edit.
VERSION_PLACEHOLDER = "{{cmpnd_version}}"
_VERSIONED_FILE = "SKILL.md"

#: Files a source tree can hold that are not part of the skill.
_SKIPPED_NAMES = frozenset({"__pycache__", ".DS_Store"})
_SKIPPED_SUFFIXES = (".pyc", ".pyo")


def cli_version() -> str:
    try:
        return importlib.metadata.version("cmpnd")
    except importlib.metadata.PackageNotFoundError:
        return "0+unknown"


def digest(payload: bytes) -> str:
    return "sha256:" + hashlib.sha256(payload).hexdigest()


def _walk(node: Traversable, prefix: str, out: dict[str, bytes]) -> None:
    for child in sorted(node.iterdir(), key=lambda c: c.name):
        if child.name in _SKIPPED_NAMES or child.name.endswith(_SKIPPED_SUFFIXES):
            continue
        rel = f"{prefix}{child.name}"
        if child.is_dir():
            _walk(child, rel + "/", out)
        else:
            out[rel] = child.read_bytes()


def source_files() -> dict[str, bytes]:
    """Every bundled file as the package holds it, keyed by its POSIX path inside the skill folder."""
    out: dict[str, bytes] = {}
    _walk(importlib.resources.files("cmpnd") / "skill_bundle", "", out)
    return out


def render(source: dict[str, bytes], version: str) -> dict[str, bytes]:
    """The files an install writes: SKILL.md with the package version in place of its placeholder."""
    out = dict(source)
    if _VERSIONED_FILE in out:
        out[_VERSIONED_FILE] = out[_VERSIONED_FILE].replace(VERSION_PLACEHOLDER.encode(), version.encode())
    return out


def files() -> dict[str, bytes]:
    """Every file an install of this package's skill writes."""
    return render(source_files(), cli_version())


def version_key(version: str) -> tuple[int, ...]:
    """A sortable key for a release version such as ``0.91.0``.

    Each dot-separated part counts by its leading digits, so a local or
    pre-release suffix never raises.
    """
    key: list[int] = []
    for part in version.split("."):
        digits = ""
        for ch in part:
            if not ch.isdigit():
                break
            digits += ch
        key.append(int(digits) if digits else 0)
    return tuple(key)
