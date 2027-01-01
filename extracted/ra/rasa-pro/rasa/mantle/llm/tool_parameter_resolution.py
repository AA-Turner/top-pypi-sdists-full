"""Resolve ``@tool`` parameter annotations to the types the schema maps.

Resolution unwraps ``Annotated`` and ``Optional`` layers, finds the structured
annotations (``Literal``, ``TypedDict``, ``Enum``, models, dataclasses, and
``dict``/``list`` of them), and maps plain Python types to JSON types.
"""

from __future__ import annotations

import dataclasses
import inspect
import types
import typing
from collections.abc import Callable, Iterator
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Annotated, Any, Literal

from pydantic import BaseModel
from typing_extensions import is_typeddict

from rasa.mantle.tools.constants import SCHEMA_EXCLUDED_TOOL_PARAMETERS

PYTHON_TYPE_TO_JSON_TYPE: dict[Any, str] = {
    int: "integer",
    float: "number",
    Decimal: "number",
    bool: "boolean",
    str: "string",
}


# Strings with a JSON Schema ``format``. Pydantic writes the same schema for
# these inside models and dataclasses, so a parameter gets it too.
FORMATTED_STRING_TYPES: dict[Any, str] = {
    datetime: "date-time",
    date: "date",
}


@dataclasses.dataclass(frozen=True)
class ParameterAnnotations:
    """The annotations of a tool's parameters after resolving string annotations.

    Attributes:
        resolved: The type of each parameter that resolved, by parameter name.
        unresolved: The cause for each parameter whose annotation could not be
            resolved, by parameter name.
    """

    resolved: dict[str, Any]
    unresolved: dict[str, str]


def resolve_parameter_annotations(func: Callable[..., Any]) -> ParameterAnnotations:
    """Resolve each schema-relevant parameter annotation of ``func`` on its own.

    ``typing.get_type_hints`` fails for the whole signature when one name is
    unavailable at runtime. Resolving per parameter keeps an unresolvable name
    on an excluded parameter, such as a ``TYPE_CHECKING``-only ``ToolContext``,
    from affecting the others.

    Unannotated parameters and the return type are left out.
    """
    namespace = getattr(inspect.unwrap(func), "__globals__", {})
    resolved: dict[str, Any] = {}
    unresolved: dict[str, str] = {}
    for name, annotation in getattr(func, "__annotations__", {}).items():
        if name == "return" or name in SCHEMA_EXCLUDED_TOOL_PARAMETERS:
            continue
        # get_type_hints accepts any object that carries ``__annotations__``;
        # a holder for one annotation is how to resolve a single parameter.
        holder = types.SimpleNamespace(__annotations__={name: annotation})
        try:
            resolved[name] = typing.get_type_hints(
                holder, globalns=namespace, include_extras=True
            )[name]
        except Exception as exc:
            unresolved[name] = f"{type(exc).__name__}: {exc}"
    return ParameterAnnotations(resolved=resolved, unresolved=unresolved)


def annotation_layers(annotation: Any) -> Iterator[Any]:
    """Yield an annotation, then each type it wraps in ``Annotated`` or ``T | None``."""
    while True:
        yield annotation
        if typing.get_origin(annotation) is Annotated:
            annotation = typing.get_args(annotation)[0]
            continue
        inner = _optional_inner(annotation)
        if inner is None:
            return
        annotation = inner


def unwrap_annotation(annotation: Any) -> Any:
    """Return the annotation without ``Annotated`` or ``Optional`` wrappers."""
    return list(annotation_layers(annotation))[-1]


def is_optional(annotation: Any) -> bool:
    """Return whether the annotation is ``Optional[T]`` or ``T | None``."""
    return any(
        _optional_inner(layer) is not None for layer in annotation_layers(annotation)
    )


def is_structured(annotation: Any) -> bool:
    """Return whether the annotation's JSON value is already the Python value."""
    annotation = unwrap_annotation(annotation)
    if typing.get_origin(annotation) is Literal or is_typeddict(annotation):
        return True
    if isinstance(annotation, type) and (
        issubclass(annotation, (Enum, BaseModel))
        or dataclasses.is_dataclass(annotation)
    ):
        return True
    origin = typing.get_origin(annotation)
    if origin is dict:
        return True
    if origin is list:
        args = typing.get_args(annotation)
        return bool(args) and is_structured(args[0])
    return False


def is_union(annotation: Any) -> bool:
    """Return whether the annotation is ``Union[...]`` or ``A | B``."""
    return isinstance(annotation, types.UnionType) or (
        typing.get_origin(annotation) is typing.Union
    )


def _optional_inner(annotation: Any) -> Any:
    """Return the annotation without its ``None`` branch, else ``None``.

    ``T | None`` gives ``T``. ``Union[A, B, None]`` gives ``Union[A, B]``, so the
    branches are described once, by the union rule, and ``null`` is added.
    """
    if not is_union(annotation):
        return None
    args = typing.get_args(annotation)
    if type(None) not in args:
        return None
    rest = [arg for arg in args if arg is not type(None)]
    if not rest:
        return None
    return rest[0] if len(rest) == 1 else typing.Union[tuple(rest)]
