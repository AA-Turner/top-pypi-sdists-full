"""Static validation of compiled skills for an agent project.

Authoring checks over the loaded skill catalog, run at train/validate time:

- :func:`validate_skill_loading` — skill directories that fail to parse or
  collide on skill id are reported instead of silently skipped.
- :func:`validate_target_transitions` — every step's ``next`` resolves to a step
  in the same activation target (or ``END``).
- :func:`validate_links_and_calls` — every ``link``/``call`` target resolves to
  a known skill or ordered block using the runtime's activation lookup, and
  rejects ordered blocks that are internal (``routable: false``).
- :func:`validate_default_skill_links_and_calls` — bundled default skills do not
  ``call`` / ``link`` a project skill that is never startable.
- :func:`collect_referenced_skill_findings` — every compiled ``referenced_skills``
  entry resolves in the catalog.
- :func:`collect_hidden_prose_skill_reference_findings` — prose ``@skill``
  tokens must not target ``llm_invokable: false`` or ``unavailable: true`` skills
  (YAML ``call`` / ``link`` and ``resolve_with`` remain allowed for the former).
- :func:`collect_conditional_prose_skill_reference_findings` — a prose ``@skill``
  token must not target a skill with an ``unavailable`` condition unless the
  mentioning skill has the identical condition.
- :func:`collect_referenced_block_findings` — every compiled ``referenced_blocks``
  entry resolves to an ordered block on the same skill.
- :func:`collect_import_tools_findings` — every ``import_tools`` entry resolves
  to a shared project-root tool, a concrete MCP import, or an MCP pattern on a
  configured server.
- :func:`validate_responses_and_actions` — ordered-block ``action`` steps name
  an ``utter_*`` response that exists.
- :func:`validate_tool_and_verbatim_refs` — tool ``on_success`` / ``on_failure``,
  skill ``utter:`` triggers, and ``requires_confirmation`` ask/denial names:
  response names exist and referenced bodies are non-whitespace.
- :func:`validate_cancel_skill_confirmation_refs` — the same ask/denial check
  for ``orchestrator.tool_constraints.cancel``.
- :func:`~rasa.mantle.content.validation.validate_response_variants`
  — per-variant CRV checks (non-empty text, condition syntax, readable memory
  refs, default-variant rules) with ``responses.yml`` location in findings.
- :func:`validate_builtin_skills` — every bundled default skill actually
  loaded, and a project has each packaged built-in and the files that skill
  ships, under ``skills/<id>/``.
- :func:`validate_builtin_skills_not_disabled` — ``unavailable: true`` on a
  built-in fails, because the engine still starts that skill by id.
- :func:`validate_continue_interrupted_contract` — ``wants_to_resume`` stays
  declared and a step still writes it.
- :func:`validate_private_system_memory_conditions` — a condition may read
  only the system entries Rasa exposes.
- :func:`validate_silence_timeout_skill_override` — warns when a project
  override of the silence skill has no ``hangup`` step.
- :func:`validate_button_skipped_skill_override` — errors on a prose,
  multi-entry, or answer-waiting override of the skipped-button skill, and
  warns when it has no ``utter`` step or hands over to another skill.
- :func:`validate_skill_identifiers` — skill ids avoid reserved memory
  namespaces, lifecycle command ids (``session_start``, ``session_end``,
  ``silence_timeout``), the ``builtin_`` prefix (except an exact packaged
  skill edited under ``skills/<id>/``), dots, and the default-skill
  routing flag. A pre-3.22 ``default_*`` name for an engine-managed skill
  is rejected and the error names ``skills/<id>/``.
- :func:`validate_skill_descriptions` — every skill has a non-empty
  ``description`` (the orchestrator routes on that text).
- :func:`validate_ordered_block_structure` — a blocks-only skill has
  exactly one entry block, and every other block is reachable from it.
- :func:`collect_incomplete_prose_at_token_findings` — error when instruction
  bodies contain incomplete ``@skill`` / ``@block`` / ``@tool`` lookalikes
  (must be one id after the prefix).
- :func:`collect_bundled_default_skill_authoring_findings` — the same
  description and incomplete-token checks on bundled default skills.
- :func:`validate_prose_instruction_scopes` — prose ``if:`` conditions are
  non-empty, use supported expression constructs, and reference memory
  readable while that skill is active (own public and private fields,
  other skills' public fields, and project memory).
- :func:`validate_prose_memory_references` — ``@memory`` tokens in outer
  prose bodies and ordered-block ``AutonomousStep.instructions`` name memory
  readable while that skill is active (same rules as
  :func:`~rasa.mantle.memory.manager.readable_memory_slot_names`).
- :func:`collect_incomplete_memory_reference_findings` — error when instruction
  bodies contain incomplete ``@memory`` lookalikes that cannot be substituted
  (must be ``@memory.<namespace>.<entry>``).
- :func:`collect_session_reference_in_instruction_findings` — error when
  instruction **bodies** contain legacy ``session.<namespace>.<entry>``
  (prose should use ``@memory.…``; structured ``if:`` conditions use
  ``memory.*``).
- :func:`validate_execute_step_parameters` — an execute-only tool such as
  ``record_handoff`` rejects any ``parameters`` map; other ``execute_tool``
  parameter values must use canonical ``memory.<namespace>.<entry>`` references
  naming memory readable while that skill is active; legacy ``session.*`` and
  malformed ``memory.*`` lookalikes fail; plain literals pass.

Checks return findings rather than raising, so project validation can
report every problem at once.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable, Iterator, Mapping

from rasa.core.channels.constants import RESERVED_SKILL_COMMAND_IDS
from rasa.exceptions import ValidationError
from rasa.mantle.config.agent_settings import AGENT_SETTINGS_ROOT
from rasa.mantle.config.agent_spec import AgentSpec
from rasa.mantle.config.preconditions import PreconditionBinding
from rasa.mantle.content.responses import ResponseRegistry, has_deliverable_body
from rasa.mantle.llm.tool_names import (
    TOOL_CANCEL,
    TOOL_HANGUP,
    TOOL_LISTEN,
    TURN_CONTROL_EXECUTE_TOOL_NAMES,
)
from rasa.mantle.memory.manager import (
    DECLINE_TYPE_ENTRY,
    ERROR_REASON_ENTRY,
    EXPOSED_SYSTEM_ENTRIES,
    INTERRUPTED_SKILL_NAME_ENTRY,
    PROJECT_NAMESPACE,
    SYSTEM_NAMESPACE,
    readable_memory_slot_names,
)
from rasa.mantle.memory.schema import ProjectMemorySchema
from rasa.mantle.prompts.memory_prose import (
    collect_incomplete_prose_memory_tokens,
    collect_prose_memory_references,
)
from rasa.mantle.skills.availability import (
    have_identical_condition,
    project_fields_read_by,
)
from rasa.mantle.skills.catalog import (
    ResolvedActivationTarget,
    SkillCatalog,
    SkillCatalogLoadResult,
    entry_block_ids,
    entry_target_id_for_skill,
    iter_resolved_activation_targets,
    llm_facing_instruction_texts,
    ordered_blocks_in_body,
    prose_segments_from_body,
    resolve_call_activation_target_id,
    resolve_link_activation_target_id,
    skill_has_prose,
    unreachable_ordered_block_ids,
)
from rasa.mantle.skills.conditions import (
    ON_FAILURE_FIELD,
    ON_SUCCESS_FIELD,
    REQUIRES_CONFIRMATION_FIELD,
    REQUIRES_CONFIRMATION_FIELDS,
    UTTER_FOR_CONFIRMATION_FIELD,
    UTTER_ON_USER_DENIAL_FIELD,
    ConditionEvaluationError,
    GatedTool,
    NextBranch,
    RequiresConfirmation,
    _try_parse_memory_reference,
    extract_memory_keys,
    is_confirmation_gate_active,
    validate_condition_syntax,
)
from rasa.mantle.skills.engine_managed import (
    ENGINE_MANAGED_SKILL_IDS,
    is_engine_managed,
)
from rasa.mantle.skills.import_tools_validation import (
    collect_import_tools_findings as collect_import_tools_findings,
)
from rasa.mantle.skills.import_tools_validation import (
    validate_import_tools as validate_import_tools,
)
from rasa.mantle.skills.markdown_skill_compiler import (
    collect_incomplete_prose_at_tokens,
    collect_prose_skill_references,
)
from rasa.mantle.skills.prose_scoping import is_empty_prose_if_condition
from rasa.mantle.skills.skill import Skill, format_ordered_block_target_id
from rasa.mantle.skills.steps import (
    CallStep,
    CollectStep,
    ExecuteStep,
    LinkStep,
    SetMemoryStep,
    Step,
    UtterStep,
)
from rasa.mantle.tools.execute_only import EXECUTE_ONLY_TOOL_NAMES
from rasa.mantle.validation_finding import ValidationFinding
from rasa.shared.constants import MANTLE_DOCS_BASE_URL, UTTER_PREFIX
from rasa.shared.core.constants import ACTION_HANGUP, ACTION_LISTEN_NAME
from rasa.shared.core.flows.steps.constants import END_STEP
from rasa.shared.project_structure import MANTLE_SKILLS_DIR

# Skill ids that would collide with the reserved memory namespaces
# (``project.*`` and ``system.*`` — skill entries resolve to
# ``{skill_id}.{entry_name}`` slots) or with agent settings, which conditions
# read under ``agent.<path>`` keys.
_RESERVED_SKILL_IDS = frozenset(
    {PROJECT_NAMESPACE, SYSTEM_NAMESPACE, AGENT_SETTINGS_ROOT}
)
# Analytics excludes bundled skills by this prefix. Project skills may use it
# only when replacing a bundled skill with that skill's exact id.
_RESERVED_SKILL_ID_PREFIX = "builtin_"
_RESERVED_SKILL_ID_PREFIX_CODE = "mantle.validation.skill.reserved_id_prefix"
_LEGACY_DEFAULT_SKILL_CODE = "mantle.validation.skill.legacy_default_id"
_BUILTIN_SKILLS_DOCS_URL = f"{MANTLE_DOCS_BASE_URL}/reference/builtin-skills"
_MISSING_BUILTIN_SKILL_CODE = "mantle.validation.builtin_skills.missing_skill"
_MISSING_BUILTIN_FILE_CODE = "mantle.validation.builtin_skills.missing_file"
_BUILTIN_DISABLED_CODE = "mantle.validation.builtin_skills.disabled"
_PRIVATE_SYSTEM_MEMORY_CODE = "mantle.validation.skill.private_system_memory"
_MISSING_WANTS_TO_RESUME_CODE = (
    "mantle.validation.continue_interrupted.missing_wants_to_resume"
)
_WANTS_TO_RESUME_NOT_WRITTEN_CODE = (
    "mantle.validation.continue_interrupted.wants_to_resume_not_written"
)
_MISSING_SKILL_DESCRIPTION_CODE = "mantle.validation.skill.missing_description"
_NO_ENTRY_BLOCK_CODE = "mantle.validation.skill.no_entry_block"
_CONDITIONAL_CALLEE_CODE = "mantle.validation.skill.conditional_unavailable_callee"
_ALWAYS_UNAVAILABLE_CALLEE_CODE = "mantle.validation.skill.always_unavailable_callee"
_CONDITIONAL_PROSE_SKILL_REF_CODE = (
    "mantle.validation.skill.prose_mentions_conditional_skill"
)
_MULTIPLE_ENTRY_BLOCKS_CODE = "mantle.validation.skill.multiple_entry_blocks"
_UNREACHABLE_ORDERED_BLOCK_CODE = "mantle.validation.skill.unreachable_ordered_block"
_REMOVED_BUNDLED_SKILL_CODE = "mantle.validation.skill.removed_bundled_skill"
_SILENCE_TIMEOUT_WITHOUT_HANGUP_CODE = (
    "mantle.validation.silence_timeout_skill.no_hangup"
)
_BUTTON_SKIPPED_PROSE_CODE = "mantle.validation.button_skipped_skill.prose_override"
_BUTTON_SKIPPED_MISSING_ENTRY_CODE = (
    "mantle.validation.button_skipped_skill.missing_entry"
)
_BUTTON_SKIPPED_NO_REPLY_CODE = "mantle.validation.button_skipped_skill.no_reply"
_BUTTON_SKIPPED_WAITS_FOR_ANSWER_CODE = (
    "mantle.validation.button_skipped_skill.waits_for_answer"
)
_BUTTON_SKIPPED_HANDS_OVER_CODE = (
    "mantle.validation.button_skipped_skill.hands_over_to_other_skill"
)
# Bundled skill ids that no longer exist, mapped to the bundled skill that took
# over their job. A project that still overrides one gets a pointed error
# instead of the generic reserved-prefix one.
_REMOVED_BUNDLED_SKILL_REPLACEMENTS = {
    "builtin_silence_timeout_hangup": "builtin_silence_timeout",
}
_REFERENCED_TARGET_CODE = "skill.referenced.invalid_target"
_BARE_SKILL_MENTION_CODE = "skill.prose.bare_skill_mention"
_HIDDEN_PROSE_SKILL_REF_CODE = "skill.prose.hidden_skill_reference"
_REFERENCED_BLOCK_CODE = "skill.referenced.invalid_block"
_UNKNOWN_ON_SUCCESS_OR_FAILURE_CODE = (
    "mantle.validation.tool_constraint.unknown_on_success_or_failure"
)
_UNKNOWN_VERBATIM_TRIGGER_RESPONSE_CODE = (
    "mantle.validation.verbatim_trigger.unknown_response"
)
_EMPTY_RESPONSE_BODY_CODE = "mantle.validation.response.empty_body"
_MISSING_PRECONDITION_BINDING_CODE = "mantle.validation.precondition.missing_binding"
_INVALID_PRECONDITION_SYNTAX_CODE = (
    "mantle.validation.precondition.invalid_satisfied_when"
)
_UNKNOWN_PRECONDITION_RESOLVER_CODE = "mantle.validation.precondition.unknown_resolver"
_NESTED_PRECONDITION_RESOLVER_CODE = "mantle.validation.precondition.nested_resolver"
_SELF_RESOLVE_PRECONDITION_CODE = "mantle.validation.precondition.self_resolve"
_PRECONDITION_CYCLE_CODE = "mantle.validation.precondition.cycle"
_UNREFERENCED_LLM_INVOKABLE_FALSE_TOOL_CODE = (
    "mantle.validation.tool.llm_invokable_false_without_execute_step"
)
_UNKNOWN_REQUIRES_CONFIRMATION_RESPONSE_CODE = (
    "mantle.validation.tool_constraint.unknown_requires_confirmation_response"
)
_EMPTY_IF_CONDITION_CODE = "mantle.validation.prose.empty_if_condition"
_INVALID_IF_EXPRESSION_CODE = "mantle.validation.prose.invalid_if_expression"
_INVALID_STRUCTURED_CONDITION_CODE = "mantle.validation.condition.invalid_expression"
_UNKNOWN_STRUCTURED_MEMORY_KEY_CODE = "mantle.validation.condition.unknown_memory_key"
_MOVED_MEMORY_ENTRY_CODE = "mantle.validation.builtin_skill.moved_memory_entry"
_UNKNOWN_MEMORY_KEY_CODE = "mantle.validation.prose.unknown_memory_key"
_UNKNOWN_MEMORY_REFERENCE_CODE = "mantle.validation.prose.unknown_memory_reference"
_INCOMPLETE_MEMORY_REFERENCE_CODE = (
    "mantle.validation.prose.incomplete_memory_reference"
)
_INCOMPLETE_AT_REFERENCE_CODE = "mantle.validation.prose.incomplete_at_reference"
_SESSION_IN_INSTRUCTIONS_CODE = (
    "mantle.validation.prose.legacy_session_reference_in_instructions"
)
# Canonical two-level form in free text (same shape as conditions / @memory).
_PROSE_SESSION_REF_PATTERN = re.compile(r"(?<![\w.])session\.([\w-]+)\.([\w-]+)")
_INVALID_EXECUTE_SESSION_PARAM_CODE = (
    "mantle.validation.execute_step.legacy_session_parameter"
)
_INVALID_EXECUTE_MEMORY_PARAM_CODE = (
    "mantle.validation.execute_step.invalid_memory_parameter"
)
_UNKNOWN_EXECUTE_SESSION_PARAM_CODE = (
    "mantle.validation.execute_step.unknown_memory_key"
)
_EXECUTE_ONLY_PARAMETERS_CODE = "mantle.validation.execute_step.unexpected_parameters"


def validate_skill_loading(
    project_result: SkillCatalogLoadResult,
) -> list[ValidationFinding]:
    """Report skill directories that fail to load or collide on skill id.

    The catalog loader logs-and-skips unparseable skills, so without this a
    broken skill would silently vanish and let ``validate_project`` pass (and
    the broken ``skills/`` tree still gets packaged). Likewise, two project
    skill directories declaring the same ``id:`` would silently resolve to
    whichever sorts later. Reporting both keeps the validator honest.
    """
    findings = [
        ValidationFinding(
            code="mantle.validation.skill.failed_to_load",
            message=(
                f"Skill directory '{MANTLE_SKILLS_DIR}/{directory}' failed to load "
                f"and would be silently skipped: {error}. Fix the skill so it "
                "parses, or remove it."
            ),
        )
        for directory, error in project_result.load_errors
    ]
    findings.extend(
        ValidationFinding(
            code="mantle.validation.skill.duplicate_id",
            message=(
                f"Skill directories '{MANTLE_SKILLS_DIR}/{duplicate.first_directory}' "
                f"and '{MANTLE_SKILLS_DIR}/{duplicate.second_directory}' both declare "
                f"skill id {duplicate.skill_id!r}; only "
                f"'{MANTLE_SKILLS_DIR}/{duplicate.second_directory}' would be loaded. "
                "Give each skill a unique 'id'."
            ),
        )
        for duplicate in project_result.duplicate_ids
    )
    return findings


def validate_skill_descriptions(catalog: SkillCatalog) -> list[ValidationFinding]:
    """Require a non-empty ``description`` on every skill.

    The orchestrator matches routing against this text. A missing or
    whitespace-only value leaves the catalogue entry unlabeled.
    """
    findings: list[ValidationFinding] = []
    for skill in catalog.skills.values():
        if _has_nonempty_description(skill.description):
            continue
        findings.append(
            ValidationFinding(
                code=_MISSING_SKILL_DESCRIPTION_CODE,
                message=_missing_skill_description_message(skill),
            )
        )
    return findings


def _has_nonempty_description(description: str | None) -> bool:
    """Return whether *description* is a usable routing summary."""
    return bool(description and description.strip())


def _missing_skill_description_message(skill: Skill) -> str:
    """Return the train-time message for a skill with no description."""
    prefix = (
        f"Skill {skill.id!r} has no description. Add a non-empty "
        "'description' in skill.md frontmatter"
    )
    if not skill.llm_invokable:
        return (
            f"{prefix}; llm_invokable: false skills are not orchestrator routing "
            "targets, but the field is still required."
        )
    return f"{prefix}; the orchestrator routes on that text."


def validate_ordered_block_structure(catalog: SkillCatalog) -> list[ValidationFinding]:
    """Reject blocks-only skills with a bad entry.

    A blocks-only skill has exactly one entry block: the only ordered block
    that is not the target of a same-skill ``call:`` or ``link:``. Every
    other block must be reachable from that entry. Bundled and
    engine-managed skills use the same rule.
    """
    findings: list[ValidationFinding] = []
    for skill in catalog.skills.values():
        findings.extend(_ordered_block_structure_findings(skill))
    return findings


def _ordered_block_structure_findings(skill: Skill) -> list[ValidationFinding]:
    """Return entry findings for one skill."""
    findings: list[ValidationFinding] = []
    if skill_has_prose(skill):
        return findings
    blocks = ordered_blocks_in_body(skill)
    if not blocks:
        return findings
    entries = entry_block_ids(skill)
    if len(entries) == 0:
        findings.append(
            ValidationFinding(
                code=_NO_ENTRY_BLOCK_CODE,
                message=(f"Skill {skill.id!r} has no entry ordered block."),
            )
        )
        return findings
    if len(entries) > 1:
        named = ", ".join(repr(block_id) for block_id in entries)
        findings.append(
            ValidationFinding(
                code=_MULTIPLE_ENTRY_BLOCKS_CODE,
                message=(
                    f"Skill {skill.id!r} has more than one entry ordered block: "
                    f"{named}."
                ),
            )
        )
        return findings
    unreachable = unreachable_ordered_block_ids(skill)
    if unreachable:
        named = ", ".join(repr(block_id) for block_id in unreachable)
        noun = "ordered block" if len(unreachable) == 1 else "ordered blocks"
        verb = "is" if len(unreachable) == 1 else "are"
        findings.append(
            ValidationFinding(
                code=_UNREACHABLE_ORDERED_BLOCK_CODE,
                message=(
                    f"Skill {skill.id!r} {noun} {named} {verb} not reachable "
                    f"from the entry block {entries[0]!r}."
                ),
            )
        )
    return findings


def validate_prose_instruction_scopes(
    catalog: SkillCatalog,
    project_memory: ProjectMemorySchema,
) -> list[ValidationFinding]:
    """Check prose ``if:`` conditions on loaded skills are authorable.

    Structural ``else:`` / ``elif:`` / empty-body errors are raised at
    ``skill.md`` compile time (helpers in
    :mod:`~rasa.mantle.skills.prose_scoping`) and surface via
    :func:`validate_skill_loading`. Empty ``if:`` conditions use the shared
    :func:`~rasa.mantle.skills.prose_scoping.is_empty_prose_if_condition`
    predicate. This check also covers unsupported expression constructs and
    memory that the skill cannot read at runtime (see
    :func:`~rasa.mantle.memory.manager.readable_memory_slot_names` — the same
    rules as ``MemoryManager.read_all`` / prompt filtering).
    """
    findings: list[ValidationFinding] = []
    for skill in catalog.skills.values():
        known_memory_keys = readable_memory_slot_names(
            catalog, project_memory, skill.id
        )
        findings.extend(_prose_scope_findings_for_skill(skill, known_memory_keys))
    return findings


def _prose_scope_findings_for_skill(
    skill: Skill,
    known_memory_keys: frozenset[str],
) -> list[ValidationFinding]:
    """Return findings for one skill's prose ``if:`` condition strings."""
    findings: list[ValidationFinding] = []
    for segment in prose_segments_from_body(skill):
        if segment.condition is None:
            continue
        if is_empty_prose_if_condition(segment.condition):
            findings.append(
                ValidationFinding(
                    code=_EMPTY_IF_CONDITION_CODE,
                    message=(
                        f"Skill {skill.id!r} has a prose 'if:' segment with an "
                        "empty condition. Provide an expression such as "
                        "'memory.<skill_id>.<entry> == …'."
                    ),
                )
            )
            continue
        condition = segment.condition.strip()
        try:
            validate_condition_syntax(condition)
        except ConditionEvaluationError as exc:
            findings.append(
                ValidationFinding(
                    code=_INVALID_IF_EXPRESSION_CODE,
                    message=(
                        f"Skill {skill.id!r} has an invalid prose 'if:' "
                        f"condition {condition!r}: {exc}. Fix the expression "
                        "or move exclusive branching into an ordered block."
                    ),
                )
            )
            continue
        for memory_key in sorted(extract_memory_keys(condition)):
            if memory_key in known_memory_keys:
                continue
            findings.append(
                ValidationFinding(
                    code=_UNKNOWN_MEMORY_KEY_CODE,
                    message=(
                        f"Skill {skill.id!r} has a prose 'if:' condition "
                        f"referencing memory key {memory_key!r} that is not "
                        "readable while this skill is active. Use this "
                        "skill's own memory.yml fields, another skill's "
                        "public fields, or project memory.yml (not another "
                        "skill's private slots)."
                    ),
                )
            )
    return findings


