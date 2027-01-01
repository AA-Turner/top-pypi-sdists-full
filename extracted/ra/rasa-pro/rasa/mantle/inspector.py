"""Serialization of engine data for the development inspector.

This module is the single place that shapes engine internals into the JSON
the inspector frontend consumes. The shapes below are a wire contract — the
frontend mirrors them with Zod schemas (``src/types/skill.ts``); change them
in lock-step.

Skill catalog payload (``GET /data`` → ``skills`` key, engine projects only)::

    {
      "<skill_id>": {
        "id": str,
        "name": str | null,
        "description": str | null,
        "is_default": bool,
        "engine_managed": bool,
        "unavailable": bool,
        "sections": [
          {"type": "prose",
           "segments": [{"text": str, "condition": str | null}]},
          {"type": "ordered_block", "block_id": str}
        ],
        "blocks": {
          "<block_id>": {
            "ordered_block_id": str, # compiled "<skill_id>__<block_id>"
            "complete_when": str | null,
            "steps": [ ... ]         # Step dumps, discriminated by "kind";
          }                          # branch lists use the authored "if" key
        },
        "referenced_skills": [str],
        "tool_names": [str],
        "tool_patterns": [str],      # MCP import patterns, e.g. "mcp/crm:card_*"
        "llm_invokable": bool,
        "memory_fields": {"<field>": {"description": str | null}}
      },
      ...
    }

``unavailable`` reports only the unconditional ``unavailable: true``. A skill
with an ``unavailable`` condition is off per session, so it shows ``false`` here.

``sections`` preserves the authored document order of prose and blocks.
Conditions are shipped as their authored expression strings for display;
evaluation results live on the ``advance_steps`` spans (below), never here —
the catalog is static per loaded agent. ``memory_fields`` declares the
skill's memory contract (public and private) so the Inspector can label the
values it reads from the tracker events; the project schema ships alongside
the catalog as ``project_memory_fields`` with the same per-field shape.

Skill state (``advance_steps`` span attributes, see
``rasa/tracing/genai/WIRE_CONTRACT.md``)::

    rasa.skill.active.id        str   # absent while routing; PENDING frames skipped
    rasa.skill.active.block_id  str   # compiled "<skill_id>__<block_id>"
    rasa.skill.active.step_id   str
    rasa.skill.pending          JSON  [{"skill_id": str, "name": str | null}]
    rasa.skill.block_statuses   JSON  {"<block_id>": "active"|"completed"|"inactive"}
    rasa.skill.conditions       JSON  {"<expr>": bool}
    rasa.skill.unavailable      JSON  ["<skill_id>", ...]
    rasa.tool.gates             JSON  {"<tool_name>": bool}
    rasa.tool.llm_invokable     JSON  {"<tool_name>": bool}

:func:`skill_state_snapshot` builds that state from a live tracker handle
after each deterministic phase of the engine loop, and
:func:`skill_state_span_attributes` encodes it for the span. The Inspector
reads the latest ``advance_steps`` span of a conversation and derives memory
values and their provenance from the tracker events themselves
(``MemorySet`` metadata ``mantle_write_provenance``), so no per-tracker state
travels in the tracker payload.

``rasa.skill.conditions`` covers every condition expression reachable from the
active skill (prose segments, branch ``if``s, ``complete_when``s, tool gates),
evaluated against that skill's memory view exactly as the engine would —
evaluation failures report ``false``, mirroring the engine's fail-closed
stance. Conditions of non-active skills are not evaluated.

``rasa.skill.unavailable`` lists the skills off for this session: those with
``unavailable: true`` and those whose ``unavailable`` condition holds for the
session's memory. The catalog payload only carries the unconditional flag, so
the Inspector reads this per-session list to show which conditional skills are
off right now.

``rasa.tool.gates`` reports the gate result per tool declared for the active
skill/target context (``resolve_tool_gates``): ``false`` means the tool is
currently withheld from the LLM because its ``requires`` gate evaluates
falsy — the Inspector marks such tools disabled. Empty while routing.
``rasa.tool.llm_invokable`` covers the same tools: ``false`` marks a tool
withheld from the model by ``llm_invokable: false`` (step-only), distinct
from a falsy ``requires`` gate. It is a separate attribute so the
``rasa.tool.gates`` shape stays ``{"<tool_name>": bool}`` for existing
consumers; an engine that predates it simply omits it.

The Inspector reads LLM calls and tool executions from the engine spans
streamed to it (``span`` Socket.IO event) and from the span history replayed
in the initial tracker payload, see ``rasa/tracing/genai/WIRE_CONTRACT.md``.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any, Dict, Iterable, Mapping, Optional

import structlog

from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    MantleStackFrameType,
    OrderedBlockStackFrame,
    SkillStackFrame,
)
from rasa.mantle.memory.field import MemoryField
from rasa.mantle.skills.catalog import (
    SkillCatalog,
    ordered_blocks_in_body,
    prose_segments_from_body,
    target_id_for_frame,
)
from rasa.mantle.skills.conditions import (
    ConditionEvaluationError,
    NextBranch,
    evaluate_expression,
)
from rasa.mantle.skills.precondition_stack import is_pending_consumer_frame
from rasa.mantle.skills.skill import (
    OrderedBlock,
    ProseBlock,
    Skill,
    format_ordered_block_target_id,
)
from rasa.mantle.tools.mcp_import_spec import try_parse_mcp_tool_pattern
from rasa.shared.core.events import OrderedBlockCompleted
from rasa.tracing.genai import semconv

if TYPE_CHECKING:
    from rasa.mantle.agent_archive.bootstrap import AgentBootstrap
    from rasa.mantle.state.tracker_handle import TrackerHandle
    from rasa.shared.core.trackers import DialogueStateTracker

structlogger = structlog.get_logger()


def serialize_skill_catalog(catalog: SkillCatalog) -> dict[str, Any]:
    """Return the inspector wire payload for *catalog* (see module docstring)."""
    return {
        skill_id: _serialize_skill(skill) for skill_id, skill in catalog.skills.items()
    }


def _serialize_skill(skill: Skill) -> dict[str, Any]:
    """Serialize one skill into the Inspector sections-and-blocks wire shape."""
    blocks = {
        block.block_id: block for block in skill.body if isinstance(block, OrderedBlock)
    }
    return {
        "id": skill.id,
        "name": skill.name,
        "description": skill.description,
        "is_default": skill.is_default,
        "engine_managed": skill.engine_managed,
        "unavailable": skill.unavailable,
        "llm_invokable": skill.llm_invokable,
        "sections": [_serialize_section(block) for block in skill.body],
        "blocks": {
            block_id: _serialize_ordered_block(skill.id, block)
            for block_id, block in blocks.items()
        },
        "referenced_skills": list(skill.referenced_skills),
        "tool_names": [gate.name for gate in skill.tools],
        "tool_patterns": _tool_patterns(skill),
        "memory_fields": serialize_memory_fields(skill.memory.definition.all_fields()),
    }


def serialize_memory_fields(fields: Mapping[str, MemoryField]) -> dict[str, Any]:
    """Return the Inspector wire shape of a memory schema's field declarations."""
    return {name: {"description": field.description} for name, field in fields.items()}


