"""JSON schemas for ``@tool`` parameter annotations.

Plain annotations map to JSON types directly. Annotations whose JSON value is
already the Python value (``Literal``, ``TypedDict``, ``dict[str, T]`` and
lists of those) are delegated to Pydantic, with its ``$defs`` inlined and its
``title`` keywords removed.
"""

from __future__ import annotations

import inspect
import typing
from collections.abc import Callable
from typing import Any

import structlog

from rasa.mantle.llm.tool_parameter_constraints import constraint_keywords
from rasa.mantle.llm.tool_parameter_finalise import (
    UnschemableAnnotationError,
    structured_json_schema,
)
from rasa.mantle.llm.tool_parameter_resolution import (
    FORMATTED_STRING_TYPES,
    PYTHON_TYPE_TO_JSON_TYPE,
    is_optional,
    is_structured,
    is_union,
    unwrap_annotation,
)

structlogger = structlog.get_logger(__name__)


def annotation_to_json_schema(
    annotation: Any, *, allow_null: bool = False
) -> dict[str, Any]:
    """Map a Python type annotation to an OpenAI-compatible JSON schema dict.

    Handles plain types (``int``, ``str``, …), generic list types
    (``list[str]``, ``List[str]``, …), and optional wrappers
    (``Optional[T]``, ``T | None``). Every ``list[T]`` is an array whose items
    take the schema of ``T``, so lists nest. An annotation the mapping does not
    know becomes ``{"type": "string"}``, as a list item or on its own.

    ``Literal``, ``TypedDict``, ``dict[str, T]``, and lists of those take the
    schema Pydantic derives, with ``$defs`` inlined. A recursive type falls
    back to ``{"type": "string"}``.

    Constraints in ``Annotated`` metadata, such as ``Field(ge=0)``, are added as
    their JSON Schema keywords.

    An optional annotation is described by its inner type, because the model
    leaves an optional parameter out. Pass ``allow_null`` where the value
    cannot be left out, such as a required parameter or a list item, to also
    accept ``null`` there.

    Examples::

        annotation_to_json_schema(int)            == {"type": "integer"}
        annotation_to_json_schema(bool | None)    == {"type": "boolean"}
        annotation_to_json_schema(list[str])      == {
            "type": "array", "items": {"type": "string"}}
        annotation_to_json_schema(list)           == {"type": "array"}
        annotation_to_json_schema(int | None, allow_null=True) == {
            "anyOf": [{"type": "integer"}, {"type": "null"}]}

    Args:
        annotation: Resolved annotation of one ``@tool`` parameter.
        allow_null: Whether an optional annotation also accepts ``null``.

    Returns:
        The JSON schema for that parameter in the LLM tool schema.
    """
    return _build_schema(annotation, allow_null, _describe_as_string)


def unschemable_annotation_reason(annotation: Any) -> str | None:
    """Return why a tool parameter annotation has no JSON schema, or ``None``.

    Unannotated parameters and ``Any`` are accepted; they keep the ``string``
    schema they always had. Every other annotation must map to a schema of its
    own, because :func:`annotation_to_json_schema` would otherwise silently
    describe it as a string.

    Args:
        annotation: Resolved annotation of one ``@tool`` parameter.

    Returns:
        A short reason such as ``"the type is not supported"``, or ``None`` when
        the annotation has a schema.
    """
    try:
        _build_schema(annotation, True, _refuse)
    except UnschemableAnnotationError as exc:
        return str(exc)
    return None


def _describe_as_string(reason: str) -> dict[str, Any]:
    structlogger.debug("mantle.tools.unschemable_annotation", reason=reason)
    return {"type": "string"}


def _refuse(reason: str) -> dict[str, Any]:
    raise UnschemableAnnotationError(reason)


def _build_schema(
    annotation: Any, allow_null: bool, on_unsupported: Callable[[str], dict[str, Any]]
) -> dict[str, Any]:
    """Build the schema of one annotation; the only walk of the mapping rules.

    ``on_unsupported`` decides what a node with no schema of its own becomes, so
    the lenient mapping and the strict check cannot disagree about which nodes
    those are.
    """
    schema = {
        **_non_null_schema(unwrap_annotation(annotation), on_unsupported),
        **constraint_keywords(annotation),
    }
    if allow_null and is_optional(annotation):
        return {"anyOf": [schema, {"type": "null"}]}
    return schema


def _non_null_schema(
    annotation: Any, on_unsupported: Callable[[str], dict[str, Any]]
) -> dict[str, Any]:
    if annotation is inspect.Parameter.empty or annotation is Any:
        return {"type": "string"}
    if annotation is list:
        return {"type": "array"}
    if annotation in PYTHON_TYPE_TO_JSON_TYPE:
        return {"type": PYTHON_TYPE_TO_JSON_TYPE[annotation]}
    if annotation in FORMATTED_STRING_TYPES:
        return {"type": "string", "format": FORMATTED_STRING_TYPES[annotation]}
    origin = typing.get_origin(annotation)
    if annotation is dict or (origin is dict and not typing.get_args(annotation)):
        return {"type": "object", "additionalProperties": True}
    if origin is dict and (typing.get_args(annotation) or (str,))[0] is not str:
        return on_unsupported("dict keys must be str")
    if is_structured(annotation):
        try:
            return structured_json_schema(annotation)
        except UnschemableAnnotationError as exc:
            return on_unsupported(str(exc))
    if is_union(annotation):
        return {
            "anyOf": [
                _build_schema(arg, False, on_unsupported)
                for arg in typing.get_args(annotation)
            ]
        }
    if origin is list:
        args = typing.get_args(annotation)
        if not args:
            return {"type": "array"}
        return {
            "type": "array",
            "items": _build_schema(args[0], True, on_unsupported),
        }
    return on_unsupported("the type is not supported")