def validate_structured_condition_expressions(
    catalog: SkillCatalog,
    project_memory: ProjectMemorySchema,
) -> list[ValidationFinding]:
    """Validate condition syntax on structured surfaces beyond prose ``if:``.

    Covers tool ``requires``, skill/step/block ``complete_when``, branched
    step ``next`` conditions, and verbatim ``utter:`` ``when`` expressions.
    """
    findings: list[ValidationFinding] = []
    for skill in catalog.skills.values():
        known_memory_keys = readable_memory_slot_names(
            catalog, project_memory, skill.id
        )
        findings.extend(
            _structured_condition_findings_for_skill(skill, known_memory_keys)
        )
    return findings


def _structured_condition_findings_for_skill(
    skill: Skill,
    known_memory_keys: frozenset[str],
) -> list[ValidationFinding]:
    """Return syntax and readable-key findings for one skill's condition strings."""
    findings: list[ValidationFinding] = []
    if skill.complete_when is not None and skill.complete_when.condition:
        findings.extend(
            _condition_expression_findings(
                skill.complete_when.condition,
                location=(f"Skill {skill.id!r} frontmatter complete_when.condition"),
                skill_id=skill.id,
                known_memory_keys=known_memory_keys,
            )
        )
    for trigger in skill.verbatim_triggers:
        if trigger.when_condition is not None:
            findings.extend(
                _condition_expression_findings(
                    trigger.when_condition,
                    location=(
                        f"Skill {skill.id!r} utter trigger "
                        f"{trigger.response_name!r} when"
                    ),
                    skill_id=skill.id,
                    known_memory_keys=known_memory_keys,
                )
            )
    for gate, location in _iter_tool_gates(skill):
        if gate.requires is not None:
            findings.extend(
                _condition_expression_findings(
                    gate.requires,
                    location=(
                        f"Skill {skill.id!r} tool constraint {gate.name!r} "
                        f"({location}) requires"
                    ),
                    skill_id=skill.id,
                    known_memory_keys=known_memory_keys,
                )
            )
    for block in ordered_blocks_in_body(skill):
        if block.complete_when is not None:
            findings.extend(
                _condition_expression_findings(
                    block.complete_when,
                    location=(
                        f"Skill {skill.id!r} ordered block "
                        f"{block.block_id!r} complete_when"
                    ),
                    skill_id=skill.id,
                    known_memory_keys=known_memory_keys,
                )
            )
        for step in block.steps:
            findings.extend(
                _step_condition_expression_findings(
                    skill.id,
                    step,
                    target_label=f"ordered block {block.block_id!r}",
                    known_memory_keys=known_memory_keys,
                )
            )
    for target in iter_resolved_activation_targets(skill):
        for step in target.steps:
            findings.extend(
                _step_condition_expression_findings(
                    skill.id,
                    step,
                    target_label=target.target_id,
                    known_memory_keys=known_memory_keys,
                )
            )
    return findings


