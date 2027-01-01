"""Definitions of the built-in ``activate`` and ``enter`` tools."""

from __future__ import annotations

from typing import Any, Optional

from rasa.agents.schemas.agent_tool_schema import AgentToolSchema
from rasa.mantle.llm.tool_names import ACTIVATE_MEMORY_ITEMS, TOOL_ACTIVATE, TOOL_ENTER
from rasa.mantle.orchestration.tool_calls.builtin.definition import BuiltinTool
from rasa.mantle.orchestration.tool_calls.offer_context import ToolOfferContext
from rasa.mantle.skills.catalog import SkillCatalog
from rasa.mantle.skills.skill_retrieval import apply_allowed_target_ids


def activate_listed_ids(
    skill_catalog: SkillCatalog,
    activate_ids: list[str],
    *,
    active_target_id: Optional[str],
    knowledge_searched: bool,
) -> list[str]:
    """Return the skill ids ``activate`` lists.

    Ordered-block ids are dropped. ``enter`` lists those while a skill is
    running. After a knowledge search the running skill is listed by its
    skill id, including when the live frame is one of its blocks.
    """
    listed = [
        target_id
        for target_id in activate_ids
        if skill_catalog.ordered_block_id_for_target(target_id) is None
    ]
    if not knowledge_searched or not active_target_id:
        return listed
    running = skill_catalog.owning_skill_for_target_id(active_target_id)
    if running is not None and running.id not in listed:
        listed.append(running.id)
    return listed


def split_start_and_enter_target_ids(
    skill_catalog: SkillCatalog,
    candidate_ids: list[str],
    *,
    active_target_id: Optional[str],
    knowledge_searched: bool,
) -> tuple[list[str], list[str]]:
    """Split startable ids into ``activate`` targets and ``enter`` targets.

    While nothing is running, every id stays on ``activate`` and ``enter`` is
    empty. After a knowledge search ``enter`` is empty too, and ``activate``
    also lists the running skill, so the model can resume it. Otherwise ids
    owned by the running skill move to ``enter``. ``activate_listed_ids``
    then keeps only skill ids on ``activate``.
    """
    if active_target_id is None:
        return list(candidate_ids), []
    if knowledge_searched:
        activate_ids = list(candidate_ids)
        if active_target_id not in activate_ids:
            activate_ids.append(active_target_id)
        return activate_ids, []
    enter_ids = skill_catalog.same_skill_target_ids(candidate_ids, active_target_id)
    enter_id_set = set(enter_ids)
    activate_ids = [
        target_id for target_id in candidate_ids if target_id not in enter_id_set
    ]
    return activate_ids, enter_ids


def start_and_enter_ids(context: ToolOfferContext) -> tuple[list[str], list[str]]:
    """Return the ``activate`` ids to list and the ``enter`` ids for this call."""
    skill_catalog = context.bootstrap.skill_catalog
    startable_candidate_target_ids = apply_allowed_target_ids(
        skill_catalog.get_startable_candidate_target_ids(
            dict(context.memory_values),
            active_target_id=context.active_target_id,
            paused_block_ids=context.paused_block_ids,
        ),
        context.allowed_target_ids,
    )
    activate_ids, enter_ids = split_start_and_enter_target_ids(
        skill_catalog,
        startable_candidate_target_ids,
        active_target_id=context.active_target_id,
        knowledge_searched=context.knowledge_searched,
    )
    listed_activate_ids = activate_listed_ids(
        skill_catalog,
        activate_ids,
        active_target_id=context.active_target_id,
        knowledge_searched=context.knowledge_searched,
    )
    return listed_activate_ids, enter_ids


def activate_offered(context: ToolOfferContext) -> bool:
    """Return whether ``activate`` is offered on this model call."""
    listed_activate_ids, _enter_ids = start_and_enter_ids(context)
    return bool(listed_activate_ids)


def enter_offered(context: ToolOfferContext) -> bool:
    """Return whether ``enter`` is offered on this model call."""
    _listed_activate_ids, enter_ids = start_and_enter_ids(context)
    return bool(enter_ids)


