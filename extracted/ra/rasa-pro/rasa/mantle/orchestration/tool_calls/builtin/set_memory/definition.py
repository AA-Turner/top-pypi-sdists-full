"""Definition of the built-in ``set_memory`` tool."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Optional

from rasa.agents.schemas.agent_tool_schema import AgentToolSchema
from rasa.mantle.llm.tool_names import TOOL_SET_MEMORY
from rasa.mantle.memory.correctable import correctable_set_memory_item_arguments
from rasa.mantle.memory.field import (
    MEMORY_FIELD_TYPE_BOOL,
    MEMORY_FIELD_TYPE_CATEGORICAL,
    MEMORY_FIELD_TYPE_FLOAT,
    MEMORY_FIELD_TYPE_INT,
    MEMORY_FIELD_TYPE_LIST,
    MemoryField,
)
from rasa.mantle.orchestration.tool_calls.builtin.definition import BuiltinTool
from rasa.mantle.orchestration.tool_calls.offer_context import ToolOfferContext
from rasa.mantle.skills.skill import Skill

# Map MemoryField type strings to JSON schema types.
# Unmapped types (text, categorical, json, any) default to "string".
_MEMORY_TYPE_TO_JSON: dict[str, str] = {
    MEMORY_FIELD_TYPE_BOOL: "boolean",
    MEMORY_FIELD_TYPE_INT: "integer",
    MEMORY_FIELD_TYPE_FLOAT: "number",
    MEMORY_FIELD_TYPE_LIST: "array",
}
_CORRECTABLE_CALL_RULE = (
    "\n\nChange at most one earlier value in this call. Each earlier value you "
    "can change is listed under 'Correctable values' in the Memory "
    "section. If this call changes more than one earlier value, only the first "
    "of those arguments is revised; send each later one in a later call. Other "
    "arguments can still record memory items that are not set yet."
)


def json_type_for_memory_entry(entry: Optional[MemoryField]) -> str:
    """Return the JSON schema type for a memory entry.

    Maps the entry's ``type`` field to an OpenAI JSON schema type string.
    Defaults to ``"string"`` when *entry* is ``None`` or its type is unmapped.
    """
    if entry is None:
        return "string"
    return _MEMORY_TYPE_TO_JSON.get(entry.type, "string")


def build_set_memory_schema(
    field_names: list[str],
    memory_fields: Mapping[str, MemoryField],
    descriptions: Mapping[str, Optional[str]],
    correctable_memory_items: Sequence[Any] = (),
    active_skill_id: Optional[str] = None,
) -> AgentToolSchema:
    """Build the single batch ``set_memory`` tool schema.

    One typed, optional object property per entry in *field_names* — every
    settable memory entry exposed for the active skill this turn (``llm_settable``
    fields plus collect targets) — plus one property per earlier value that
    can be revised. A single batch tool keeps the tool list short regardless
    of how many settable fields a skill declares. The model includes only the
    fields the user explicitly stated or clearly implied in one call and omits
    the rest. Every field is optional, so a partial fill stays valid, but the
    object must name at least one field. An empty call is not a valid tool call.

    Earlier values stay arguments of this tool. The current value is not
    copied into the property description. A correctable property uses the
    same type as an unset field and does not accept null.

    Args:
        field_names: Settable memory entry names to expose this turn.
        memory_fields: The active skill's ``{entry_name: MemoryField}`` map,
            for value-type and categorical-enum inference.
        descriptions: Field name → description already resolved for this turn.
            A missing description uses a generic placeholder.
        correctable_memory_items: Earlier values the user can revise this turn.
        active_skill_id: Skill that owns the active frame. Its earlier values
            use a bare entry name; every other skill uses ``memory_key``.
    """
    properties: dict[str, Any] = {
        field_name: _build_memory_item_property_schema(
            field_name,
            memory_fields.get(field_name),
            descriptions.get(field_name),
        )
        for field_name in field_names
    }
    correctable_by_name = correctable_set_memory_item_arguments(
        correctable_memory_items, active_skill_id, set(properties)
    )
    # The stored value stays in the memory section. Writing it here would change
    # the tool list, which is the start of the cached prefix, on every fill.
    for argument_name, item in correctable_by_name.items():
        properties[argument_name] = _build_memory_item_property_schema(
            argument_name,
            item.field,
            item.resolved_description,
        )
    description = (
        "Record any of the listed memory items the user has already "
        "provided, including a decline, in one call. This is not "
        "limited to the value being asked for at the current step. "
        "Include every listed memory item the user has stated anywhere in "
        "the conversation so it is not asked for again. Include only values "
        "the user explicitly stated or clearly implied; do not infer them from "
        "other answers. "
        "Omit the rest. Call it only with at least one value the user "
        "stated, and skip the call when nothing can be filled."
    ) + (_CORRECTABLE_CALL_RULE if correctable_by_name else "")
    return AgentToolSchema(
        name=TOOL_SET_MEMORY,
        description=description,
        parameters={
            "type": "object",
            "properties": properties,
            "required": [],
            "minProperties": 1,
        },
        strict=False,
    )


def set_memory_offered(context: ToolOfferContext) -> bool:
    """Return whether ``set_memory`` is offered on this model call."""
    if context.knowledge_searched:
        return False
    return bool(context.settable_fields) or bool(context.correctable_memory_items)


def build_set_memory_schema_for_turn(
    context: ToolOfferContext,
) -> AgentToolSchema | None:
    """Return the ``set_memory`` schema when there is something to record.

    Unset settable fields and earlier values both count. A turn whose fields
    are already filled still offers ``set_memory`` when one of them can be
    revised.
    """
    if not set_memory_offered(context):
        return None
    active_skill = _active_skill(context)
    active_skill_fields = (
        active_skill.memory.definition.all_fields() if active_skill else {}
    )
    memory_fields = {
        **(context.bootstrap.project_memory.fields or {}),
        **active_skill_fields,
        **(context.extra_memory_fields or {}),
    }
    return build_set_memory_schema(
        list(context.settable_fields or []),
        memory_fields,
        context.settable_descriptions or {},
        list(context.correctable_memory_items or []),
        active_skill.id if active_skill is not None else None,
    )


def _build_memory_item_property_schema(
    memory_item_name: str,
    memory_field: Optional[MemoryField],
    description: Optional[str],
) -> dict[str, Any]:
    """Build one ``set_memory`` object-property schema for a single memory item.

    Shared building block for the batch tool: value type and categorical
    ``enum`` are derived from the memory entry so the LLM sends a natively
    typed, enum-constrained value for each property it fills.
    """
    enum_values = (
        memory_field.enum_values
        if memory_field is not None
        and memory_field.type == MEMORY_FIELD_TYPE_CATEGORICAL
        else None
    )
    prop: dict[str, Any] = {
        "type": json_type_for_memory_entry(memory_field),
        "description": description or f"The value for '{memory_item_name}'.",
    }
    if enum_values:
        prop["enum"] = list(enum_values)
        allowed = ", ".join(str(value) for value in enum_values)
        prop["description"] = f"{prop['description']} Allowed values: {allowed}."
    return prop


def _active_skill(context: ToolOfferContext) -> Optional[Skill]:
    if not context.active_target_id:
        return None
    return context.bootstrap.skill_catalog.owning_skill_for_target_id(
        context.active_target_id
    )


SET_MEMORY_TOOL = BuiltinTool(
    name=TOOL_SET_MEMORY,
    build_schema=build_set_memory_schema_for_turn,
    offered=set_memory_offered,
)