def _step_condition_expression_findings(
    skill_id: str,
    step: Step,
    *,
    target_label: str,
    known_memory_keys: frozenset[str],
) -> list[ValidationFinding]:
    findings: list[ValidationFinding] = []
    complete_when = getattr(step, "complete_when", None)
    if isinstance(complete_when, str) and complete_when.strip():
        findings.extend(
            _condition_expression_findings(
                complete_when,
                location=(
                    f"Skill {skill_id!r}, target {target_label!r}, "
                    f"step {step.id!r} complete_when"
                ),
                skill_id=skill_id,
                known_memory_keys=known_memory_keys,
            )
        )
    next_value = getattr(step, "next", None)
    if isinstance(next_value, list):
        for index, branch in enumerate(next_value):
            if not isinstance(branch, NextBranch) or branch.if_ is None:
                continue
            findings.extend(
                _condition_expression_findings(
                    branch.if_,
                    location=(
                        f"Skill {skill_id!r}, target {target_label!r}, "
                        f"step {step.id!r} next[{index}] if"
                    ),
                    skill_id=skill_id,
                    known_memory_keys=known_memory_keys,
                )
            )
    return findings


def _condition_expression_findings(
    condition: str,
    *,
    location: str,
    skill_id: str,
    known_memory_keys: frozenset[str],
) -> list[ValidationFinding]:
    """Validate one condition string's syntax and readable memory references."""
    expr = condition.strip()
    if not expr:
        return []
    findings: list[ValidationFinding] = []
    try:
        validate_condition_syntax(expr)
    except ConditionEvaluationError as exc:
        findings.append(
            ValidationFinding(
                code=_INVALID_STRUCTURED_CONDITION_CODE,
                message=f"{location} has invalid condition {expr!r}: {exc}",
            )
        )
        return findings
    for memory_key in sorted(extract_memory_keys(expr)):
        if memory_key in known_memory_keys:
            continue
        findings.append(
            ValidationFinding(
                code=_UNKNOWN_STRUCTURED_MEMORY_KEY_CODE,
                message=(
                    f"{location} references memory key {memory_key!r} that is "
                    f"not readable while skill {skill_id!r} is active. Use this "
                    "skill's own memory.yml fields, another skill's public fields, "
                    "or project memory.yml (not another skill's private slots)."
                ),
            )
        )
    return findings


def validate_prose_memory_references(
    catalog: SkillCatalog,
    project_memory: ProjectMemorySchema,
) -> list[ValidationFinding]:
    """Check ``@memory`` tokens in LLM-facing instruction text are readable.

    Scans outer prose segment **bodies** (not ``if:`` conditions) and
    ordered-block :class:`~rasa.mantle.skills.steps.AutonomousStep`
    ``instructions``. Uses the same readable set as
    :func:`~rasa.mantle.memory.manager.readable_memory_slot_names` (own
    public+private, other skills' public, project).
    ``@memory.system.*`` is never readable and always fails.
    """
    findings: list[ValidationFinding] = []
    for skill in catalog.skills.values():
        known_memory_keys = readable_memory_slot_names(
            catalog, project_memory, skill.id
        )
        findings.extend(
            _prose_memory_reference_findings_for_skill(skill, known_memory_keys)
        )
    return findings


def _prose_memory_reference_findings_for_skill(
    skill: Skill,
    known_memory_keys: frozenset[str],
) -> list[ValidationFinding]:
    """Return findings for unreadable ``@memory`` tokens on one skill."""
    findings: list[ValidationFinding] = []
    seen_unreadable: set[str] = set()
    for text in llm_facing_instruction_texts(skill):
        for memory_key in collect_prose_memory_references(text):
            if memory_key in known_memory_keys or memory_key in seen_unreadable:
                continue
            seen_unreadable.add(memory_key)
            findings.append(
                ValidationFinding(
                    code=_UNKNOWN_MEMORY_REFERENCE_CODE,
                    message=(
                        f"Skill {skill.id!r} references "
                        f"'@memory.{memory_key}' in instruction prose, but "
                        "that memory is not readable while this skill is "
                        "active. Use this skill's own fields (public or "
                        "private), another skill's public fields, or "
                        "project memory. "
                        "'@memory.system.*' is not supported."
                    ),
                )
            )
    return findings


def collect_incomplete_memory_reference_findings(
    catalog: SkillCatalog,
) -> list[ValidationFinding]:
    """Error when instruction bodies contain incomplete ``@memory`` lookalikes.

    Live substitution only understands ``@memory.<namespace>.<entry>``. Bare
    or one-segment forms (``@memory``, ``@memory.project``) cannot be
    substituted; fail train so authors fix the token before deploy.
    """
    findings: list[ValidationFinding] = []
    for skill in catalog.skills.values():
        seen: set[str] = set()
        for text in llm_facing_instruction_texts(skill):
            for token in collect_incomplete_prose_memory_tokens(text):
                if token in seen:
                    continue
                seen.add(token)
                findings.append(
                    ValidationFinding(
                        code=_INCOMPLETE_MEMORY_REFERENCE_CODE,
                        message=(
                            f"Skill {skill.id!r} contains {token!r} in "
                            "instruction prose. Live values require "
                            "'@memory.<namespace>.<entry>' (for example "
                            "'@memory.project.card_id'); incomplete tokens "
                            "are left as literal text at runtime."
                        ),
                    )
                )
    return findings


def collect_incomplete_prose_at_token_findings(
    catalog: SkillCatalog,
) -> list[ValidationFinding]:
    """Error when instruction bodies contain incomplete ``@skill``/``@block``/``@tool``.

    Live substitution and catalog wiring only understand one-segment tokens
    (``@skill.<skill_id>``, ``@block.<block_id>``, ``@tool.<name>``). Bare or
    extra-segment forms are left as literal text; fail train so authors fix
    them before deploy.
    """
    findings: list[ValidationFinding] = []
    for skill in catalog.skills.values():
        seen: set[str] = set()
        for text in llm_facing_instruction_texts(skill):
            for token in collect_incomplete_prose_at_tokens(text):
                if token in seen:
                    continue
                seen.add(token)
                findings.append(
                    ValidationFinding(
                        code=_INCOMPLETE_AT_REFERENCE_CODE,
                        message=(
                            f"Skill {skill.id!r} contains {token!r} in "
                            "instruction prose. Use '@skill.<skill_id>', "
                            "'@block.<block_id>', or '@tool.<name>' (a "
                            "single id after the prefix); incomplete tokens "
                            "are left as literal text at runtime."
                        ),
                    )
                )
    return findings


def collect_session_reference_in_instruction_findings(
    catalog: SkillCatalog,
) -> list[ValidationFinding]:
    """Error when instruction bodies contain legacy ``session.<namespace>.<entry>``.

    Structured conditions belong in ``if:`` segments and must use ``memory.*``.
    In LLM-facing instruction prose authors almost certainly meant ``@memory.…``
    for a live value. Conditions are not scanned here.
    """
    findings: list[ValidationFinding] = []
    for skill in catalog.skills.values():
        seen: set[str] = set()
        for text in llm_facing_instruction_texts(skill):
            for match in _PROSE_SESSION_REF_PATTERN.finditer(text):
                session_path = f"session.{match.group(1)}.{match.group(2)}"
                if session_path in seen:
                    continue
                seen.add(session_path)
                findings.append(
                    ValidationFinding(
                        code=_SESSION_IN_INSTRUCTIONS_CODE,
                        message=(
                            f"Skill {skill.id!r} contains {session_path!r} in "
                            "instruction prose. Legacy 'session.*' is not "
                            "supported; it is not substituted in free prose. "
                            "For a live value in instructions, use "
                            "'@memory.<namespace>.<entry>', or move a scoped "
                            "check into an 'if:' condition using 'memory.*'."
                        ),
                    )
                )
    return findings


def validate_execute_step_parameters(
    catalog: SkillCatalog,
    project_memory: ProjectMemorySchema,
) -> list[ValidationFinding]:
    """Check ``execute_tool`` parameters that reference memory.

    ``record_handoff``, ``listen``, and ``hangup`` take no builder arguments,
    so any ``parameters`` map on those steps fails here. The runtime would
    otherwise reject ``record_handoff`` arguments and stay on the step.

    Plain literals (``full``, numbers, booleans) are left alone on other tools.
    Values that are canonical ``memory.<namespace>.<entry>`` references must
    name memory readable while the skill is active — same visibility rules as
    prose ``if:`` conditions. Legacy ``session.*`` and malformed ``memory.*``
    lookalikes fail at train time instead of being passed through as literal
    tool arguments at runtime.
    """
    findings: list[ValidationFinding] = []
    for skill in catalog.skills.values():
        known_memory_keys = readable_memory_slot_names(
            catalog, project_memory, skill.id
        )
        findings.extend(
            _execute_step_parameter_findings_for_skill(skill, known_memory_keys)
        )
    return findings


def _looks_like_session_reference(value: str) -> bool:
    """Return whether *value* is authored as a legacy ``session.*`` reference."""
    return value.strip().startswith("session.")


def _looks_like_memory_reference(value: str) -> bool:
    """Return whether *value* is authored as a ``memory.*`` path or expression."""
    return value.strip().startswith("memory.")


