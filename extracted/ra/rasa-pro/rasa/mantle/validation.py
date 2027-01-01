"""Project-level validation for agent projects.

Analogous to the v1 :class:`rasa.validator.Validator`: runs authoring checks
against a project *before* it is packaged (``rasa train`` packages an agent
project as a snapshot — there is no graph-training step), so misconfigurations
fail loudly at train time rather than mid-conversation.

Design (mirrors the v1 validator):

- Each check *returns* a list of
  :class:`~rasa.mantle.validation_finding.ValidationFinding` objects rather than
  raising, so every problem is collected and reported — not just the first.
  The checks themselves live next to the code they validate
  (:mod:`rasa.mantle.skills.validation`, :mod:`rasa.mantle.memory.validation`,
  :mod:`rasa.mantle.tools.validation`); this module aggregates them.
- :func:`collect_project_findings` runs all checks and returns the aggregate;
  :func:`validate_project` logs each finding (its ``code`` as the structlog event
  key) and, if any were found, raises a single terminal
  :class:`~rasa.exceptions.ValidationError` with ``code=`` so the failure is
  loggable and testable without string matching.

Checks operate on the project's own skills (``project_catalog``); cross-target
references (``link``/``call``) and memory readability for prose ``if:``,
``@memory``, and ``execute_tool`` ``session.*`` params resolve against the
merged catalog so a project skill may target a bundled default skill or its
public memory.
"""

from __future__ import annotations

from pathlib import Path
from typing import Mapping

import structlog

from rasa.exceptions import ValidationError
from rasa.mantle.config.agent_spec import agent_spec_from_config
from rasa.mantle.config.builtin_tool_constraints import cancel_skill_confirmation
from rasa.mantle.config.validation import validate_agent, validate_integrations
from rasa.mantle.content.responses import ResponseRegistry
from rasa.mantle.content.validation import (
    load_project_responses_for_validation,
    validate_builtin_response_keys,
    validate_parsed_response_files,
    validate_unique_response_names,
)
from rasa.mantle.hooks.validation import validate_hooks
from rasa.mantle.memory.schema import ProjectMemorySchema
from rasa.mantle.memory.validation import (
    validate_categorical_enum_values,
    validate_default_skill_collect_initial_values,
    validate_initial_values_fit_declared_types,
    validate_memory_declarations,
    validate_memory_field_types,
    validate_mutable_writable_by_declarations,
    validate_project_memory_not_llm_writable,
    validate_project_memory_visibility,
    validate_project_seed_and_initial_value_exclusive,
    validate_set_memory_steps_respect_writable_by,
    validate_set_memory_values_fit_declared_types,
    validate_settable_field_descriptions,
    validate_skill_memory_not_seedable,
)
from rasa.mantle.skills.availability_validation import validate_unavailable_conditions
from rasa.mantle.skills.catalog import (
    SkillCatalog,
    load_builtin_skill_catalog_result,
    load_skill_catalog_result,
    project_supplies_builtin_skills,
)
from rasa.mantle.skills.conditions import is_confirmation_gate_active
from rasa.mantle.skills.validation import (
    collect_bare_skill_mention_findings,
    collect_bundled_default_skill_authoring_findings,
    collect_conditional_prose_skill_reference_findings,
    collect_hidden_prose_skill_reference_findings,
    collect_import_tools_findings,
    collect_incomplete_memory_reference_findings,
    collect_incomplete_prose_at_token_findings,
    collect_referenced_block_findings,
    collect_referenced_skill_findings,
    collect_session_reference_in_instruction_findings,
    validate_builtin_skills,
    validate_builtin_skills_not_disabled,
    validate_button_skipped_skill_override,
    validate_cancel_skill_confirmation_refs,
    validate_continue_interrupted_contract,
    validate_default_skill_links_and_calls,
    validate_execute_step_parameters,
    validate_internal_error_skill_override,
    validate_links_and_calls,
    validate_llm_invokable_tools_have_execute_steps,
    validate_moved_builtin_memory_entries,
    validate_ordered_block_structure,
    validate_precondition_bindings,
    validate_private_system_memory_conditions,
    validate_prose_instruction_scopes,
    validate_prose_memory_references,
    validate_responses_and_actions,
    validate_silence_timeout_skill_override,
    validate_skill_descriptions,
    validate_skill_identifiers,
    validate_skill_loading,
    validate_structured_condition_expressions,
    validate_target_transitions,
    validate_tool_and_verbatim_refs,
    validate_unsupported_request_handler_override,
)
from rasa.mantle.snapshot_lib import (
    evict_snapshot_lib_modules,
    isolated_project_imports,
)
from rasa.mantle.tools.loader import scoped_tool_modules
from rasa.mantle.tools.validation.cross_skill_imports import (
    validate_cross_skill_imports,
)
from rasa.mantle.tools.validation.files import load_validation_tool_funcs
from rasa.mantle.tools.validation.memory_bypass import validate_tool_memory_bypass
from rasa.mantle.tools.validation.memory_writes import (
    validate_memory_validation_tools,
    validate_tool_memory_writes,
)
from rasa.mantle.tools.validation.references import (
    validate_button_source_tools,
    validate_execute_step_literal_arguments,
    validate_mcp_from_memory_fields,
    validate_tool_parameter_schemas,
    validate_tool_references,
)
from rasa.mantle.tools.validation.tool_definitions import (
    validate_tool_definition_locations,
)
from rasa.mantle.validation_finding import ValidationFinding
from rasa.shared.project_structure import MANTLE_AGENT_FILE
from rasa.shared.utils.yaml import read_yaml_file