def _tool_patterns(skill: Skill) -> list[str]:
    """Return the skill's MCP import patterns as written, sorted.

    The tools a pattern admits are only known once the server lists them, so
    the catalog carries the pattern itself. A malformed pattern is skipped;
    skill compile already reports it.
    """
    return [
        reference
        for reference in sorted(skill.import_tool_names)
        if _is_mcp_import_pattern(reference)
    ]


def _is_mcp_import_pattern(reference: str) -> bool:
    """Return whether *reference* is a valid MCP import pattern."""
    try:
        return try_parse_mcp_tool_pattern(reference) is not None
    except ValueError:
        return False


def _serialize_section(block: ProseBlock | OrderedBlock) -> dict[str, Any]:
    """Serialize one prose or ordered-block section."""
    if isinstance(block, ProseBlock):
        return {
            "type": block.type,
            "segments": [
                {"text": segment.text, "condition": segment.condition}
                for segment in block.segments
            ],
        }
    return {"type": block.type, "block_id": block.block_id}


def _serialize_ordered_block(skill_id: str, block: OrderedBlock) -> dict[str, Any]:
    """Serialize one ordered block for the Inspector wire payload."""
    return {
        "ordered_block_id": format_ordered_block_target_id(skill_id, block.block_id),
        "complete_when": block.complete_when,
        "steps": [step.model_dump(mode="json", by_alias=True) for step in block.steps],
    }