def _execute_step_parameter_findings_for_skill(
    skill: Skill,
    known_memory_keys: frozenset[str],
) -> list[ValidationFinding]:
    """Return findings for one skill's ``ExecuteStep.parameters`` values."""
    findings: list[ValidationFinding] = []
    for target in iter_resolved_activation_targets(skill):
        for step in target.steps:
            if not isinstance(step, ExecuteStep):
                continue
            if (
                step.execute_tool
                in EXECUTE_ONLY_TOOL_NAMES | TURN_CONTROL_EXECUTE_TOOL_NAMES
                and step.parameters
            ):
                findings.append(
                    ValidationFinding(
                        code=_EXECUTE_ONLY_PARAMETERS_CODE,
                        message=(
                            f"Skill {skill.id!r} target {target.target_id!r} step "
                            f"{step.id!r} passes parameters to tool "
                            f"{step.execute_tool!r}, which takes none. Remove "
                            "'parameters' from this step."
                        ),
                    )
                )
                continue
            for param_name, param_value in step.parameters.items():
                if not isinstance(param_value, str):
                    continue
                memory_key = _try_parse_memory_reference(param_value)
                if memory_key is not None:
                    if memory_key not in known_memory_keys:
                        findings.append(
                            ValidationFinding(
                                code=_UNKNOWN_EXECUTE_SESSION_PARAM_CODE,
                                message=(
                                    f"Skill {skill.id!r} target "
                                    f"{target.target_id!r} step "
                                    f"{step.id!r} parameter {param_name!r} "
                                    f"references memory key {memory_key!r} that "
                                    "is not readable while this skill is active. "
                                    "Use this skill's own memory.yml fields, "
                                    "another skill's public fields, or project "
                                    "memory.yml (not another skill's private "
                                    "slots)."
                                ),
                            )
                        )
                    continue
                if _looks_like_session_reference(param_value):
                    findings.append(
                        ValidationFinding(
                            code=_INVALID_EXECUTE_SESSION_PARAM_CODE,
                            message=(
                                f"Skill {skill.id!r} target {target.target_id!r} step "
                                f"{step.id!r} parameter {param_name!r} value "
                                f"{param_value!r} uses legacy 'session.*'. Use "
                                "'memory.<skill_id|project|system>.<entry_name>' "
                                "or a plain literal that does not start with "
                                "'session.'."
                            ),
                        )
                    )
                    continue
                if not _looks_like_memory_reference(param_value):
                    continue
                findings.append(
                    ValidationFinding(
                        code=_INVALID_EXECUTE_MEMORY_PARAM_CODE,
                        message=(
                            f"Skill {skill.id!r} target {target.target_id!r} step "
                            f"{step.id!r} parameter {param_name!r} value "
                            f"{param_value!r} looks like a memory reference "
                            "but is not the namespaced form "
                            "'memory.<skill_id|project|system>.<entry_name>'. "
                            "Fix the reference, or use a plain literal string "
                            "that does not start with 'memory.'."
                        ),
                    )
                )
    return findings


def validate_target_transitions(catalog: SkillCatalog) -> list[ValidationFinding]:
    """Check every ``next`` target resolves to a step in the same target or END."""
    findings: list[ValidationFinding] = []
    for skill in catalog.skills.values():
        for target in iter_resolved_activation_targets(skill):
            findings.extend(_target_transition_findings(skill, target))
    return findings


def _target_transition_findings(
    skill: Skill, resolved_target: ResolvedActivationTarget
) -> list[ValidationFinding]:
    """Report invalid ``next`` routing in a resolved target."""
    valid_targets = {step.id for step in resolved_target.steps} | {END_STEP}
    findings = [
        ValidationFinding(
            code="mantle.validation.target.unresolved_next",
            message=(
                f"Step {step.id!r} of target {resolved_target.target_id!r} "
                f"(skill {skill.id!r}, "
                f"{_resolved_target_location(resolved_target)}) "
                f"routes to {target!r}, which is not a step in "
                "the target. Point 'next' at an existing step id "
                "or 'END'."
            ),
        )
        for step in resolved_target.steps
        for target in _next_targets(step)
        if target not in valid_targets
    ]
    findings.extend(
        ValidationFinding(
            code="mantle.validation.target.next_missing_else",
            message=(
                f"Step {step.id!r} of ordered block "
                f"{resolved_target.target_id!r} "
                f"(skill {skill.id!r}, "
                f"{_resolved_target_location(resolved_target)}) "
                "has conditional 'next' branches but no 'else'. "
                "Add an 'else' branch so routing always has a fallback "
                "(use 'else: END' to finish the ordered block)."
            ),
        )
        for step in resolved_target.steps
        if _next_has_if_without_else(step)
    )
    return findings


def _next_has_if_without_else(step: Step) -> bool:
    """Test whether a branched ``next`` has conditions but no fallback."""
    next_value = getattr(step, "next", None)
    if not isinstance(next_value, list):
        return False
    has_if = any(branch.if_ is not None for branch in next_value)
    has_else = any(branch.if_ is None for branch in next_value)
    return has_if and not has_else


def validate_links_and_calls(
    project_catalog: SkillCatalog, merged_catalog: SkillCatalog
) -> list[ValidationFinding]:
    """Check ``link`` / ``call`` targets resolve to a known, activatable target.

    Targets are resolved against *merged_catalog* the same way runtime activation
    does: explicit compiled ids match directly; bare skill ids map to the
    callee's entry target via
    :func:`~rasa.mantle.skills.catalog.resolve_call_activation_target_id`
    and :func:`~rasa.mantle.skills.catalog.resolve_link_activation_target_id`.

    Internal ordered blocks (``routable`` ``False``) must not be ``call`` /
    ``link`` targets from any skill. They are entered only via same-skill LLM
    ``activate`` while the inline family is active. An ordered block must not
    ``call:`` or ``link:`` the id of the skill that contains it. That target
    means "start this skill", and starting the skill starts its entry block.
    When that entry is the block that contains the step, the block starts
    itself again.
    """
    findings: list[ValidationFinding] = []
    for skill in project_catalog.skills.values():
        for target in iter_resolved_activation_targets(skill):
            for step in target.steps:
                findings.extend(
                    _findings_for_link_or_call_step(skill, target, step, merged_catalog)
                )
    return findings


def validate_default_skill_links_and_calls(
    default_catalog: SkillCatalog,
    project_catalog: SkillCatalog,
    merged_catalog: SkillCatalog,
) -> list[ValidationFinding]:
    """Check that bundled default skills do not start a never-startable skill.

    :func:`validate_links_and_calls` walks project skills only. A default skill
    that ``call:``s or ``link:``s a project skill that is off would otherwise
    go unchecked. Only the unavailable check runs here, since the rest of a
    default skill's links are validated upstream. A project skill with the same
    id overrides the default, so the override is checked above instead.
    """
    findings: list[ValidationFinding] = []
    for skill in default_catalog.skills.values():
        if skill.id in project_catalog.skills:
            continue
        for target in iter_resolved_activation_targets(skill):
            for step in target.steps:
                target_id, keyword = _link_or_call_target(step)
                if target_id is None:
                    continue
                findings.extend(
                    _unavailable_callee_findings_for_step(
                        skill, target, step, keyword, target_id, merged_catalog
                    )
                )
    return findings


def _findings_for_link_or_call_step(
    skill: Skill,
    resolved_target: ResolvedActivationTarget,
    step: Step,
    merged_catalog: SkillCatalog,
) -> list[ValidationFinding]:
    """Validate one step's ``link`` / ``call`` target, if any."""
    target, keyword = _link_or_call_target(step)
    if target is None:
        return []
    if target == skill.id:
        return [
            ValidationFinding(
                code="mantle.validation.skill.self_skill_not_callable",
                message=(
                    f"Step {step.id!r} in skill {skill.id!r} "
                    f"({_resolved_target_location(resolved_target)}) uses "
                    f"'{keyword}: {target}'. An ordered block cannot call or "
                    "link the skill that contains it. That starts the skill "
                    "again, which starts its entry block."
                ),
            )
        ]
    if not _link_or_call_target_resolves(merged_catalog, target, keyword):
        return [
            ValidationFinding(
                code=f"mantle.validation.target.unresolved_{keyword}",
                message=(
                    f"Step {step.id!r} of target {resolved_target.target_id!r} (skill "
                    f"{skill.id!r}, {_resolved_target_location(resolved_target)}) uses "
                    f"'{keyword}: {target}', but no activation target "
                    "with that id exists in the project or the bundled "
                    "default skills."
                ),
            )
        ]
    resolved_call_target = _resolved_link_or_call_target(
        merged_catalog, target, keyword
    )
    # Non-routable same-skill ordered blocks are not call/link targets.
    if resolved_call_target is not None and not resolved_call_target.routable:
        return [
            ValidationFinding(
                code="mantle.validation.target.internal_not_callable",
                message=(
                    f"Step {step.id!r} in skill {skill.id!r} "
                    f"({_resolved_target_location(resolved_target)}) uses "
                    f"'{keyword}: {target}', but {target!r} is another "
                    "ordered block in the same skill. Use call/link only "
                    "to start a different skill. Switching between "
                    "ordered blocks in this skill happens while the "
                    "skill is already active — do not point call/link "
                    "at them."
                ),
            )
        ]
    return _unavailable_callee_findings_for_step(
        skill, resolved_target, step, keyword, target, merged_catalog
    )


def _unavailable_callee_findings_for_step(
    caller: Skill,
    resolved_target: ResolvedActivationTarget,
    step: Step,
    keyword: str,
    target: str,
    catalog: SkillCatalog,
) -> list[ValidationFinding]:
    """Return the finding for a ``call`` / ``link`` target that is never startable."""
    callee = catalog.owning_skill_for_target_id(target)
    if callee is None:
        return []
    finding = _unavailable_callee_finding(
        caller,
        callee,
        use=(
            f"step {step.id!r} ({_resolved_target_location(resolved_target)}) "
            f"uses '{keyword}: {target}'"
        ),
        catalog=catalog,
    )
    return [finding] if finding is not None else []


def _unavailable_callee_finding(
    caller: Skill,
    callee: Skill,
    *,
    use: str,
    catalog: SkillCatalog,
    conditional_code: str = _CONDITIONAL_CALLEE_CODE,
) -> ValidationFinding | None:
    """Reject starting an unavailable skill from another skill.

    A skill with ``unavailable: true`` is never startable. A conditional one may
    be started only by a caller with the identical ``unavailable`` condition,
    since the two are then unavailable in the same sessions. That holds only
    while the condition reads seed fields: a write-once field can flip during a
    session, and a caller that is still finishing would then start an off skill.
    *catalog* must carry the project memory classification.
    """
    if callee.unavailable:
        return ValidationFinding(
            code=_ALWAYS_UNAVAILABLE_CALLEE_CODE,
            message=(
                f"Skill {caller.id!r}: {use}, but skill {callee.id!r} has "
                "unavailable: true, so it can never start. Remove the reference "
                "or the unavailable key."
            ),
        )
    if callee.unavailable_when is None:
        return None
    identical = have_identical_condition(
        caller.unavailable_when, callee.unavailable_when
    )
    if identical and not _reads_write_once_field(callee.unavailable_when, catalog):
        return None
    if identical:
        advice = (
            "The condition reads a write-once field, which can change during a "
            "session, so an identical condition does not let the caller start it. "
            "Start the skill another way."
        )
    else:
        advice = (
            "Give both skills the identical unavailable condition, or start the "
            "skill another way."
        )
    return ValidationFinding(
        code=conditional_code,
        message=(
            f"Skill {caller.id!r}: {use}, but skill {callee.id!r} is unavailable "
            f"when {callee.unavailable_when!r}, so it is off in the sessions where "
            f"that condition holds. {advice}"
        ),
    )


def _reads_write_once_field(condition: str, catalog: SkillCatalog) -> bool:
    """Return whether *condition* reads a write-once project field."""
    return bool(project_fields_read_by([condition]) & catalog.open_condition_fields)


def _resolved_link_or_call_target(
    catalog: SkillCatalog, target: str, keyword: str
) -> ResolvedActivationTarget | None:
    """Return the target that runtime activation would push for *target*."""
    if keyword == "call":
        target_id = resolve_call_activation_target_id(catalog, target)
    else:
        target_id = resolve_link_activation_target_id(catalog, target)
    return catalog.resolve_activation_target(target_id)


def _link_or_call_target_resolves(
    catalog: SkillCatalog, target: str, keyword: str
) -> bool:
    """Return whether *target* resolves the same way as runtime activation."""
    if catalog.resolve_activation_target(target) is not None:
        return True
    if catalog.owning_skill_for_target_id(target) is None:
        return False
    if keyword == "call":
        target_id = resolve_call_activation_target_id(catalog, target)
    else:
        target_id = resolve_link_activation_target_id(catalog, target)
    return catalog.resolve_activation_target(target_id) is not None


def validate_responses_and_actions(
    catalog: SkillCatalog, response_names: set[str]
) -> list[ValidationFinding]:
    """Check action/utterance references against the merged response registry.

    The engine has no custom action server, so a target ``action`` must be an
    ``utter_*`` response that exists. Waiting and ending the conversation are
    ``execute_tool`` steps. Explicit collect ``utterance`` names that look
    like responses must also exist.
    """
    findings: list[ValidationFinding] = []
    for skill in catalog.skills.values():
        for target in iter_resolved_activation_targets(skill):
            for step in target.steps:
                findings.extend(_response_findings(skill, target, step, response_names))
    return findings


