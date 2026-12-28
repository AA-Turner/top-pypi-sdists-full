"""The values a person gives when starting a run: checks and their text. No I/O.

Whether a project or a knowledge base exists is asked through ``exists``, so
the check stays pure and the service decides where to look.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from agntspace.agent.supervisor import WorkflowDef

Exists = Callable[[str, str], bool]

_REFERENCE_NAMES = {"project": "project", "knowledge_base": "knowledge base"}


def _as_list(value: Any) -> list[str] | None:
    if isinstance(value, list) and all(isinstance(v, str) for v in value):
        return [v.strip() for v in value if v.strip()]
    if isinstance(value, str):
        return [line.strip() for line in value.splitlines() if line.strip()]
    return None


def check_inputs(
    workflow: WorkflowDef, given: Mapping[str, Any] | None, *, exists: Exists,
) -> tuple[dict[str, Any], list[str]]:
    """The run's input values with defaults filled in, and every problem.

    Problems are listed all at once, in the definition's order, then any key
    the workflow does not declare (Rule 26).
    """
    given = dict(given or {})
    values: dict[str, Any] = {}
    errors: list[str] = []
    for spec in workflow.inputs:
        raw = given.pop(spec.id, None)
        if raw is None or raw == "" or raw == []:
            if spec.default is not None:
                values[spec.id] = spec.default
            elif spec.required:
                errors.append(f"{spec.label} is required")
            continue
        if spec.type in ("text", "long_text"):
            if not isinstance(raw, str):
                errors.append(f"{spec.label} must be text")
                continue
            values[spec.id] = raw.strip()
        elif spec.type == "choice":
            if raw not in spec.options:
                errors.append(f"{spec.label} must be one of: {', '.join(spec.options)}")
                continue
            values[spec.id] = raw
        elif spec.type == "list":
            items = _as_list(raw)
            if items is None:
                errors.append(f"{spec.label} must be a list")
                continue
            values[spec.id] = items
        elif spec.type in _REFERENCE_NAMES:
            value = str(raw).strip()
            if not exists(spec.type, value):
                errors.append(f"{spec.label}: there is no {_REFERENCE_NAMES[spec.type]} {value!r}")
                continue
            values[spec.id] = value
    for key in given:
        errors.append(f"{key} is not an input of this workflow")
    return values, errors


def render_inputs(workflow: WorkflowDef, values: Mapping[str, Any]) -> str:
    """The inputs as labelled lines, for the text each step is given."""
    lines: list[str] = []
    for spec in workflow.inputs:
        value = values.get(spec.id)
        if value is None or value == "" or value == []:
            continue
        shown = "; ".join(value) if isinstance(value, list) else str(value)
        lines.append(f"- {spec.label}: {shown}")
    return ("Inputs:\n" + "\n".join(lines)) if lines else ""