# ---------------------------------------------------------------------------
# Per-tracker skill state
# ---------------------------------------------------------------------------

_STATUS_ACTIVE = "active"
_STATUS_COMPLETED = "completed"
_STATUS_INACTIVE = "inactive"


def empty_skill_state() -> dict[str, Any]:
    """Return a skill state with nothing active and no data."""
    return {
        "active_skill": None,
        "pending_skills": [],
        "blocks": {},
        "evaluated_conditions": {},
        "unavailable_skills": [],
        "tools": {},
    }


def build_skill_state(
    tracker: "DialogueStateTracker",
    agent_bootstrap: "AgentBootstrap",
) -> dict[str, Any]:
    """Return the skill state of *tracker* (see :func:`skill_state_snapshot`).

    Read-only over the tracker: builds a turn handle for stack and memory
    access but never applies events.
    """
    from rasa.mantle.state.tracker_handle import make_tracker_handle

    handle = make_tracker_handle(tracker, agent_bootstrap)
    return skill_state_snapshot(handle, agent_bootstrap.skill_catalog)


def skill_state_span_attributes(snapshot: dict[str, Any]) -> Dict[str, Any]:
    """Encode a skill state snapshot as ``advance_steps`` span attributes.

    Structured values are JSON strings; the active skill's ids are plain
    strings, left out when nothing is active.
    """
    attributes: Dict[str, Any] = {
        semconv.RASA_SKILL_PENDING: json.dumps(snapshot["pending_skills"]),
        semconv.RASA_SKILL_BLOCK_STATUSES: json.dumps(
            {
                block_id: status["status"]
                for block_id, status in snapshot["blocks"].items()
            }
        ),
        semconv.RASA_SKILL_CONDITIONS: json.dumps(snapshot["evaluated_conditions"]),
        semconv.RASA_SKILL_UNAVAILABLE: json.dumps(snapshot["unavailable_skills"]),
        semconv.RASA_TOOL_GATES: json.dumps(
            {name: gate["active"] for name, gate in snapshot["tools"].items()}
        ),
        semconv.RASA_TOOL_LLM_INVOKABLE: json.dumps(
            {name: gate["llm_invokable"] for name, gate in snapshot["tools"].items()}
        ),
    }
    active = snapshot["active_skill"]
    if active is not None:
        for key, value in (
            (semconv.RASA_SKILL_ACTIVE_ID, active["skill_id"]),
            (semconv.RASA_SKILL_ACTIVE_BLOCK_ID, active["ordered_block_id"]),
            (semconv.RASA_SKILL_ACTIVE_STEP_ID, active["step_id"]),
        ):
            if value:
                attributes[key] = value
    return attributes