def validate_tool_and_verbatim_refs(
    catalog: SkillCatalog, responses: ResponseRegistry
) -> list[ValidationFinding]:
    """Validate tool-gate and ``utter:`` response refs in one catalog pass.

    Checks:

    - ``on_success`` / ``on_failure``, skill ``utter:``, and
      ``requires_confirmation`` ask/denial names exist in *responses* and every
      variant row has non-whitespace ``text`` or a ``custom`` object (empty
      bodies are skipped at runtime with a log only). Omitted confirmation
      names leave that response to the LLM.

    Skill- and target-level gates that share the same name and field values are
    checked once so markdown merge (target tools folded into skill logic) does
    not double-report.
    """
    findings: list[ValidationFinding] = []
    for skill in catalog.skills.values():
        for gate, location in _iter_tool_gates(skill):
            findings.extend(
                _gated_tool_ref_findings(
                    skill=skill, gate=gate, location=location, responses=responses
                )
            )
        for trigger in skill.verbatim_triggers:
            findings.extend(
                _response_ref_findings(
                    response_name=trigger.response_name,
                    responses=responses,
                    unknown_code=_UNKNOWN_VERBATIM_TRIGGER_RESPONSE_CODE,
                    unknown_message=(
                        f"Skill {skill.id!r} utter trigger "
                        f"{trigger.response_name!r} is not defined in any "
                        "responses.yml."
                    ),
                    empty_message=(
                        f"Skill {skill.id!r} utter trigger "
                        f"{trigger.response_name!r} references a response with "
                        "an empty body in responses.yml; provide non-whitespace "
                        "text or a custom object."
                    ),
                )
            )
    return findings


def validate_llm_invokable_tools_have_execute_steps(
    catalog: SkillCatalog,
) -> list[ValidationFinding]:
    """Warn when an ``llm_invokable: false`` tool has no ``execute_tool`` step.

    Such a tool is withheld from the model, so only an ordered-block
    ``execute_tool`` step can ever run it. With no step naming it in the same
    skill, it is dead weight (usually a forgotten step or a typo in the tool
    name). Warning severity: the project still trains.
    """
    findings: list[ValidationFinding] = []
    for skill in catalog.skills.values():
        execute_names = {
            step.execute_tool
            for target in iter_resolved_activation_targets(skill)
            for step in target.steps
            if isinstance(step, ExecuteStep)
        }
        reported: set[str] = set()
        for gate, location in _iter_tool_gates(skill):
            if gate.llm_invokable or gate.name in execute_names:
                continue
            if gate.name in reported:
                continue
            reported.add(gate.name)
            findings.append(
                ValidationFinding(
                    code=_UNREFERENCED_LLM_INVOKABLE_FALSE_TOOL_CODE,
                    severity="warning",
                    message=(
                        f"Tool {gate.name!r} ({location}) sets "
                        "'llm_invokable: false' but no 'execute_tool' step in "
                        f"skill {skill.id!r} references it, so nothing can ever "
                        "run it. Add an 'execute_tool' step for it or remove "
                        "'llm_invokable: false'."
                    ),
                )
            )
    return findings


def validate_cancel_skill_confirmation_refs(
    confirmation: RequiresConfirmation | None,
    responses: ResponseRegistry,
) -> list[ValidationFinding]:
    """Check ``cancel`` confirmation response names against the registry.

    Omitted names leave the wording to the model. A set name must exist and
    every variant must have non-whitespace text or a ``custom`` object.
    Finding codes match a skill tool's ``requires_confirmation``.
    """
    if confirmation is None:
        return []
    findings: list[ValidationFinding] = []
    location = f"orchestrator.tool_constraints.{TOOL_CANCEL}"
    for field_name, response_name in (
        (UTTER_FOR_CONFIRMATION_FIELD, confirmation.utter_for_confirmation),
        (UTTER_ON_USER_DENIAL_FIELD, confirmation.utter_on_user_denial),
    ):
        if response_name is None:
            continue
        field_path = f"{REQUIRES_CONFIRMATION_FIELD}.{field_name}"
        findings.extend(
            _response_ref_findings(
                response_name=response_name,
                responses=responses,
                unknown_code=_UNKNOWN_REQUIRES_CONFIRMATION_RESPONSE_CODE,
                unknown_message=(
                    f"{location} sets {field_path}={response_name!r}, but no "
                    "such response is defined in any responses.yml."
                ),
                empty_message=(
                    f"{location} sets {field_path}={response_name!r}, but that "
                    "response has an empty body in responses.yml; provide "
                    "non-whitespace text or a custom object."
                ),
            )
        )
    return findings


def validate_builtin_skills(
    default_result: SkillCatalogLoadResult,
    *,
    project_root: Path | None = None,
) -> list[ValidationFinding]:
    """Check every bundled default skill actually loaded.

    The default-skill loader logs-and-skips unparseable skills, so a broken
    bundled skill would otherwise silently disappear from the catalog (and the
    project would run without it). Load errors are always reported — even when
    every bundled skill failed to parse — while an empty catalog *without* load
    errors indicates a broken installation missing its packaged skills.

    When ``project_root`` is set, the project must also carry each packaged
    skill, with every file that skill ships, under ``skills/<id>/``. A
    missing skill or file fails training.
    ``builtin_session_start`` ships only ``skill.md``, so that is all it
    requires.
    """
    findings = [
        ValidationFinding(
            code="mantle.validation.default_skills.failed_to_load",
            message=(
                f"Bundled default skill directory {directory!r} failed to load "
                f"and would be silently skipped: {error}. The rasa installation "
                "is broken; reinstall it or report the problem."
            ),
        )
        for directory, error in default_result.load_errors
    ]
    if not default_result.catalog.skills and not findings:
        findings.append(
            ValidationFinding(
                code="mantle.validation.default_skills.none_bundled",
                message=(
                    "No bundled default skills were loaded. The rasa "
                    "installation is missing its packaged default skills."
                ),
            )
        )
    if project_root is not None:
        findings.extend(_project_builtin_skill_findings(project_root))
    return findings


def _packaged_builtin_skills_root() -> Path:
    return Path(__file__).resolve().parent.parent / "builtin_skills"


def _packaged_builtin_skill_dirs() -> list[Path]:
    root = _packaged_builtin_skills_root()
    if not root.is_dir():
        return []
    return sorted(
        child
        for child in root.iterdir()
        if child.is_dir()
        and not child.name.startswith("_")
        and (child / "skill.md").is_file()
    )


def _shipped_skill_files(skill_dir: Path) -> set[str]:
    """Return project files in a skill directory, relative to that directory.

    Package modules and caches are not part of the training contract.
    """
    relative: set[str] = set()
    for path in skill_dir.rglob("*"):
        if not path.is_file():
            continue
        parts = path.relative_to(skill_dir).parts
        if any(part.startswith("_") for part in parts) or path.suffix == ".pyc":
            continue
        relative.add(path.relative_to(skill_dir).as_posix())
    return relative


def _project_builtin_skill_findings(project_root: Path) -> list[ValidationFinding]:
    """Require each packaged built-in under ``skills/<id>/``."""
    packaged = _packaged_builtin_skill_dirs()
    findings: list[ValidationFinding] = []
    skills_root = project_root / MANTLE_SKILLS_DIR
    for skill_dir in packaged:
        destination = skills_root / skill_dir.name
        if not destination.is_dir():
            findings.append(
                ValidationFinding(
                    code=_MISSING_BUILTIN_SKILL_CODE,
                    message=(
                        f"Built-in skill {skill_dir.name!r} is missing. "
                        f"Add skills/{skill_dir.name}/. "
                        f"See {_BUILTIN_SKILLS_DOCS_URL}."
                    ),
                    docs_url=_BUILTIN_SKILLS_DOCS_URL,
                )
            )
            continue
        missing = sorted(
            _shipped_skill_files(skill_dir) - _shipped_skill_files(destination)
        )
        findings.extend(
            ValidationFinding(
                code=_MISSING_BUILTIN_FILE_CODE,
                message=(
                    f"Built-in skill {skill_dir.name!r} is missing {relative}. "
                    "The file must be at "
                    f"skills/{skill_dir.name}/{relative}. "
                    f"See {_BUILTIN_SKILLS_DOCS_URL}."
                ),
                docs_url=_BUILTIN_SKILLS_DOCS_URL,
            )
            for relative in missing
        )
    return findings


def collect_bundled_default_skill_authoring_findings(
    default_catalog: SkillCatalog,
) -> list[ValidationFinding]:
    """Run skill authoring checks that apply to bundled default skills.

    :func:`validate_builtin_skills` only reports load failures. Defaults are
    otherwise skipped by project-catalog checks, so a shipped default with a
    missing description or incomplete ``@`` token would train cleanly. These
    checks keep packaged skills under the same authoring rules as project
    skills.
    """
    findings: list[ValidationFinding] = []
    findings.extend(validate_skill_descriptions(default_catalog))
    findings.extend(validate_ordered_block_structure(default_catalog))
    findings.extend(collect_incomplete_memory_reference_findings(default_catalog))
    findings.extend(collect_incomplete_prose_at_token_findings(default_catalog))
    findings.extend(collect_session_reference_in_instruction_findings(default_catalog))
    return findings


def validate_builtin_skills_not_disabled(
    catalog: SkillCatalog,
) -> list[ValidationFinding]:
    """Reject ``unavailable: true`` on a built-in skill.

    The engine starts a built-in by id. Turning one off is not supported yet.
    """
    findings: list[ValidationFinding] = []
    for skill in sorted(catalog.skills.values(), key=lambda item: item.id):
        if not skill.is_default or not skill.unavailable:
            continue
        findings.append(
            ValidationFinding(
                code=_BUILTIN_DISABLED_CODE,
                message=(
                    f"Skill {skill.id!r} sets unavailable: true. Turning off "
                    "built-ins isn't supported yet. "
                    f"See {_BUILTIN_SKILLS_DOCS_URL}."
                ),
                docs_url=_BUILTIN_SKILLS_DOCS_URL,
            )
        )
    return findings


def validate_continue_interrupted_contract(
    catalog: SkillCatalog,
) -> list[ValidationFinding]:
    """Keep the resume decision the engine reads after the skill completes.

    ``request_type`` is the other engine contract, and the decline-skill
    check already requires that declaration because the engine writes it.
    ``wants_to_resume`` is the opposite direction: the skill writes it and
    the engine reads it, so a declaration with no write leaves the decision
    unset.
    """
    from rasa.mantle.builtin_skills import (
        BUILTIN_CONTINUE_INTERRUPTED,
        WANTS_TO_RESUME_ENTRY,
    )

    skill = catalog.skills.get(BUILTIN_CONTINUE_INTERRUPTED)
    if skill is None:
        return []

    declared = skill.memory.definition.all_fields()
    if WANTS_TO_RESUME_ENTRY not in declared:
        return [
            ValidationFinding(
                code=_MISSING_WANTS_TO_RESUME_CODE,
                message=(
                    f"Skill {BUILTIN_CONTINUE_INTERRUPTED!r} must declare "
                    f"memory entry {WANTS_TO_RESUME_ENTRY!r}. The engine reads "
                    "it after the skill completes."
                ),
                docs_url=_BUILTIN_SKILLS_DOCS_URL,
            )
        ]
    if _skill_writes_memory_entry(skill, WANTS_TO_RESUME_ENTRY):
        return []
    return [
        ValidationFinding(
            code=_WANTS_TO_RESUME_NOT_WRITTEN_CODE,
            message=(
                f"Skill {BUILTIN_CONTINUE_INTERRUPTED!r} declares "
                f"{WANTS_TO_RESUME_ENTRY!r} but no collect or set_memory "
                "step writes it. A prose body or a tool write does not "
                "count. Collect it or set it so the engine can read the "
                "user's answer."
            ),
            docs_url=_BUILTIN_SKILLS_DOCS_URL,
        )
    ]


def _skill_writes_memory_entry(skill: Skill, entry: str) -> bool:
    """Return whether a collect or set_memory step writes *entry*."""
    for target in iter_resolved_activation_targets(skill):
        for step in target.steps:
            if isinstance(step, CollectStep) and step.collect == entry:
                return True
            if isinstance(step, SetMemoryStep) and entry in step.set_memory:
                return True
    return False


