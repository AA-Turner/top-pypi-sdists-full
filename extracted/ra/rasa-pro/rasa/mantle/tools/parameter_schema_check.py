"""Find tool parameters whose annotation cannot be described to the LLM.

Shared by ``rasa train`` validation and agent loading, so a tool is judged the
same way at both points.
"""

from __future__ import annotations

import inspect
from collections.abc import Callable, Mapping
from typing import Any

from rasa.mantle.llm.tool_parameter_descriptions import supported_annotations_text
from rasa.mantle.llm.tool_parameter_resolution import resolve_parameter_annotations
from rasa.mantle.llm.tool_parameter_schema import unschemable_annotation_reason
from rasa.mantle.tools.constants import SCHEMA_EXCLUDED_TOOL_PARAMETERS
from rasa.mantle.validation_finding import ValidationFinding

TOOL_PARAMETER_SCHEMA_CODE = "mantle.validation.tools.tool_parameter_schema"
TOOL_PARAMETER_ANNOTATION_UNRESOLVED_CODE = (
    "mantle.validation.tools.tool_parameter_annotation_unresolved"
)


def tool_parameter_schema_findings(
    tool_funcs: Mapping[str, Mapping[str, Callable[..., Any]]],
) -> list[ValidationFinding]:
    """Return one finding per tool parameter the LLM schema cannot describe.

    A parameter is reported when its annotation has no JSON schema, or when the
    annotation could not be resolved to a type at all.

    Args:
        tool_funcs: Tool callables keyed by skill ID, then by tool name, as
            loaded for a skill catalog. A function shared by several skills is
            checked once.

    Returns:
        The findings, empty when every checked parameter has a schema.
    """
    findings: list[ValidationFinding] = []
    checked: set[int] = set()
    for funcs in tool_funcs.values():
        for name, func in funcs.items():
            if id(func) in checked:
                continue
            checked.add(id(func))
            findings.extend(_parameter_findings(name, func))
    return findings


def _parameter_findings(name: str, func: Callable[..., Any]) -> list[ValidationFinding]:
    annotations = resolve_parameter_annotations(func)
    findings: list[ValidationFinding] = []
    for parameter in inspect.signature(func).parameters.values():
        if parameter.name in SCHEMA_EXCLUDED_TOOL_PARAMETERS:
            continue
        if parameter.name in annotations.unresolved:
            findings.append(
                _unresolved_finding(
                    name, parameter.name, annotations.unresolved[parameter.name]
                )
            )
            continue
        annotation = annotations.resolved.get(parameter.name, parameter.annotation)
        reason = unschemable_annotation_reason(annotation)
        if reason is None:
            continue
        findings.append(
            ValidationFinding(
                code=TOOL_PARAMETER_SCHEMA_CODE,
                message=(
                    f"Tool {name!r} parameter {parameter.name!r} is annotated "
                    f"{_annotation_text(annotation)}, which has no JSON schema: "
                    f"{reason}. Use one of: {supported_annotations_text()}."
                ),
            )
        )
    return findings


def _unresolved_finding(tool: str, parameter: str, cause: str) -> ValidationFinding:
    return ValidationFinding(
        code=TOOL_PARAMETER_ANNOTATION_UNRESOLVED_CODE,
        message=(
            f"Tool {tool!r} parameter {parameter!r} has an annotation that could "
            f"not be resolved ({cause}). Import the type at module level, not "
            "only under `TYPE_CHECKING`."
        ),
    )


def _annotation_text(annotation: Any) -> str:
    if isinstance(annotation, type):
        return annotation.__qualname__
    return repr(annotation).replace("typing.", "")