def build_activate_schema(context: ToolOfferContext) -> AgentToolSchema | None:
    """Return the ``activate`` schema when the tool is offered."""
    listed_activate_ids, enter_ids = start_and_enter_ids(context)
    if not listed_activate_ids:
        return None
    return _build_activate_schema(listed_activate_ids, enter_offered=bool(enter_ids))


def build_enter_schema(context: ToolOfferContext) -> AgentToolSchema | None:
    """Return the ``enter`` schema when the tool is offered."""
    _listed_activate_ids, enter_ids = start_and_enter_ids(context)
    if not enter_ids:
        return None
    return _build_enter_schema(enter_ids)


def _build_activate_schema(
    routable_target_ids: list[str],
    *,
    enter_offered: bool = False,
) -> AgentToolSchema:
    """Build the LLM ``activate`` tool schema from allowed entry ids.

    ``activate`` starts a skill when none is running, switches to a different
    skill, or resumes a paused one. The ``target_id`` enum holds skill ids
    only. Ordered blocks are not listed; ``enter`` moves inside a running skill.

    Args:
        routable_target_ids: Skill ids the model may pass this turn.
        enter_offered: Whether ``enter`` is offered this turn. The description
            then points moves inside the running skill to ``enter``.
    """
    tool_description = (
        "Start a skill, switch to another (pausing the current one), or "
        "resume a paused one. Put values "
        "the user already stated for that skill in `memory_items`; do not "
        "invent memory item names."
    )
    if enter_offered:
        tool_description += " To move inside the running skill, use `enter`."
    target_id_schema: dict[str, Any] = {
        "type": "string",
        "description": ("The skill id to start, switch to, or resume."),
    }
    if routable_target_ids:
        target_id_schema["enum"] = sorted(routable_target_ids)

    return AgentToolSchema(
        name=TOOL_ACTIVATE,
        description=tool_description,
        parameters={
            "type": "object",
            "properties": {
                "target_id": target_id_schema,
                ACTIVATE_MEMORY_ITEMS: {
                    "type": "object",
                    "description": (
                        "Values the user stated for that skill, keyed by "
                        "the memory item names under that skill. On a resume, "
                        "a different value replaces the recorded one."
                    ),
                    "additionalProperties": True,
                },
            },
            "required": ["target_id"],
            "additionalProperties": False,
        },
        strict=False,
    )


def _build_enter_schema(enter_target_ids: list[str]) -> AgentToolSchema:
    """Build the ``enter`` tool schema for moves inside the running skill.

    ``target_id`` is the running skill's id (back to its main instructions),
    a block its instructions name with ``@block``, or a paused block of that
    skill. The tool does not start another skill. Its schema takes only
    ``target_id``; a ``memory_items`` object sent anyway is still recorded
    through ``set_memory``, so the engine does not drop values the model stated.
    """
    target_id_schema: dict[str, Any] = {
        "type": "string",
        "description": (
            "The running skill's id to go back to its main instructions, or "
            "`{skill_id}__{block_id}` for a block of that skill."
        ),
    }
    if enter_target_ids:
        target_id_schema["enum"] = sorted(enter_target_ids)
    return AgentToolSchema(
        name=TOOL_ENTER,
        description=(
            "Move within the skill that is already running: open a block "
            "its instructions name, resume one of its paused blocks, or go "
            "back to its main instructions. Pass a `target_id` from the "
            "list. Do not invent one. Takes only `target_id`. To record "
            "values, use `set_memory`."
        ),
        parameters={
            "type": "object",
            "properties": {"target_id": target_id_schema},
            "required": ["target_id"],
            "additionalProperties": False,
        },
        strict=False,
    )


ACTIVATE_TOOL = BuiltinTool(
    name=TOOL_ACTIVATE,
    build_schema=build_activate_schema,
    offered=activate_offered,
)
ENTER_TOOL = BuiltinTool(
    name=TOOL_ENTER,
    build_schema=build_enter_schema,
    offered=enter_offered,
)