def validate_private_system_memory_conditions(
    catalog: SkillCatalog,
) -> list[ValidationFinding]:
    """Reject a condition that reads a system entry skills are not shown.

    The readable list lives in Rasa's code (``EXPOSED_SYSTEM_ENTRIES``). Response
    conditions already reject the other entries.
    """
    exposed = {f"{SYSTEM_NAMESPACE}.{name}" for name in EXPOSED_SYSTEM_ENTRIES}
    readable = ", ".join(f"memory.{name}" for name in sorted(exposed))
    findings: list[ValidationFinding] = []
    reported: set[tuple[str, str]] = set()
    for skill in catalog.skills.values():
        for expression in _skill_condition_expressions(skill):
            try:
                keys = extract_memory_keys(expression)
            except ConditionEvaluationError:
                continue
            for key in sorted(keys):
                if not key.startswith(f"{SYSTEM_NAMESPACE}.") or key in exposed:
                    continue
                identity = (skill.id, key)
                if identity in reported:
                    continue
                reported.add(identity)
                findings.append(
                    ValidationFinding(
                        code=_PRIVATE_SYSTEM_MEMORY_CODE,
                        message=(
                            f"Skill {skill.id!r} condition reads "
                            f"'memory.{key}', which skills may not read. "
                            f"Skills may read {readable}."
                        ),
                        docs_url=_BUILTIN_SKILLS_DOCS_URL,
                    )
                )
    return findings


def _skill_condition_expressions(skill: Skill) -> list[str]:
    """Return condition strings authored on one skill, outside response files."""
    expressions: list[str] = []
    if skill.complete_when is not None and skill.complete_when.condition:
        expressions.append(skill.complete_when.condition)
    for trigger in skill.verbatim_triggers:
        if trigger.when_condition:
            expressions.append(trigger.when_condition)
    for gate in skill.tools:
        if gate.requires:
            expressions.append(gate.requires)
    for target in iter_resolved_activation_targets(skill):
        if target.complete_when:
            expressions.append(target.complete_when)
        for gate in target.tools:
            if gate.requires:
                expressions.append(gate.requires)
        for step in target.steps:
            complete_when = getattr(step, "complete_when", None)
            if isinstance(complete_when, str) and complete_when.strip():
                expressions.append(complete_when)
            branches = getattr(step, "next", None)
            if not isinstance(branches, list):
                continue
            for branch in branches:
                if branch.if_:
                    expressions.append(branch.if_)
    return expressions


def validate_unsupported_request_handler_override(
    project_catalog: SkillCatalog,
) -> list[ValidationFinding]:
    """Check a project override of the unsupported-request handler stays conformant.

    The engine reaches ``builtin_unsupported_request_handler`` only via the
    ``cannot_help`` tool: dispatch records the decline type as a system item and
    activates the skill's catalog entry. Engine ownership is code-owned for this
    skill id, so overrides cannot make it LLM-routable. The catalog entry is the
    contract that must hold or ``cannot_help`` misbehaves, so it is enforced at
    train time rather than failing silently mid-conversation.

    How the override phrases the decline itself is left to the builder. The
    bundled skill is trusted; only a project override is checked. A leftover
    ``request_type`` field is reported by
    :func:`validate_moved_builtin_memory_entries`.
    """
    from rasa.mantle.builtin_skills import BUILTIN_UNSUPPORTED_REQUEST_HANDLER

    skill = project_catalog.skills.get(BUILTIN_UNSUPPORTED_REQUEST_HANDLER)
    if skill is None:
        return []

    findings: list[ValidationFinding] = []
    prefix = f"Project override of {BUILTIN_UNSUPPORTED_REQUEST_HANDLER!r}: "

    # The override must have a catalog entry. cannot_help activates that entry
    # (prose id or ordered-block id); an override with no targets would pass train
    # yet fail every decline at runtime ("decline skill not available").
    if entry_target_id_for_skill(skill) is None:
        findings.append(
            ValidationFinding(
                code="mantle.validation.unsupported_request_handler.missing_entry",
                message=(
                    f"{prefix}it must define an entry target. cannot_help activates "
                    "the catalog entry for the override."
                ),
            )
        )

    # Note: we deliberately do NOT require a specific decline shape (e.g. an
    # ``utter_*`` step). A builder overriding the skill may legitimately decline
    # via a different mechanism, and "has an utter step" would neither prove the
    # skill always utters nor allow valid alternatives. The checks above are the
    # load-bearing contract; how the override phrases the decline is its own.
    return findings


def validate_internal_error_skill_override(
    project_catalog: SkillCatalog,
) -> list[ValidationFinding]:
    """Check a project override of the internal error skill stays conformant.

    The engine runs ``builtin_internal_error`` itself when a turn fails, and
    speaks what its steps say without handing the turn to the model. Two things
    must hold or the user would hear nothing, so they are enforced at train time:

    * the skill is not prose — only an ordered block speaks on its own.
    * the skill has one entry block to start.

    How the override phrases and gates its replies is left to the builder. The
    bundled skill is trusted; only a project override is checked.
    """
    from rasa.mantle.builtin_skills import BUILTIN_INTERNAL_ERROR

    skill = project_catalog.skills.get(BUILTIN_INTERNAL_ERROR)
    if skill is None:
        return []

    findings: list[ValidationFinding] = []
    prefix = f"Project override of {BUILTIN_INTERNAL_ERROR!r}: "

    if skill_has_prose(skill):
        findings.append(
            ValidationFinding(
                code="mantle.validation.internal_error_skill.prose_override",
                message=(
                    f"{prefix}it must be an ordered block, not prose. The engine "
                    "speaks the skill's steps without asking the model, so a "
                    "prose skill would say nothing."
                ),
            )
        )
    elif entry_target_id_for_skill(skill) is None:
        findings.append(
            ValidationFinding(
                code="mantle.validation.internal_error_skill.missing_entry",
                message=(
                    f"{prefix}it must define exactly one entry block. The engine "
                    "activates that block when a turn fails."
                ),
            )
        )
    return findings


def validate_button_skipped_skill_override(
    project_catalog: SkillCatalog,
) -> list[ValidationFinding]:
    """Check a project override of the skipped-button skill stays conformant.

    The engine runs ``builtin_button_skipped`` itself when a tapped button can no
    longer be applied, and speaks what its steps say without handing the turn to
    the model. Two things must hold or the engine could not run it, so they are
    errors:

    * the skill is not prose — only an ordered block speaks on its own.
    * the skill has one entry block to start.
    * the skill does not wait for an answer, with a ``collect`` or ``listen``
      step. The engine sends the question but does not wait on this skill, so
      the user's next message goes to the task they were in and the rest of the
      override never runs.

    An override with no ``utter`` step in any of its blocks is a warning, not an
    error: ignoring a double tap is a valid choice, but it leaves the user with
    no reply, which a builder is more likely to have missed than to want. A
    block that links or calls into another skill that speaks still raises the
    warning, because only the skill's own blocks are scanned.

    An override that ``call:``s or ``link:``s a block outside its own blocks is
    a warning too. The engine only runs this skill: a callee that speaks more
    than once or waits can stay running, and the user's earlier task may not
    resume.

    The bundled skill is trusted; only a project override is checked.
    """
    from rasa.mantle.builtin_skills import BUILTIN_BUTTON_SKIPPED

    skill = project_catalog.skills.get(BUILTIN_BUTTON_SKIPPED)
    if skill is None:
        return []

    prefix = f"Project override of {BUILTIN_BUTTON_SKIPPED!r}: "
    if skill_has_prose(skill):
        return [
            ValidationFinding(
                code=_BUTTON_SKIPPED_PROSE_CODE,
                message=(
                    f"{prefix}it must be an ordered block, not prose. The engine "
                    "speaks the skill's steps without asking the model, so a "
                    "prose skill would say nothing."
                ),
            )
        ]
    if entry_target_id_for_skill(skill) is None:
        return [
            ValidationFinding(
                code=_BUTTON_SKIPPED_MISSING_ENTRY_CODE,
                message=(
                    f"{prefix}it must define exactly one entry block. The engine "
                    "activates that block when a tapped button cannot be applied."
                ),
            )
        ]

    blocks = list(ordered_blocks_in_body(skill))
    steps = [step for block in blocks for step in block.steps]
    own_targets = {block.block_id for block in blocks} | {
        format_ordered_block_target_id(skill.id, block.block_id) for block in blocks
    }
    findings: list[ValidationFinding] = []
    if not any(isinstance(step, UtterStep) for step in steps):
        findings.append(
            ValidationFinding(
                code=_BUTTON_SKIPPED_NO_REPLY_CODE,
                severity="warning",
                message=(
                    f"{prefix}it has no 'utter' step, so a user who taps a button "
                    "that can no longer be applied hears nothing. Add an 'utter' "
                    "step if that is not intended."
                ),
            )
        )
    if any(_waits_for_answer(step) for step in steps):
        findings.append(
            ValidationFinding(
                code=_BUTTON_SKIPPED_WAITS_FOR_ANSWER_CODE,
                message=(
                    f"{prefix}it waits for an answer ('collect' or 'listen'). The "
                    "engine sends the question but does not wait on this skill, "
                    "so the user's next message goes to the task they were in and "
                    "the rest of this skill does not run."
                ),
            )
        )
    if any(_hands_over_outside(step, own_targets) for step in steps):
        findings.append(
            ValidationFinding(
                code=_BUTTON_SKIPPED_HANDS_OVER_CODE,
                severity="warning",
                message=(
                    f"{prefix}it calls or links another skill. The engine only "
                    "runs this skill, so the other skill can be left running and "
                    "the user's earlier task may not resume. Put those steps in "
                    "a block of this skill instead."
                ),
            )
        )
    return findings


def _hands_over_outside(step: Step, own_targets: set[str]) -> bool:
    target, _ = _link_or_call_target(step)
    return target is not None and target not in own_targets


def _waits_for_answer(step: Step) -> bool:
    return isinstance(step, CollectStep) or (
        isinstance(step, ExecuteStep) and step.execute_tool == TOOL_LISTEN
    )


def _moved_builtin_memory_entries() -> dict[str, dict[str, str]]:
    """Per bundled skill id: a skill field the engine now keeps as a system entry."""
    from rasa.mantle.builtin_skills import (
        BUILTIN_CONTINUE_INTERRUPTED,
        BUILTIN_INTERNAL_ERROR,
        BUILTIN_UNSUPPORTED_REQUEST_HANDLER,
    )

    return {
        BUILTIN_INTERNAL_ERROR: {"reason": ERROR_REASON_ENTRY},
        BUILTIN_CONTINUE_INTERRUPTED: {
            "interrupted_task_name": INTERRUPTED_SKILL_NAME_ENTRY
        },
        BUILTIN_UNSUPPORTED_REQUEST_HANDLER: {"request_type": DECLINE_TYPE_ENTRY},
    }


def validate_moved_builtin_memory_entries(
    project_catalog: SkillCatalog,
) -> list[ValidationFinding]:
    """Warn when a bundled-skill override declares a field that moved to system.

    The engine used to write ``reason``, ``interrupted_task_name`` and
    ``request_type`` into the memory of ``builtin_internal_error``,
    ``builtin_continue_interrupted`` and ``builtin_unsupported_request_handler``.
    It now writes them as read-only system entries, so an override that still
    declares the old field compiles but never gets a value. A warning is the only
    signal for that case; an override that dropped the declaration but still reads
    the old name already fails the unknown-memory-key checks.
    """
    findings: list[ValidationFinding] = []
    for skill_id, moved in _moved_builtin_memory_entries().items():
        skill = project_catalog.skills.get(skill_id)
        if skill is None:
            continue
        declared = skill.memory.definition.all_fields()
        for old_entry, new_entry in moved.items():
            if old_entry not in declared:
                continue
            findings.append(
                ValidationFinding(
                    code=_MOVED_MEMORY_ENTRY_CODE,
                    severity="warning",
                    message=(
                        f"Project override of {skill_id!r}: the {old_entry!r} "
                        "memory entry is no longer written by the engine. Remove "
                        "it from memory.yml and read "
                        f"memory.system.{new_entry} instead, in conditions and "
                        f"as {{memory.system.{new_entry}}} in responses.yml."
                    ),
                )
            )
    return findings