structlogger = structlog.get_logger()

_PROJECT_MEMORY_FILE = "memory.yml"
_PROJECT_INVALID_CODE = "mantle.validate_project.project_validation_error"
_PROJECT_MEMORY_INVALID_CODE = "mantle.validation.memory.project_invalid"


def validate_project(project_root: Path) -> None:
    """Validate an agent project directory before packaging.

    Runs every authoring check, logs each finding at its severity level, and
    raises once if any ``error``-severity findings were found (``warning`` and
    ``info`` findings are logged without raising). Called from the ``rasa train``
    v2 packaging path and from ``rasa data validate``.

    Args:
        project_root: Directory containing the project's ``skills/`` tree,
            ``integrations.yml``, and (optionally) a top-level ``memory.yml`` /
            ``responses.yml``.

    Raises:
        rasa.exceptions.ValidationError: When one or more ``error``-severity
            authoring problems are found. The message lists every error; each
            finding is also logged with its own ``code`` as the structlog event
            key.
    """
    findings = collect_project_findings(Path(project_root))
    errors, warnings, infos = _partition_findings(findings)
    for finding in infos:
        structlogger.info(
            finding.code,
            event_info=finding.message,
            docs_url=finding.docs_url,
        )
    for finding in warnings:
        structlogger.warning(
            finding.code,
            event_info=finding.message,
            docs_url=finding.docs_url,
        )
    if not errors:
        return

    for finding in errors:
        structlogger.error(
            finding.code,
            event_info=finding.message,
            docs_url=finding.docs_url,
        )

    raise ValidationError(
        code=_PROJECT_INVALID_CODE,
        event_info=_format_summary(errors),
        finding_count=len(errors),
    )


def collect_project_findings(project_root: Path) -> list[ValidationFinding]:
    """Run all authoring checks and return the aggregated findings.

    Separated from :func:`validate_project` so tests can assert on the returned
    findings' codes directly, without capturing logs or catching the exception.

    Args:
        project_root: The project directory to validate.

    Returns:
        Every :class:`~rasa.mantle.validation_finding.ValidationFinding` found,
        across all check categories. Empty when the project is valid.
    """
    project_root = Path(project_root)
    # Tool validation imports project ``lib/`` packages; drop any cached from a
    # prior project validated in this process (same as runtime tool loads).
    evict_snapshot_lib_modules()
    # Tool and hook checks import project modules, e.g. a skill's tools.py
    # another tool file imports. Forgetting them afterwards keeps the next
    # project, or the next edit of this one, from being judged on stale code.
    # The tool loader evicts by counting loads, so keep validation's loads out
    # of that count: a model this process serves must keep its tool modules.
    with isolated_project_imports(project_root), scoped_tool_modules():
        return _collect_project_findings(project_root)


