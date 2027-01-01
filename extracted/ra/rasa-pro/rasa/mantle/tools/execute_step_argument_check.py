"""Check the literal arguments of ``execute`` steps against the tool schemas.

Run by ``rasa train`` validation, so a literal the schema refuses is reported
before the step fails at runtime.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from typing import Any, Optional

from rasa.agents.schemas.agent_tool_schema import AgentToolSchema
from rasa.mantle.llm.custom_tool_schemas import agent_tool_schema_from_custom_tool
from rasa.mantle.skills.catalog import SkillCatalog, iter_resolved_activation_targets
from rasa.mantle.skills.conditions import is_memory_reference_value
from rasa.mantle.skills.steps import ExecuteStep
from rasa.mantle.tools.argument_validation import validate_tool_arguments
from rasa.mantle.validation_finding import ValidationFinding

EXECUTE_STEP_ARGUMENT_SCHEMA_CODE = (
    "mantle.validation.tools.execute_step_argument_schema"
)


def execute_step_literal_argument_findings(
    catalog: SkillCatalog,
    tool_funcs: Mapping[str, Mapping[str, Callable[..., Any]]],
) -> list[ValidationFinding]:
    """Reject a literal execute-step argument the tool's parameter schema refuses.

    A memory reference is resolved when the step runs, so it is not checked here.

    The check is stricter than the runtime on purpose. The runtime also accepts
    numeric text such as ``"100"`` for an integer, but an author writes the
    literal, so ``rasa train`` asks for the exact type. A literal the schema
    refuses outright would stop the step at runtime without showing the user
    anything.
    """
    findings: list[ValidationFinding] = []
    for skill in catalog.skills.values():
        skill_tools = tool_funcs.get(skill.id, {})
        for target in iter_resolved_activation_targets(skill):
            for step in target.steps:
                if not isinstance(step, ExecuteStep) or not step.parameters:
                    continue
                func = skill_tools.get(step.execute_tool)
                if func is None:
                    continue
                schema = agent_tool_schema_from_custom_tool(
                    step.execute_tool, func
                ).parameters
                for name, value in step.parameters.items():
                    if is_memory_reference_value(value):
                        continue
                    refusal = _schema_refusal(step.execute_tool, schema, name, value)
                    if refusal is None:
                        continue
                    findings.append(
                        ValidationFinding(
                            code=EXECUTE_STEP_ARGUMENT_SCHEMA_CODE,
                            message=(
                                f"Skill {skill.id!r} step {step.id!r} passes "
                                f"{value!r} as {name!r} to tool "
                                f"{step.execute_tool!r}, which the tool's schema "
                                f"refuses: {refusal}. Write a value of the "
                                "parameter's type, or a memory reference."
                            ),
                        )
                    )
    return findings


def _schema_refusal(
    tool_name: str, schema: Mapping[str, Any], name: str, value: Any
) -> Optional[str]:
    """Return why the schema refuses one argument, as written and not converted.

    The schema is narrowed to the one parameter, so the other required parameters
    are not reported missing. An unknown name is still refused, because the
    schema forbids additional properties.
    """
    properties = schema.get("properties", {})
    narrowed = {
        **schema,
        "properties": {name: properties[name]} if name in properties else {},
        "required": [],
    }
    refusal = validate_tool_arguments(
        AgentToolSchema(
            name=tool_name,
            description=tool_name,
            parameters=narrowed,
            strict=False,
        ),
        {name: value},
    )
    if refusal is None:
        return None
    return json.loads(refusal)["error"].removeprefix("Invalid tool arguments: ")