def skill_state_snapshot(
    handle: "TrackerHandle", catalog: SkillCatalog
) -> dict[str, Any]:
    """Return the skill state of a live tracker handle (see module docstring).

    Keys: ``active_skill``, ``pending_skills``, ``blocks``,
    ``evaluated_conditions`` and ``tools``. Read-only: never applies events.
    """
    tracker = handle.tracker
    frame = _live_inspector_frame(handle)
    if frame is not None:
        skill_id, target_id = handle.memory.resolve_scope(frame)
    else:
        skill_id, target_id = "", ""
    active_skill_def = catalog.skill_by_id(skill_id) if skill_id else None
    # Conditions and tool gates mirror the active skill's contract view: the
    # LLM sees only what it may read.
    memory_values = handle.memory.condition_values(skill_id)

    active_skill: Optional[dict[str, Any]] = None
    if frame is not None:
        active_skill = {
            "skill_id": skill_id or getattr(frame, "skill_id", None),
            "ordered_block_id": _compiled_target_id(frame) or "",
            "step_id": getattr(frame, "step_id", None),
        }

    return {
        "active_skill": active_skill,
        "pending_skills": _pending_skill_payload(handle, catalog),
        "blocks": _block_statuses(tracker, catalog, handle),
        "evaluated_conditions": _evaluated_conditions(active_skill_def, memory_values),
        "unavailable_skills": _unavailable_skill_ids(catalog, memory_values),
        "tools": _tool_gate_statuses(catalog, skill_id, target_id, memory_values),
    }


def _unavailable_skill_ids(
    catalog: SkillCatalog, memory_values: Mapping[str, Any]
) -> list[str]:
    """Return the ids of skills off for this session, in catalog order.

    Skips skills that are available, so the list stays short for catalogues
    where most skills have no ``unavailable`` condition.
    """
    return [
        skill_id
        for skill_id, skill in catalog.skills.items()
        if catalog.is_skill_unavailable(skill, memory_values)
    ]


def _live_inspector_frame(handle: Any) -> Optional[Any]:
    """Topmost skill/block/target frame that is not a pending precondition target.

    Pending consumers must not populate ``active_skill``: they have not been
    activated yet, so their instructions and tool gates are not live.
    """
    for frame in reversed(handle.stack.frames):
        if is_pending_consumer_frame(frame):
            continue
        if isinstance(frame, (SkillStackFrame, OrderedBlockStackFrame)):
            return frame
    return None


def _pending_skill_payload(handle: Any, catalog: SkillCatalog) -> list[dict[str, Any]]:
    """Parked precondition consumers, bottom-to-top, for the Inspector badge."""
    pending: list[dict[str, Any]] = []
    for frame in handle.stack.frames:
        if not (
            isinstance(frame, SkillStackFrame)
            and frame.frame_type == MantleStackFrameType.PENDING
        ):
            continue
        skill = catalog.skill_by_id(frame.skill_id)
        pending.append(
            {
                "skill_id": frame.skill_id,
                "name": skill.name if skill is not None else None,
            }
        )
    return pending


def _block_statuses(
    tracker: "DialogueStateTracker",
    catalog: SkillCatalog,
    handle: Any,
) -> dict[str, dict[str, Any]]:
    """Status per ordered-block target id, across all skills in the catalog.

    A block is ``active`` while a stack frame runs it (topmost or not),
    ``completed`` once an ``OrderedBlockCompleted`` event for it exists in the
    current session, and ``inactive`` otherwise. Active wins over completed so
    a re-entered block shows as running.
    """
    stacked_target_ids: set[str] = set()
    for frame in handle.skill_and_block_frames():
        if is_pending_consumer_frame(frame):
            continue
        target_id = _compiled_target_id(frame)
        if target_id is not None:
            stacked_target_ids.add(target_id)
    completed_target_ids = {
        format_ordered_block_target_id(event.skill_id, event.block_id)
        for event in tracker.events_after_latest_restart()
        if isinstance(event, OrderedBlockCompleted)
    }

    statuses: dict[str, dict[str, Any]] = {}
    for skill in catalog.skills.values():
        for block in ordered_blocks_in_body(skill):
            target_id = format_ordered_block_target_id(skill.id, block.block_id)
            if target_id in stacked_target_ids:
                status = _STATUS_ACTIVE
            elif target_id in completed_target_ids:
                status = _STATUS_COMPLETED
            else:
                status = _STATUS_INACTIVE
            statuses[target_id] = {"status": status}
    return statuses