def _collect_project_findings(project_root: Path) -> list[ValidationFinding]:
    """Run all authoring checks of *project_root*; see `collect_project_findings`."""
    # Each skills tree is parsed exactly once; the merged catalog is built in
    # memory (project skills override defaults on duplicate id, as at runtime).
    # A project that has every packaged built-in does not merge the package:
    # skills/<id>/ is the built-in catalog. Projects missing a copy still
    # merge, so the other checks can resolve built-in references, and the
    # missing-skill finding is what fails training. Agent load keeps the same
    # merge for an archive trained before those directories existed.
    default_result = load_builtin_skill_catalog_result()
    if project_supplies_builtin_skills(project_root):
        project_result = load_skill_catalog_result(project_root)
        project_catalog = project_result.catalog
        merged_catalog = project_catalog
    else:
        project_result = load_skill_catalog_result(
            project_root,
            inherit_flags_from=default_result.catalog.skills,
        )
        project_catalog = project_result.catalog
        merged_catalog = SkillCatalog(
            skills={**default_result.catalog.skills, **project_catalog.skills}
        )
    try:
        project_memory = _load_project_memory(project_root)
    except ValueError as exc:
        # Every later check reads project memory, so one clear finding beats a
        # cascade of "undeclared field" noise from an empty fallback schema.
        return [
            ValidationFinding(
                code=_PROJECT_MEMORY_INVALID_CODE,
                message=f"Project {_PROJECT_MEMORY_FILE} is invalid: {exc}",
            )
        ]
    project_catalog = project_catalog.with_project_memory(project_memory)
    merged_catalog = merged_catalog.with_project_memory(project_memory)
    response_registry, response_parse_findings, per_file_responses = (
        load_project_responses_for_validation(project_root)
    )
    response_names = set(response_registry.responses)

    findings: list[ValidationFinding] = []
    findings.extend(response_parse_findings)
    findings.extend(validate_unique_response_names(project_root))
    findings.extend(validate_builtin_response_keys(project_root, project_catalog))
    findings.extend(validate_skill_loading(project_result))
    findings.extend(validate_memory_declarations(project_catalog, project_memory))
    findings.extend(
        validate_project_memory_not_llm_writable(project_catalog, project_memory)
    )
    findings.extend(validate_project_memory_visibility(project_memory))
    findings.extend(
        validate_mutable_writable_by_declarations(
            project_catalog,
            project_memory,
            writer_skill_catalog=merged_catalog,
        )
    )
    findings.extend(
        validate_set_memory_steps_respect_writable_by(project_catalog, project_memory)
    )
    findings.extend(
        validate_set_memory_values_fit_declared_types(project_catalog, project_memory)
    )
    findings.extend(validate_skill_memory_not_seedable(project_catalog))
    findings.extend(validate_project_seed_and_initial_value_exclusive(project_memory))
    findings.extend(validate_memory_field_types(project_catalog, project_memory))
    findings.extend(validate_categorical_enum_values(project_catalog, project_memory))
    findings.extend(
        validate_initial_values_fit_declared_types(project_catalog, project_memory)
    )
    findings.extend(validate_unavailable_conditions(project_catalog, project_memory))
    findings.extend(
        validate_settable_field_descriptions(
            merged_catalog, project_memory, require_on=project_catalog
        )
    )
    findings.extend(validate_default_skill_collect_initial_values(merged_catalog))
    findings.extend(validate_target_transitions(project_catalog))
    findings.extend(validate_links_and_calls(project_catalog, merged_catalog))
    findings.extend(
        validate_default_skill_links_and_calls(
            default_result.catalog, project_catalog, merged_catalog
        )
    )
    findings.extend(validate_responses_and_actions(project_catalog, response_names))
    findings.extend(validate_tool_and_verbatim_refs(project_catalog, response_registry))
    findings.extend(validate_llm_invokable_tools_have_execute_steps(project_catalog))
    findings.extend(
        _cancel_skill_confirmation_findings(project_root, response_registry)
    )
    findings.extend(
        validate_parsed_response_files(
            per_file_responses,
            catalog=merged_catalog,
            project_memory=project_memory,
            # Skill-gate ask names come from the catalog. Cancel is a built-in,
            # so its ask name is passed in here and unioned with those.
            confirmation_response_names=_cancel_confirmation_ask_names(project_root),
        )
    )
    tool_funcs = load_validation_tool_funcs(merged_catalog, project_root)
    findings.extend(
        validate_button_source_tools(
            merged_catalog,
            per_file_responses,
            project_root,
            project_skill_ids=frozenset(project_catalog.skills),
            tool_funcs=tool_funcs,
        )
    )
    findings.extend(validate_tool_references(project_catalog, project_root))
    findings.extend(validate_cross_skill_imports(project_catalog, project_root))
    findings.extend(validate_tool_definition_locations(project_root))
    findings.extend(
        validate_tool_parameter_schemas(
            merged_catalog, project_root, response_registry, tool_funcs=tool_funcs
        )
    )
    findings.extend(
        validate_execute_step_literal_arguments(
            merged_catalog, project_root, tool_funcs=tool_funcs
        )
    )
    findings.extend(
        validate_tool_memory_writes(project_catalog, project_root, project_memory)
    )
    findings.extend(validate_tool_memory_bypass(project_catalog, project_root))
    findings.extend(
        validate_memory_validation_tools(project_catalog, project_root, project_memory)
    )
    findings.extend(validate_hooks(project_root))
    findings.extend(validate_integrations(project_root))
    findings.extend(validate_agent(project_root))
    findings.extend(
        _precondition_binding_findings(project_root, project_catalog, merged_catalog)
    )
    findings.extend(validate_builtin_skills(default_result, project_root=project_root))
    findings.extend(
        collect_bundled_default_skill_authoring_findings(default_result.catalog)
    )
    findings.extend(validate_builtin_skills_not_disabled(project_catalog))
    findings.extend(validate_continue_interrupted_contract(project_catalog))
    findings.extend(validate_private_system_memory_conditions(project_catalog))
    findings.extend(validate_unsupported_request_handler_override(project_catalog))
    findings.extend(validate_internal_error_skill_override(project_catalog))
    findings.extend(validate_button_skipped_skill_override(project_catalog))
    findings.extend(validate_moved_builtin_memory_entries(project_catalog))
    findings.extend(validate_silence_timeout_skill_override(project_catalog))
    findings.extend(
        validate_skill_identifiers(
            project_catalog,
            bundled_default_ids=frozenset(default_result.catalog.skills),
        )
    )
    findings.extend(validate_skill_descriptions(project_catalog))
    findings.extend(validate_ordered_block_structure(project_catalog))
    findings.extend(collect_referenced_skill_findings(merged_catalog))
    findings.extend(collect_hidden_prose_skill_reference_findings(merged_catalog))
    findings.extend(collect_conditional_prose_skill_reference_findings(merged_catalog))
    findings.extend(collect_bare_skill_mention_findings(merged_catalog))
    findings.extend(collect_referenced_block_findings(merged_catalog))
    findings.extend(collect_import_tools_findings(project_catalog, project_root))
    findings.extend(
        validate_mcp_from_memory_fields(merged_catalog, project_memory, project_root)
    )
    # Readable-set checks use *merged_catalog* so project prose/params may
    # reference bundled default skills' public memory (same set as runtime).
    findings.extend(validate_prose_instruction_scopes(merged_catalog, project_memory))
    findings.extend(
        validate_structured_condition_expressions(merged_catalog, project_memory)
    )
    findings.extend(validate_prose_memory_references(merged_catalog, project_memory))
    findings.extend(collect_incomplete_memory_reference_findings(project_catalog))
    findings.extend(collect_incomplete_prose_at_token_findings(project_catalog))
    findings.extend(collect_session_reference_in_instruction_findings(project_catalog))
    findings.extend(validate_execute_step_parameters(merged_catalog, project_memory))
    return findings


