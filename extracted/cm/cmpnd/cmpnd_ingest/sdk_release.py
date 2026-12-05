"""Whether a cmpnd version names a published release.

A source tree's ``pyproject.toml`` holds ``0.0.0+source``, and the release writes the
real number into its own build only. ``0.0.0`` is never published, so a version whose
release segment is ``0.0.0`` names a tree that no release built, whatever follows it
(docs/plans/2026-12-02-sdk-releases-tracked-by-tags.md, "Unreleased versions").
"""

from __future__ import annotations

import re

_RELEASE_SEGMENT = re.compile(r"(\d+)\.(\d+)\.(\d+)")


def is_release(version: str) -> bool:
    """True when the version's release segment is ``X.Y.Z`` above ``0.0.0``."""
    match = _RELEASE_SEGMENT.match(version.strip())
    return match is not None and any(int(part) for part in match.groups())