def validate_silence_timeout_skill_override(
    project_catalog: SkillCatalog,
) -> list[ValidationFinding]:
    """Warn when a project override of the silence skill never hangs up.

    The engine starts ``builtin_silence_timeout`` on every silence timeout and
    relies on the skill to say goodbye and run the ``hangup`` tool once
    ``memory.system.silence_count`` passes ``agent.voice.max_silence_check_ins``.
    An override with no ``execute_tool: hangup`` step keeps checking in for
    as long as the caller stays silent. That is most likely an override written
    for the old check-in-only skill, so the finding is a warning: a team that
    never wants to hang up can keep it. A prose override is skipped, because
    the model may still call the tool.
    """
    from rasa.mantle.builtin_skills import BUILTIN_SILENCE_TIMEOUT

    skill = project_catalog.skills.get(BUILTIN_SILENCE_TIMEOUT)
    if skill is None or skill_has_prose(skill):
        return []
    if any(
        isinstance(step, ExecuteStep) and step.execute_tool == TOOL_HANGUP
        for block in ordered_blocks_in_body(skill)
        for step in block.steps
    ):
        return []
    return [
        ValidationFinding(
            code=_SILENCE_TIMEOUT_WITHOUT_HANGUP_CODE,
            severity="warning",
            message=(
                f"Project override of {BUILTIN_SILENCE_TIMEOUT!r} has no "
                "'execute_tool: hangup' step, so the agent keeps checking in and "
                "never hangs up on a silent caller. Add the 'check_count', "
                "'inform_hangup', and 'hangup' steps from the bundled skill."
            ),
        )
    ]


def validate_skill_identifiers(
    project_catalog: SkillCatalog,
    *,
    bundled_default_ids: frozenset[str],
) -> list[ValidationFinding]:
    """Check project skill ids and the ``routing.is_default`` restriction.

    A project skill id may start with ``builtin_`` only when it is a bundled
    skill of that exact id. Any other ``builtin_`` id is rejected so
    analytics can exclude bundled skills by prefix. Ids that match a channel
    lifecycle message (``session_start``, ``session_end``, ``silence_timeout``)
    are rejected because ``/<skill_id>`` would never start that skill. A
    pre-3.22 ``default_*`` directory for an engine-managed skill names the
    ``builtin_`` id and ``skills/<id>/``.

    Args:
        project_catalog: Project skills only (defaults merged separately at runtime).
        bundled_default_ids: Skill ids from the already-loaded bundled default
            catalog. Callers must pass ids from
            :func:`~rasa.mantle.skills.catalog.load_builtin_skill_catalog_result`
            so validation does not re-invoke the strict runtime loader.
    """
    findings: list[ValidationFinding] = []
    for skill in project_catalog.skills.values():
        if skill.id in _RESERVED_SKILL_IDS:
            findings.append(
                ValidationFinding(
                    code="mantle.validation.skill.reserved_id",
                    message=(
                        f"A skill may not be named {skill.id!r}; "
                        f"{PROJECT_NAMESPACE!r} and {SYSTEM_NAMESPACE!r} are "
                        f"reserved memory namespaces, and {AGENT_SETTINGS_ROOT!r} "
                        "is reserved for agent settings in conditions. Rename "
                        "the skill directory or its 'id'."
                    ),
                )
            )
        if skill.id in RESERVED_SKILL_COMMAND_IDS:
            findings.append(
                ValidationFinding(
                    code="mantle.validation.skill.reserved_command_id",
                    message=(
                        f"A skill may not be named {skill.id!r}; "
                        f"/{skill.id} is an engine message, not a skill "
                        "command. Rename the skill directory."
                    ),
                )
            )
        if "." in skill.id:
            findings.append(
                ValidationFinding(
                    code="mantle.validation.skill.invalid_id",
                    message=(
                        f"Skill id {skill.id!r} must not contain a '.'; it is "
                        "used as a memory namespace prefix. Rename it."
                    ),
                )
            )
        legacy_builtin_id = _builtin_id_for_legacy_default(skill.id)
        if legacy_builtin_id is not None:
            findings.append(
                ValidationFinding(
                    code=_LEGACY_DEFAULT_SKILL_CODE,
                    message=(
                        f"Skill directory skills/{skill.id} is a pre-3.22 "
                        f"name for {legacy_builtin_id}. Move it to "
                        f"skills/{legacy_builtin_id}/. "
                        f"See {_BUILTIN_SKILLS_DOCS_URL}."
                    ),
                    docs_url=_BUILTIN_SKILLS_DOCS_URL,
                )
            )
        if skill.id in _REMOVED_BUNDLED_SKILL_REPLACEMENTS:
            findings.append(_removed_bundled_skill_finding(skill.id))
        elif (
            skill.id.startswith(_RESERVED_SKILL_ID_PREFIX)
            and skill.id not in bundled_default_ids
        ):
            findings.append(
                ValidationFinding(
                    code=_RESERVED_SKILL_ID_PREFIX_CODE,
                    message=(
                        f"Skill id {skill.id!r} starts with "
                        f"{_RESERVED_SKILL_ID_PREFIX!r}, which is reserved for "
                        "packaged built-in skills. Rename the skill directory."
                    ),
                )
            )
        if skill.is_default and skill.id not in bundled_default_ids:
            findings.append(
                ValidationFinding(
                    code="mantle.validation.skill.is_default_not_allowed",
                    message=(
                        f"Project skill {skill.id!r} sets 'routing.is_default: "
                        "true', which is reserved for bundled default skills. "
                        "Remove it."
                    ),
                )
            )
    return findings


def _removed_bundled_skill_finding(skill_id: str) -> ValidationFinding:
    """Return the error for a project skill that overrides a removed bundled skill.

    The engine never starts that skill any more, so the override would be
    silently ignored without this error.
    """
    replacement_id = _REMOVED_BUNDLED_SKILL_REPLACEMENTS[skill_id]
    return ValidationFinding(
        code=_REMOVED_BUNDLED_SKILL_CODE,
        message=(
            f"Skill {skill_id!r} is no longer a bundled skill; its job is now "
            f"part of {replacement_id!r}. Move your changes into "
            f"'{MANTLE_SKILLS_DIR}/{replacement_id}/' and delete "
            f"'{MANTLE_SKILLS_DIR}/{skill_id}/'."
        ),
    )


def _builtin_id_for_legacy_default(skill_id: str) -> str | None:
    """Return the current id when *skill_id* is its pre-3.22 ``default_`` name.

    The set is each engine-managed id with ``builtin_`` rewritten to
    ``default_``. Other ``default_`` names are user skills.
    """
    if not skill_id.startswith("default_"):
        return None
    current_id = "builtin_" + skill_id.removeprefix("default_")
    if current_id in ENGINE_MANAGED_SKILL_IDS:
        return current_id
    return None


def call_target_exists(skill_catalog: SkillCatalog, target: str) -> bool:
    """Return whether *target* resolves the same way as runtime activation."""
    if skill_catalog.resolve_activation_target(target) is not None:
        return True
    skill = skill_catalog.owning_skill_for_target_id(target)
    if skill is None or target != skill.id:
        return False
    if not skill.body:
        return True
    entry_target_id = resolve_call_activation_target_id(skill_catalog, target)
    return skill_catalog.resolve_activation_target(entry_target_id) is not None


def collect_referenced_skill_findings(
    skill_catalog: SkillCatalog,
) -> list[ValidationFinding]:
    """Return one finding per unresolved ``referenced_skills`` entry."""
    findings: list[ValidationFinding] = []
    for skill in skill_catalog.skills.values():
        for target in skill.referenced_skills:
            if call_target_exists(skill_catalog, target):
                continue
            findings.append(
                ValidationFinding(
                    code=_REFERENCED_TARGET_CODE,
                    message=(
                        f"Skill {skill.id!r} references external call/link target "
                        f"{target!r}, which does not resolve to a skill or target "
                        "in the catalog."
                    ),
                )
            )
    return findings


def collect_bare_skill_mention_findings(
    skill_catalog: SkillCatalog,
) -> list[ValidationFinding]:
    """Warn when prose names a known skill id without the ``@skill.`` prefix.

    A bare mention does not compile into ``referenced_skills``, so activating
    that skill at runtime becomes a topic-change digression (interrupt +
    resume prompt) instead of a delegated call — almost never what the
    author meant when naming the skill in prose. Warning severity: the
    project still trains, the author just gets pointed at the fix.
    """
    findings: list[ValidationFinding] = []
    for skill in skill_catalog.skills.values():
        if is_engine_managed(skill.id) or skill.is_default:
            continue
        other_ids = [
            candidate_id
            for candidate_id, candidate in skill_catalog.skills.items()
            if candidate_id != skill.id
            and not (is_engine_managed(candidate_id) or candidate.is_default)
        ]
        if not other_ids:
            continue
        # Standalone-word matches only; the dotted-path lookbehind also
        # excludes correctly written ``@skill.<id>`` tokens.
        pattern = re.compile(
            r"(?<!\w)(?<!\w\.)("
            + "|".join(re.escape(other_id) for other_id in other_ids)
            + r")(?!\w)(?!\.\w)"
        )
        seen: set[str] = set()
        prose_texts = [segment.text for segment in prose_segments_from_body(skill)]
        for text in prose_texts:
            for match in pattern.finditer(text):
                mentioned_id = match.group(1)
                if mentioned_id in seen:
                    continue
                seen.add(mentioned_id)
                findings.append(
                    ValidationFinding(
                        code=_BARE_SKILL_MENTION_CODE,
                        severity="warning",
                        message=(
                            f"Skill {skill.id!r} mentions skill "
                            f"{mentioned_id!r} in prose without the "
                            f"'@skill.' prefix. The mention does not compile "
                            f"into referenced_skills, so activating it at "
                            f"runtime interrupts {skill.id!r} instead of "
                            f"delegating to it. Write "
                            f"'@skill.{mentioned_id}' to reference it."
                        ),
                    )
                )
    return findings


def collect_hidden_prose_skill_reference_findings(
    skill_catalog: SkillCatalog,
) -> list[ValidationFinding]:
    """Return one finding per prose ``@skill`` token a skill can never start.

    Covers ``llm_invokable: false`` skills (the LLM cannot start them) and
    ``unavailable: true`` skills (off in every session).

    Deterministic ``call:`` / ``link:`` steps and ``resolve_with`` bindings
    are not collected here; those paths may still start such a skill.
    """
    findings: list[ValidationFinding] = []
    for skill, target in _prose_skill_references(skill_catalog):
        if target.unavailable:
            message = (
                f"Skill {skill.id!r} references skill {target.id!r} "
                f"(unavailable: true) via '@skill.{target.id}' in prose. "
                "That skill is off in every session, so the reference can "
                "never start it. Remove the reference or the unavailable key."
            )
        elif not target.llm_invokable:
            message = (
                f"Skill {skill.id!r} references skill {target.id!r} "
                f"(llm_invokable: false) via '@skill.{target.id}' in prose. "
                "The LLM cannot start such a skill from routing; use a "
                "deterministic call: or link: step, or bind the skill "
                "as resolve_with in agent.yml orchestrator.preconditions."
            )
        else:
            continue
        findings.append(
            ValidationFinding(code=_HIDDEN_PROSE_SKILL_REF_CODE, message=message)
        )
    return findings


def collect_conditional_prose_skill_reference_findings(
    skill_catalog: SkillCatalog,
) -> list[ValidationFinding]:
    """Return one finding per prose ``@skill`` token targeting a conditional skill.

    Where the condition holds the engine never offers the target, so a prose
    mention there is a dead reference. Only a mentioning skill with the
    identical condition is allowed, since both are then off together.
    """
    findings: list[ValidationFinding] = []
    for skill, target in _prose_skill_references(skill_catalog):
        if target.unavailable or target.unavailable_when is None:
            continue
        finding = _unavailable_callee_finding(
            skill,
            target,
            use=f"mentions '@skill.{target.id}' in prose",
            catalog=skill_catalog,
            conditional_code=_CONDITIONAL_PROSE_SKILL_REF_CODE,
        )
        if finding is not None:
            findings.append(finding)
    return findings


def _prose_skill_references(
    skill_catalog: SkillCatalog,
) -> Iterator[tuple[Skill, Skill]]:
    """Yield ``(mentioning skill, target skill)`` once per distinct prose mention."""
    for skill in skill_catalog.skills.values():
        prose_text = "\n".join(
            segment.text for segment in prose_segments_from_body(skill)
        )
        seen: set[str] = set()
        for target_id in collect_prose_skill_references(prose_text):
            if target_id in seen:
                continue
            seen.add(target_id)
            target = skill_catalog.skill_by_id(target_id)
            if target is not None:
                yield skill, target


def collect_referenced_block_findings(
    skill_catalog: SkillCatalog,
) -> list[ValidationFinding]:
    """Return one finding per unresolved ``referenced_blocks`` entry."""
    findings: list[ValidationFinding] = []
    for skill in skill_catalog.skills.values():
        local_target_ids = {
            target.target_id for target in iter_resolved_activation_targets(skill)
        }
        for target in skill.referenced_blocks:
            if target in local_target_ids:
                continue
            findings.append(
                ValidationFinding(
                    code=_REFERENCED_BLOCK_CODE,
                    message=(
                        f"Skill {skill.id!r} references ordered block target "
                        f"{target!r}, which is not a target on this skill."
                    ),
                )
            )
    return findings