# ---------------------------------------------------------------------------
# Loading helpers
# ---------------------------------------------------------------------------


def _cancel_confirmation_ask_names(project_root: Path) -> frozenset[str]:
    """Return cancel's ask name when that gate is active and names one.

    A denial response is not included. The ask is a confirmation question
    only while the gate is enabled.
    """
    agent_path = project_root / MANTLE_AGENT_FILE
    if not agent_path.is_file():
        return frozenset()
    raw_agent = read_yaml_file(str(agent_path), expand_env_vars=False)
    if not isinstance(raw_agent, Mapping):
        return frozenset()
    try:
        agent_spec = agent_spec_from_config(raw_agent)
    except ValidationError:
        return frozenset()
    confirmation = cancel_skill_confirmation(agent_spec.orchestrator.tool_constraints)
    if not is_confirmation_gate_active(confirmation) or confirmation is None:
        return frozenset()
    ask = confirmation.utter_for_confirmation
    if not ask:
        return frozenset()
    return frozenset({ask})


def _cancel_skill_confirmation_findings(
    project_root: Path,
    response_registry: ResponseRegistry,
) -> list[ValidationFinding]:
    """Return cancel confirmation findings when ``agent.yml`` parses as a spec.

    Identity and shape errors are already reported by :func:`validate_agent`.
    A second parse that fails is skipped so those findings are not duplicated.
    """
    agent_path = project_root / MANTLE_AGENT_FILE
    if not agent_path.is_file():
        return []
    raw_agent = read_yaml_file(str(agent_path), expand_env_vars=False)
    if not isinstance(raw_agent, Mapping):
        return []
    try:
        agent_spec = agent_spec_from_config(raw_agent)
    except ValidationError:
        return []
    confirmation = cancel_skill_confirmation(agent_spec.orchestrator.tool_constraints)
    return validate_cancel_skill_confirmation_refs(confirmation, response_registry)


