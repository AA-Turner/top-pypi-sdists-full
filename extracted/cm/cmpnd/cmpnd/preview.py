"""Preview APIs: durable outputs and private program routes.

These APIs are a preview. They are unstable, and any release may change or
remove them. They work only for organizations that have the preview enabled.

- :class:`Durable` marks an outer DSPy output whose value the platform keeps
  after the run's result expires:
  ``page: Annotated[str, cmpnd.preview.Durable] = dspy.OutputField()``.
- :class:`Route` declares a private route on a ``cmpnd.Program``. A GET reads a
  bundled HTML page or a durable field's :func:`latest` value or
  :func:`history`, and a POST submits a run.

This module imports only the standard library, so the trace callback and the
deploy path can read :class:`Durable` without loading dspy.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

__all__ = ["Durable", "Route", "Selection", "history", "latest"]


class Durable:
    """Mark an outer DSPy output with ``Annotated[T, cmpnd.preview.Durable]`` to keep it after result expiry."""


@dataclass(frozen=True)
class Selection:
    """The publications of one durable field a GET route reads.

    Build one with :func:`latest` or :func:`history`. ``limit`` is None for the
    latest publication.
    """

    field: str
    limit: int | None = None


def latest(field: str) -> Selection:
    """Select the last successful run that returned this durable field."""
    return Selection(field)


def history(field: str, *, limit: int) -> Selection:
    """Select up to limit publications of this durable field, newest first."""
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("Pass an integer from 1 through 100 for limit")
    return Selection(field, limit)


@dataclass(frozen=True)
class Route:
    """A literal path and the outer fields a private request may use."""

    method: str
    path: str
    output: str | Selection
    inputs: tuple[str, ...] = ()
    file: str | None = None

    def __post_init__(self) -> None:
        if self.method == "GET" and self.file is None and not isinstance(self.output, Selection):
            raise TypeError("Pass cmpnd.preview.latest(field) or cmpnd.preview.history(field, limit=...) for output")

    @staticmethod
    def asset(path: str, file: str) -> Route:
        """Read an explicitly included HTML page from this version's bundle."""
        if not file.endswith(".html") or "\\" in file or any(p in ("", ".", "..") for p in file.split("/")):
            raise ValueError("An asset needs a bundle-relative .html file name")
        return Route("GET", path, "", file=file)

    @staticmethod
    def get(path: str, *, output: Selection) -> Route:
        """Read a durable field without running the program."""
        return Route("GET", path, output)

    @staticmethod
    def post(path: str, *, inputs: Sequence[str], output: str) -> Route:
        """Submit a run with only these inputs and select its response field."""
        if isinstance(inputs, str):
            raise TypeError("Pass input names as a list")
        return Route("POST", path, output, tuple(inputs))

    def _manifest(self) -> dict[str, Any]:
        if self.file is not None:
            return {"method": self.method, "path": self.path, "asset": self.file}
        if isinstance(self.output, Selection):
            route = {"method": self.method, "path": self.path, "output": self.output.field}
            if self.output.limit is None:
                return {**route, "selector": "latest"}
            return {**route, "selector": "history", "limit": self.output.limit}
        return {"method": self.method, "path": self.path, "output": self.output, "inputs": self.inputs}