def _compiled_target_id(frame: object) -> Optional[str]:
    """Return the compiled target id for an inspector stack frame, if any."""
    if isinstance(frame, (SkillStackFrame, OrderedBlockStackFrame)):
        return target_id_for_frame(frame)
    return None


def _tool_gate_statuses(
    catalog: SkillCatalog,
    skill_id: Optional[str],
    target_id: Optional[str],
    memory_values: dict[str, Any],
) -> dict[str, dict[str, Any]]:
    """Gate result per tool declared for the active skill/target context.

    Uses the same gate resolution and fail-closed evaluation as the LLM
    schema builder (``tool_gate_statuses``), so ``active: false`` here means
    the ``requires`` gate is closed. ``llm_invokable: false`` is reported
    separately: the tool is withheld from the model by author choice (only
    ordered-block ``execute_tool`` steps run it), not by a falsy gate. Empty
    while routing (no active skill).
    """
    from rasa.mantle.llm.custom_tool_schemas import tool_gate_statuses

    if not skill_id:
        return {}
    statuses = tool_gate_statuses(catalog, skill_id, target_id, memory_values)
    llm_hidden = catalog.llm_hidden_tool_names(skill_id, target_id or "")
    return {
        name: {
            "active": active,
            "llm_invokable": name not in llm_hidden,
        }
        for name, active in statuses.items()
    }


def _evaluated_conditions(
    skill: Optional[Skill],
    memory_values: dict[str, Any],
) -> dict[str, bool]:
    """Evaluate every condition reachable from *skill* against *memory_values*.

    Keyed by the authored expression string — the same strings the catalog
    payload carries — so the frontend joins the two without any positional
    bookkeeping. Failures evaluate to ``False`` (the engine's fail-closed
    behaviour for prose scoping, ``requires`` gates, and tool gates).
    """
    if skill is None:
        return {}

    results: dict[str, bool] = {}
    for expression in _skill_condition_expressions(skill):
        try:
            results[expression] = bool(evaluate_expression(expression, memory_values))
        except ConditionEvaluationError:
            results[expression] = False
    return results


def _yield_unique_condition(
    expression: Optional[str],
    seen: set[str],
) -> Iterable[str]:
    """Yield *expression* once if it is non-empty and not already in *seen*."""
    if expression and expression not in seen:
        seen.add(expression)
        yield expression


def _instruction_segment_conditions(
    skill: Skill,
    seen: set[str],
) -> Iterable[str]:
    for segment in prose_segments_from_body(skill):
        yield from _yield_unique_condition(segment.condition, seen)


def _next_branch_conditions(
    next_value: Any,
    seen: set[str],
) -> Iterable[str]:
    if not isinstance(next_value, list):
        return
    for branch in next_value:
        if isinstance(branch, NextBranch):
            yield from _yield_unique_condition(branch.if_, seen)


def _ordered_block_condition_expressions(
    block: OrderedBlock,
    seen: set[str],
) -> Iterable[str]:
    yield from _yield_unique_condition(block.complete_when, seen)
    for gate in block.tools:
        yield from _yield_unique_condition(gate.requires, seen)
    for step in block.steps:
        yield from _yield_unique_condition(getattr(step, "complete_when", None), seen)
        yield from _next_branch_conditions(getattr(step, "next", None), seen)


def _skill_condition_expressions(skill: Skill) -> Iterable[str]:
    """Yield each distinct condition expression authored on *skill*."""
    seen: set[str] = set()
    yield from _instruction_segment_conditions(skill, seen)
    complete_when = skill.complete_when
    if complete_when is not None:
        yield from _yield_unique_condition(complete_when.condition, seen)
    for gate in skill.tools:
        yield from _yield_unique_condition(gate.requires, seen)
    for block in ordered_blocks_in_body(skill):
        yield from _ordered_block_condition_expressions(block, seen)