def validate_referenced_skills(skill_catalog: SkillCatalog) -> None:
    """Check every compiled ``referenced_skills`` entry resolves in the catalog.

    Args:
        skill_catalog: The loaded skill catalog (project + default skills).

    Raises:
        ValidationError: When one or more parent skills reference a missing target.
    """
    findings = collect_referenced_skill_findings(skill_catalog)
    if not findings:
        return
    raise ValidationError(
        code=_REFERENCED_TARGET_CODE,
        event_info=(
            "These call:/link: targets do not resolve to a skill or target in the "
            "catalog:\n  " + "\n  ".join(finding.message for finding in findings)
        ),
    )


def _non_response_utter_message(
    step: UtterStep,
    target: ResolvedActivationTarget,
    location: str,
    name: str,
) -> str:
    """Return the validation message for an ``utter`` value that is not ``utter_*``.

    ``action_listen`` / ``listen`` and ``action_hangup`` / ``hangup`` name the
    ``execute_tool`` spelling. Every other name only states that ``utter:``
    is a response.
    """
    message = (
        f"Step {step.id!r} of target {target.target_id!r} ({location}) "
        f"references action {name!r}, which is not executable: "
        "only 'utter: utter_*' responses are allowed."
    )
    if name in {ACTION_LISTEN_NAME, TOOL_LISTEN}:
        return f"{message} To wait, use 'execute_tool: listen'."
    if name in {ACTION_HANGUP, TOOL_HANGUP}:
        return f"{message} To end the conversation, use 'execute_tool: hangup'."
    return message


def _response_findings(
    skill: Skill,
    target: ResolvedActivationTarget,
    step: Step,
    response_names: set[str],
) -> Iterable[ValidationFinding]:
    """Yield findings for the response a single step utters or asks with."""
    location = f"skill {skill.id!r}, {_resolved_target_location(target)}"
    if isinstance(step, UtterStep):
        name = step.utter
        if name.startswith(UTTER_PREFIX):
            if name not in response_names:
                yield ValidationFinding(
                    code="mantle.validation.response.missing",
                    message=(
                        f"Step {step.id!r} of target {target.target_id!r} "
                        f"({location}) "
                        f"utters {name!r}, but no such response is defined in "
                        "any responses.yml."
                    ),
                )
        else:
            yield ValidationFinding(
                code="mantle.validation.action.unknown",
                message=_non_response_utter_message(step, target, location, name),
            )
    elif isinstance(step, CollectStep) and step.utterance:
        utterance = step.utterance
        if utterance.startswith(UTTER_PREFIX) and utterance not in response_names:
            yield ValidationFinding(
                code="mantle.validation.response.missing",
                message=(
                    f"Step {step.id!r} of target {target.target_id!r} ({location}) "
                    f"asks with {utterance!r}, but no such response is defined "
                    "in any responses.yml."
                ),
            )


def _iter_tool_gates(
    skill: Skill,
) -> Iterable[tuple[GatedTool, str]]:
    """Yield unique ``(gate, location)`` pairs for skill- and target-level tools.

    Markdown compilation folds ordered-block tools into ``skill.tools``
    while leaving them on the target. Exact duplicates (same name and M4 fields)
    are skipped so validation does not double-report. Differing configs for the
    same tool name are still checked separately.

    ``llm_invokable`` is intentionally omitted from the dedupe key: compilation
    may AND-fold a skill-level ``false`` onto ``skill.tools`` while the block's
    own entry stays bare (``true``). Those are the same declaration for
    ``on_success`` / confirmation validation; the step-only warning dedupes by
    name separately.
    """
    seen: set[tuple[str, str | None, str | None, str | None, str | None]] = set()

    def _key(
        gate: GatedTool,
    ) -> tuple[str, str | None, str | None, str | None, str | None]:
        confirmation = gate.requires_confirmation
        ask = confirmation.utter_for_confirmation if confirmation is not None else None
        denial = confirmation.utter_on_user_denial if confirmation is not None else None
        return (
            gate.name,
            gate.on_success,
            gate.on_failure,
            ask,
            denial,
        )

    for gate in skill.tools:
        seen.add(_key(gate))
        yield gate, f"skill {skill.id!r} tool_constraints"
    for target in iter_resolved_activation_targets(skill):
        location = f"skill {skill.id!r}, {_resolved_target_location(target)} tools"
        for gate in target.tools:
            key = _key(gate)
            if key in seen:
                continue
            seen.add(key)
            yield gate, location


def confirmation_ask_response_names(catalog: SkillCatalog) -> frozenset[str]:
    """Return response names used as an active confirmation question.

    A denial response is included only when a gate also names it as
    ``utter_for_confirmation``. A disabled gate does not restrict its ask.
    """
    names: set[str] = set()
    for skill in catalog.skills.values():
        for gate, _location in _iter_tool_gates(skill):
            confirmation = gate.requires_confirmation
            if not is_confirmation_gate_active(confirmation) or confirmation is None:
                continue
            ask = confirmation.utter_for_confirmation
            if ask:
                names.add(ask)
    return frozenset(names)


def _gated_tool_ref_findings(
    *,
    skill: Skill,
    gate: GatedTool,
    location: str,
    responses: ResponseRegistry,
) -> list[ValidationFinding]:
    """Return findings for one tool gate's outcome and confirmation response refs."""
    findings: list[ValidationFinding] = []
    confirmation = gate.requires_confirmation
    confirmation_refs: list[tuple[str, str | None]] = []
    if confirmation is not None:
        confirmation_refs = [
            (UTTER_FOR_CONFIRMATION_FIELD, confirmation.utter_for_confirmation),
            (UTTER_ON_USER_DENIAL_FIELD, confirmation.utter_on_user_denial),
        ]
    for field_name, response_name in (
        *confirmation_refs,
        (ON_SUCCESS_FIELD, gate.on_success),
        (ON_FAILURE_FIELD, gate.on_failure),
    ):
        if response_name is None:
            continue
        if field_name in REQUIRES_CONFIRMATION_FIELDS:
            unknown_code = _UNKNOWN_REQUIRES_CONFIRMATION_RESPONSE_CODE
            field_path = f"{REQUIRES_CONFIRMATION_FIELD}.{field_name}"
        else:
            unknown_code = _UNKNOWN_ON_SUCCESS_OR_FAILURE_CODE
            field_path = field_name
        findings.extend(
            _response_ref_findings(
                response_name=response_name,
                responses=responses,
                unknown_code=unknown_code,
                unknown_message=(
                    f"Skill {skill.id!r} tool constraint {gate.name!r} "
                    f"({location}) sets {field_path}={response_name!r}, but no "
                    "such response is defined in any responses.yml."
                ),
                empty_message=(
                    f"Skill {skill.id!r} tool constraint {gate.name!r} "
                    f"({location}) sets {field_path}={response_name!r}, but that "
                    "response has an empty body in responses.yml; provide "
                    "non-whitespace text or a custom object."
                ),
            )
        )
    return findings


def _response_ref_findings(
    *,
    response_name: str,
    responses: ResponseRegistry,
    unknown_code: str,
    unknown_message: str,
    empty_message: str,
) -> list[ValidationFinding]:
    """Return unknown-name or empty-body findings for one response reference."""
    if response_name not in responses.responses:
        return [
            ValidationFinding(code=unknown_code, message=unknown_message),
        ]
    registered = responses.responses[response_name]
    findings: list[ValidationFinding] = []
    for index, variant in enumerate(registered.variants):
        if has_deliverable_body(variant.text, variant.custom):
            continue
        suffix = f" (variant {index})" if len(registered.variants) > 1 else ""
        findings.append(
            ValidationFinding(
                code=_EMPTY_RESPONSE_BODY_CODE,
                message=f"{empty_message}{suffix}",
            )
        )
    return findings


def _next_targets(step: Step) -> list[str]:
    """Return the step-id targets of a step's ``next`` (plain or branched)."""
    next_value = getattr(step, "next", None)
    if next_value is None:
        return []
    if isinstance(next_value, str):
        return [next_value]
    # A list of NextBranch objects (conditional routing).
    return [branch.then for branch in next_value]


def _link_or_call_target(step: Step) -> tuple[str | None, str]:
    """Return ``(target, keyword)`` for a link/call step, else ``(None, "")``."""
    if isinstance(step, LinkStep):
        return step.link, "link"
    if isinstance(step, CallStep):
        return step.call, "call"
    return None, ""


def _resolved_target_location(target: ResolvedActivationTarget) -> str:
    """Return a human-readable source location for a resolved target."""
    return target.file_path or f"target {target.target_id!r}"


def validate_precondition_bindings(
    project_catalog: SkillCatalog,
    merged_catalog: SkillCatalog,
    agent_spec: AgentSpec,
) -> list[ValidationFinding]:
    """Validate ``precondition`` skills against ``agent.yml`` bindings."""
    findings: list[ValidationFinding] = []
    bindings = agent_spec.preconditions
    for skill in project_catalog.skills.values():
        if skill.precondition is None:
            continue
        findings.extend(
            _findings_for_precondition_skill(
                skill, skill.precondition, bindings, merged_catalog
            )
        )
    return findings


def _findings_for_precondition_skill(
    skill: Skill,
    precondition: str,
    bindings: Mapping[str, PreconditionBinding],
    merged_catalog: SkillCatalog,
) -> list[ValidationFinding]:
    """Return binding, resolver, and cycle findings for one preconditioned skill."""
    findings: list[ValidationFinding] = []
    binding = bindings.get(precondition)
    if binding is None:
        return [
            ValidationFinding(
                code=_MISSING_PRECONDITION_BINDING_CODE,
                message=(
                    f"Skill {skill.id!r} declares precondition "
                    f"{precondition!r}, but agent.yml has no "
                    "matching entry under 'orchestrator.preconditions'."
                ),
            )
        ]

    try:
        validate_condition_syntax(binding.satisfied_when)
    except ConditionEvaluationError as exc:
        findings.append(
            ValidationFinding(
                code=_INVALID_PRECONDITION_SYNTAX_CODE,
                message=(
                    f"Precondition {precondition!r} for skill "
                    f"{skill.id!r} has invalid satisfied_when "
                    f"{binding.satisfied_when!r}: {exc}"
                ),
            )
        )

    if binding.resolve_with == skill.id:
        findings.append(
            ValidationFinding(
                code=_SELF_RESOLVE_PRECONDITION_CODE,
                message=(
                    f"Skill {skill.id!r} cannot use itself as "
                    f"resolve_with for precondition {precondition!r}."
                ),
            )
        )
        return findings

    resolver = merged_catalog.skill_by_id(binding.resolve_with)
    if resolver is None:
        findings.append(
            ValidationFinding(
                code=_UNKNOWN_PRECONDITION_RESOLVER_CODE,
                message=(
                    f"Precondition {precondition!r} for skill "
                    f"{skill.id!r} references unknown resolver skill "
                    f"{binding.resolve_with!r}."
                ),
            )
        )
        return findings

    if resolver.precondition is not None:
        findings.append(
            ValidationFinding(
                code=_NESTED_PRECONDITION_RESOLVER_CODE,
                message=(
                    f"Resolver skill {binding.resolve_with!r} for "
                    f"precondition {precondition!r} must not declare "
                    f"its own precondition ({resolver.precondition!r}). "
                    "Remove preconditions from the resolver skill."
                ),
            )
        )

    conditional_finding = _unavailable_callee_finding(
        skill,
        resolver,
        use=f"precondition {precondition!r} uses resolve_with: {resolver.id}",
        catalog=merged_catalog,
    )
    if conditional_finding is not None:
        findings.append(conditional_finding)

    visited = {skill.id}
    current_id = binding.resolve_with
    while True:
        if current_id in visited:
            findings.append(
                ValidationFinding(
                    code=_PRECONDITION_CYCLE_CODE,
                    message=(
                        f"Precondition bindings form a cycle involving "
                        f"skill {skill.id!r} and resolver "
                        f"{binding.resolve_with!r}."
                    ),
                )
            )
            break
        visited.add(current_id)
        next_skill = merged_catalog.skill_by_id(current_id)
        if next_skill is None or next_skill.precondition is None:
            break
        next_binding = bindings.get(next_skill.precondition)
        if next_binding is None:
            break
        current_id = next_binding.resolve_with

    return findings