def _precondition_binding_findings(
    project_root: Path,
    project_catalog: SkillCatalog,
    merged_catalog: SkillCatalog,
) -> list[ValidationFinding]:
    """Return precondition-binding findings when ``agent.yml`` parses as a spec.

    Identity and shape errors are already reported by :func:`validate_agent`.
    A second parse that fails is skipped so those findings are not duplicated.
    """
    agent_path = project_root / MANTLE_AGENT_FILE
    if not agent_path.is_file():
        return []
    raw_agent = read_yaml_file(str(agent_path), expand_env_vars=False)
    if not isinstance(raw_agent, Mapping):
        return []
    try:
        agent_spec = agent_spec_from_config(raw_agent)
    except ValidationError:
        return []
    return validate_precondition_bindings(
        project_catalog,
        merged_catalog,
        agent_spec,
    )


def _load_project_memory(project_root: Path) -> ProjectMemorySchema:
    """Load the project ``memory.yml``, or an empty schema when absent."""
    memory_path = project_root / _PROJECT_MEMORY_FILE
    if memory_path.is_file():
        return ProjectMemorySchema.from_yaml(memory_path)
    return ProjectMemorySchema()


def _partition_findings(
    findings: list[ValidationFinding],
) -> tuple[list[ValidationFinding], list[ValidationFinding], list[ValidationFinding]]:
    """Split findings into blocking errors, warnings, and informational notices."""
    errors = [finding for finding in findings if finding.severity == "error"]
    warnings = [finding for finding in findings if finding.severity == "warning"]
    infos = [finding for finding in findings if finding.severity == "info"]
    return errors, warnings, infos


def _format_summary(findings: list[ValidationFinding]) -> str:
    """Return a multi-line summary listing every finding for the terminal error."""
    lines = [f"Project validation found {len(findings)} problem(s):"]
    lines.extend(f"  - [{finding.code}] {finding.message}" for finding in findings)
    return "\n".join(lines)
