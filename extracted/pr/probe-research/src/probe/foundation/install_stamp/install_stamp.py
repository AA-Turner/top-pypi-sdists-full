"""Who answers this process's install stamp (install-audit C2): the CLI sets a reader, analytics calls it once.

A seam in the lowest layer, so neither imports the other: analytics sits below the CLI and costs ~20 ms to
load, too much for every `probe` command to pay just to hand it a reader.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping

_source: Callable[[], Mapping[str, object]] | None = None


def set_install_source(source: Callable[[], Mapping[str, object]] | None) -> None:
    """`source` answers `{install_attempt, profile}` (or `{}`); None takes it away."""
    global _source
    _source = source


def get_install_source() -> Callable[[], Mapping[str, object]] | None:
    return _source
