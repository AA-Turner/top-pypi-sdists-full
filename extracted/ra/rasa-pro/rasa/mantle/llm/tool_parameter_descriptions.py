"""Descriptions of tool parameters and of the annotations the schema supports.

Parameter descriptions come from ``Annotated`` metadata or a docstring. The
annotation table feeds the messages and docs that list what is supported.
"""

from __future__ import annotations

import dataclasses
import inspect
import typing
from typing import Annotated, Any, Optional

import griffe
from griffe import DocstringSectionKind
from pydantic.fields import FieldInfo

from rasa.mantle.llm.tool_parameter_resolution import (
    FORMATTED_STRING_TYPES,
    PYTHON_TYPE_TO_JSON_TYPE,
    annotation_layers,
)

_OBJECT_RULE = (
    "An object with one property per field. Fields without a default are "
    "required. Unknown keys are refused."
)


@dataclasses.dataclass(frozen=True)
class AnnotationRule:
    """How one kind of structured annotation is described in the tool schema.

    Attributes:
        annotation: The kind of annotation, as authors write it.
        json_schema_rule: The schema it gets, in words.
    """

    annotation: str
    json_schema_rule: str


STRUCTURED_ANNOTATION_RULES: tuple[AnnotationRule, ...] = (
    AnnotationRule(
        "Literal[...]", "The JSON type of the values, with an enum of them."
    ),
    AnnotationRule(
        "dict[str, T]",
        "An object whose values follow the schema of T. Keys must be str.",
    ),
    AnnotationRule("TypedDict", _OBJECT_RULE),
    AnnotationRule("Enum", "The JSON type of the member values, with an enum of them."),
    AnnotationRule("Pydantic model", _OBJECT_RULE),
    AnnotationRule("dataclass", _OBJECT_RULE),
)


def supported_annotations_text() -> str:
    """Return the supported annotations as a sentence fragment for messages."""
    names = [
        *(python_type.__name__ for python_type in PYTHON_TYPE_TO_JSON_TYPE),
        *(python_type.__name__ for python_type in FORMATTED_STRING_TYPES),
        "dict",
        "list[T]",
        *(rule.annotation for rule in STRUCTURED_ANNOTATION_RULES),
    ]
    return f"{', '.join(names[:-1])}, or {names[-1]}"


def annotated_description(annotation: Any) -> Optional[str]:
    """Return the description from an ``Annotated[..., Field(description=...)]``."""
    for layer in annotation_layers(annotation):
        if typing.get_origin(layer) is not Annotated:
            continue
        for metadata in typing.get_args(layer)[1:]:
            if isinstance(metadata, FieldInfo) and metadata.description:
                return metadata.description
    return None


def docstring_parameter_descriptions(func: Any) -> dict[str, str]:
    """Return the descriptions in a Google-style ``Args:`` section, by name."""
    doc = inspect.getdoc(func)
    if not doc:
        return {}
    sections = griffe.Docstring(
        doc, parser="google", parser_options={"warnings": False}
    ).parse()
    for section in sections:
        if section.kind is DocstringSectionKind.parameters:
            return {
                parameter.name: parameter.description
                for parameter in section.value
                if parameter.description
            }
    return {}
