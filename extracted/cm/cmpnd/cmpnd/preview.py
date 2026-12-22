"""Preview APIs: durable outputs and private program routes.

These APIs are a preview. They are unstable, and any release may change or
remove them. They work only for organizations that have the preview enabled.

- :class:`Durable` marks an outer DSPy output whose value the platform keeps
  after the run's result expires:
  ``page: Annotated[str, cmpnd.preview.Durable] = dspy.OutputField()``.
- :class:`Route` gives a Python callable a private GET or POST path. GET can
  also read an :func:`asset`, :func:`latest` value or :func:`history`.

This module imports only the standard library, so the trace callback and the
deploy path can read :class:`Durable` without loading dspy.
"""

from __future__ import annotations

import inspect
import types
import typing
from collections.abc import Callable
from dataclasses import dataclass
from http import HTTPStatus
from typing import Any

__all__ = ["Durable", "Error", "Route", "Selection", "asset", "history", "latest"]

_OMITTED = object()


class Error:
    """Return a 400–599 response from a route. An explicit None sends JSON null."""

    def __init__(self, status: int, body: Any = _OMITTED):
        if type(status) is not int or not 400 <= status <= 599:
            raise ValueError("Pass an HTTP status from 400 through 599")
        self.status = status
        if body is _OMITTED:
            try:
                reason = HTTPStatus(status).phrase
            except ValueError:
                reason = "Unknown Status"
            body = {"error": reason}
        self.body = body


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
class _Asset:
    file: str


def asset(file: str) -> _Asset:
    """Read an HTML file included with ``cmpnd deploy --include``."""
    if not file.endswith(".html") or "\\" in file or any(p in ("", ".", "..") for p in file.split("/")):
        raise ValueError("Pass a relative path to an .html file")
    return _Asset(file)


def _durable_fields(result: Any) -> list[str]:
    if typing.get_origin(result) in (typing.Union, types.UnionType):  # pyright: ignore[reportDeprecated]
        return list(dict.fromkeys(name for t in typing.get_args(result) for name in _durable_fields(t)))
    if not isinstance(result, type) or result is Error:
        return []
    fields = getattr(result, "output_fields", None)
    if fields is None:
        fields = getattr(result, "model_fields", None)
    if fields is not None:
        return [name for name, field in fields.items() if Durable in field.metadata]
    names = []
    for name, hint in typing.get_type_hints(result, include_extras=True).items():
        if typing.get_origin(hint) in (typing.Required, typing.NotRequired):
            hint = typing.get_args(hint)[0]
        if Durable in getattr(hint, "__metadata__", ()):
            names.append(name)
    return names


@dataclass(frozen=True)
class Route:
    """Expose only the declared handler at a literal method and path."""

    method: str
    path: str
    handler: Callable[..., Any] | Selection | _Asset

    def __post_init__(self) -> None:
        if self.method not in ("GET", "POST"):
            raise ValueError("Use Route.get or Route.post")
        if self.method == "GET" and isinstance(self.handler, (Selection, _Asset)):
            return
        if not callable(self.handler):
            raise TypeError(f"Pass a callable for {self.method} {self.path}")

    @staticmethod
    def get(path: str, fn: Callable[..., Any] | Selection | _Asset) -> Route:
        """Call fn with query arguments or read an asset or durable field."""
        return Route("GET", path, fn)

    @staticmethod
    def post(path: str, fn: Callable[..., Any]) -> Route:
        """Call fn with the JSON object's fields as keyword arguments."""
        return Route("POST", path, fn)

    def _manifest(self) -> dict[str, Any]:
        route = {"method": self.method, "path": self.path}
        handler = self.handler
        if isinstance(handler, _Asset):
            return {**route, "asset": handler.file}
        if isinstance(handler, Selection):
            if handler.limit is None:
                return {**route, "output": handler.field, "selector": "latest"}
            return {**route, "output": handler.field, "selector": "history", "limit": handler.limit}
        fn = getattr(handler, "forward", handler)
        params = inspect.signature(fn).parameters
        if any(p.kind not in (p.POSITIONAL_OR_KEYWORD, p.KEYWORD_ONLY) for p in params.values()):
            raise TypeError(f"Use named parameters for {self.method} {self.path}")
        result = typing.get_type_hints(fn, include_extras=True).get("return")
        return {
            **route,
            "callable": True,
            "inputs": list(params),
            "required": [p.name for p in params.values() if p.default is p.empty],
            "durable": _durable_fields(result),
        }
