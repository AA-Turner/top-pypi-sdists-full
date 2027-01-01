"""JSON Schema constraint keywords taken from ``Annotated`` metadata."""

from __future__ import annotations

import typing
from typing import Annotated, Any

from pydantic import PydanticUserError, TypeAdapter
from pydantic.fields import FieldInfo

from rasa.mantle.llm.tool_parameter_resolution import annotation_layers

CONSTRAINT_KEYWORDS = frozenset(
    {
        "minimum",
        "maximum",
        "exclusiveMinimum",
        "exclusiveMaximum",
        "multipleOf",
        "minLength",
        "maxLength",
        "pattern",
        "minItems",
        "maxItems",
        "minProperties",
        "maxProperties",
    }
)


def constraint_keywords(annotation: Any) -> dict[str, Any]:
    """Return the JSON Schema constraints in an annotation's ``Annotated`` metadata.

    ``Annotated[int, Field(ge=0)]`` yields ``{"minimum": 0}``. Pydantic derives
    them, so they match what it enforces when the arguments are converted.
    """
    keywords: dict[str, Any] = {}
    for layer in annotation_layers(annotation):
        if typing.get_origin(layer) is not Annotated or not _has_constraints(layer):
            continue
        try:
            schema = TypeAdapter(layer).json_schema()
        except PydanticUserError:
            continue
        for branch in schema.get("anyOf", [schema]):
            for keyword, value in branch.items():
                if keyword in CONSTRAINT_KEYWORDS:
                    keywords.setdefault(keyword, value)
    return keywords


def _has_constraints(layer: Any) -> bool:
    """Return whether ``Annotated`` metadata may hold a constraint.

    A plain string is a label. Anything else, such as ``annotated_types.Ge``, is
    left to Pydantic to turn into keywords, or to ignore.
    """
    for metadata in typing.get_args(layer)[1:]:
        if isinstance(metadata, FieldInfo):
            if metadata.metadata:
                return True
        elif not isinstance(metadata, str):
            return True
    return False
