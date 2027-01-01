"""Custom and MCP tool schemas.

Built-in schemas live on each tool definition under
``orchestration.tool_calls.builtin``. This module owns builder-defined
``@tool`` schemas, MCP schema lookup, and the gates that decide which of
those tools a turn can see.
"""

from __future__ import annotations

import functools
import inspect
from typing import (
    TYPE_CHECKING,
    AbstractSet,
    Any,
    Callable,
    Dict,
    Iterable,
    List,
    Mapping,
    Optional,
)

from rasa.agents.schemas.agent_tool_schema import AgentToolSchema
from rasa.mantle.constants import TOOL_TYPE_CACHE_SIZE
from rasa.mantle.content.response_references import button_source_names_for_skill
from rasa.mantle.llm.tool_emit import emit_litellm_tools
from rasa.mantle.llm.tool_parameter_descriptions import (
    annotated_description,
    docstring_parameter_descriptions,
)
from rasa.mantle.llm.tool_parameter_resolution import resolve_parameter_annotations
from rasa.mantle.llm.tool_parameter_schema import annotation_to_json_schema
from rasa.mantle.memory.validation_tools import is_memory_validation_tool
from rasa.mantle.skills.catalog import (
    SkillCatalog,
    iter_resolved_activation_targets,
)
from rasa.mantle.skills.conditions import GatedTool, evaluate_expression
from rasa.mantle.skills.skill import Skill
from rasa.mantle.tools.constants import SCHEMA_EXCLUDED_TOOL_PARAMETERS

if TYPE_CHECKING:
    from rasa.mantle.agent_archive.bootstrap import AgentBootstrap
    from rasa.mantle.content.responses import ResponseRegistry
    from rasa.mantle.tools.mcp_runtime import MCPRuntime


# ---------------------------------------------------------------------------
# Custom tool schema helpers
# ---------------------------------------------------------------------------


def agent_tool_schema_from_custom_tool(name: str, func: Callable) -> AgentToolSchema:
    """Return the canonical schema for a user-defined ``@tool`` function.

    A tool's signature does not change while the process runs, but its schema is
    asked for on every LLM call and tool call. The schema is built once and each
    caller gets a copy, because schema validation and callers edit it in place.
    An unhashable callable cannot be a cache key, so it is built on every call.
    """
    try:
        hash(func)
    except TypeError:
        return _build_custom_tool_schema(name, func)
    return _cached_tool_schema(name, func).model_copy(deep=True)


def _build_custom_tool_schema(name: str, func: Callable) -> AgentToolSchema:
    sig = inspect.signature(func)
    type_hints = resolve_parameter_annotations(func).resolved
    docstring_descriptions = docstring_parameter_descriptions(func)
    properties: Dict[str, Any] = {}
    required: List[str] = []
    for param_name, param in sig.parameters.items():
        if param_name in SCHEMA_EXCLUDED_TOOL_PARAMETERS:
            continue
        annotation = type_hints.get(param_name, param.annotation)
        schema = annotation_to_json_schema(
            annotation, allow_null=param.default is inspect.Parameter.empty
        )
        description = annotated_description(annotation) or docstring_descriptions.get(
            param_name
        )
        if description:
            schema = {**schema, "description": description}
        properties[param_name] = schema
        if param.default is inspect.Parameter.empty:
            required.append(param_name)

    parameters: Dict[str, Any] = {
        "type": "object",
        "properties": properties,
        "required": required,
        "additionalProperties": False,
    }
    AgentToolSchema._validate_and_fix_parameters(parameters)
    description = getattr(func, "_tool_description", None) or name
    return AgentToolSchema(
        name=name,
        description=description,
        parameters=parameters,
        strict=False,
    )


# Holds up to TOOL_TYPE_CACHE_SIZE tool functions for the life of the process.
_cached_tool_schema = functools.lru_cache(maxsize=TOOL_TYPE_CACHE_SIZE)(
    _build_custom_tool_schema
)

CustomToolSchemaBuilder = Callable[[str, Callable[..., Any]], AgentToolSchema]
"""Builds the schema of a local tool from its registered name and function."""


def custom_tool_schema_builder() -> CustomToolSchemaBuilder:
    """Return a builder that builds each tool name and function pair once.

    The schema depends only on the function (signature, type hints, the
    ``@tool`` description) and the name. Each loaded model owns one builder
    (:attr:`AgentBootstrap.custom_tool_schema`), so the cache and the tool
    functions it holds are dropped with the model. A reloaded model gets a new
    builder and new function objects.

    The cached object never leaves this module: callers emit it with
    :func:`emit_litellm_tools`, which dumps it into new dicts. An unhashable
    callable is built on every call.
    """
    # Bypass the process-wide cache so that the model's tool functions are
    # released together with the model.
    build_once = functools.cache(_build_custom_tool_schema)

    def custom_tool_schema(name: str, func: Callable[..., Any]) -> AgentToolSchema:
        try:
            hash(func)
        except TypeError:
            return _build_custom_tool_schema(name, func)
        return build_once(name, func)

    return custom_tool_schema


def resolve_builder_tool_schema(
    *,
    skill_id: str,
    tool_name: str,
    tool_func: Optional[Callable[..., Any]],
    mcp_runtime: Optional["MCPRuntime"] = None,
) -> Optional[AgentToolSchema]:
    """Return the schema offered for a local or imported MCP tool."""
    if mcp_runtime is not None:
        mcp_schema = mcp_runtime.mcp_tool_schemas.get(skill_id, {}).get(tool_name)
        if isinstance(mcp_schema, AgentToolSchema):
            return mcp_schema
    if tool_func is None:
        return None
    return agent_tool_schema_from_custom_tool(tool_name, tool_func)


def build_custom_tool_schemas(
    declared_names: List[str],
    target_tool_funcs: Mapping[str, Callable],
    mcp_schemas: Optional[Mapping[str, AgentToolSchema]] = None,
    custom_tool_schema: CustomToolSchemaBuilder = agent_tool_schema_from_custom_tool,
) -> List[Dict[str, Any]]:
    """Build OpenAI schemas for an activation target's builder-defined tools.

    Only tools whose names appear in *declared_names* **and** have a matching
    callable in *target_tool_funcs* or a listed MCP schema in *mcp_schemas* are
    included. ``context`` is excluded because the runtime injects that
    :class:`~rasa.mantle.tools.decorator.ToolContext`. ``tracker_handle`` is
    excluded from the schema as well and is not injected.

    Args:
        declared_names: Tool names available to the active target.
        target_tool_funcs: Mapping of ``{tool_name: func}`` for the active target.
            The parameter retains its compatibility name until the remaining
            target API is removed.
        mcp_schemas: Listed MCP schemas keyed by bare tool name.
        custom_tool_schema: Builds the schema of a local tool. The loaded
            model passes its caching builder; the default builds every time.

    Returns:
        A list of OpenAI-format tool schema dicts for the matching tools.
    """
    remote_schemas = mcp_schemas or {}
    schemas: List[AgentToolSchema] = []
    for name in declared_names:
        remote = remote_schemas.get(name)
        if remote is not None:
            schemas.append(remote)
            continue
        func = target_tool_funcs.get(name)
        if func is None:
            continue
        schemas.append(custom_tool_schema(name, func))
    return emit_litellm_tools(schemas)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Tool schemas (SkillCatalog-aware with GatedTool gating)
# ---------------------------------------------------------------------------


def tools_for_skill(
    skill_id: str,
    bootstrap: "AgentBootstrap",
    mcp_runtime: Optional["MCPRuntime"] = None,
) -> list[AgentToolSchema]:
    """Return the ungated local + MCP inventory for *skill_id*.

    Memory validation tools and response ``buttons.source`` tools are omitted (the
    engine invokes them; the LLM never calls them). Framework tools and
    ``tool_constraints`` gates are not applied.
    """
    schemas: list[AgentToolSchema] = []
    hidden_tool_names = button_source_names_for_skill(
        bootstrap.skill_catalog,
        bootstrap.response_registry,
        skill_id,
    )
    for name, func in bootstrap.tool_funcs.get(skill_id, {}).items():
        if is_memory_validation_tool(name) or name in hidden_tool_names:
            continue
        schemas.append(agent_tool_schema_from_custom_tool(name, func))
    if mcp_runtime is not None:
        schemas.extend(
            schema
            for name, schema in mcp_runtime.mcp_tool_schemas.get(skill_id, {}).items()
            if name not in hidden_tool_names
        )
    return schemas


def all_available_tools(
    bootstrap: "AgentBootstrap",
    mcp_runtime: Optional["MCPRuntime"] = None,
) -> list[AgentToolSchema]:
    """Return ungated local + MCP schemas across every skill."""
    skill_ids = set(bootstrap.tool_funcs) | set(bootstrap.mcp_tool_allowlist)
    if mcp_runtime is not None:
        skill_ids |= set(mcp_runtime.mcp_tool_schemas)
    schemas: list[AgentToolSchema] = []
    for skill_id in sorted(skill_ids):
        schemas.extend(tools_for_skill(skill_id, bootstrap, mcp_runtime))
    return schemas


def _has_requires_gate(gate: Optional[GatedTool]) -> bool:
    """Return ``True`` when *gate* carries a ``requires`` expression."""
    return gate is not None and gate.requires is not None


def _gated_tool_is_active(tool: GatedTool, memory_values: Mapping[str, Any]) -> bool:
    """Return ``True`` when *tool* should be included in the LLM tool list.

    A tool without a ``requires`` expression is always active.  A tool with
    ``requires`` is active only when the expression evaluates to a truthy value.

    Evaluation errors are treated as *inactive* (fail closed) so that a broken
    gate expression hides the tool rather than offering it to the LLM and then
    blocking it at dispatch — which would waste turns in a stuck loop.  This
    mirrors the behaviour of :meth:`SkillExecutor._is_tool_gate_open`.
    """
    if tool.requires is None:
        return True
    try:
        return bool(evaluate_expression(tool.requires, memory_values))
    except Exception:
        return False


def _every_gate_open(gate: GatedTool) -> bool:
    return True


def visible_custom_tool_names(
    skill_catalog: SkillCatalog,
    skill_id: str,
    active_target_id: str,
    skill_funcs: Mapping[str, Callable],
    memory_values: Mapping[str, Any],
    mcp_tool_names: Iterable[str] = (),
    hidden_tool_names: AbstractSet[str] = frozenset(),
    gate_is_active: Optional[Callable[[GatedTool], bool]] = None,
) -> list[str]:
    """Return builder-defined tool names visible to the LLM this turn.

    Visibility rules:

    * **Skill-local** ``@tool`` functions loaded into *skill_funcs* are exposed
      unless the name appears in ``tool_constraints`` (including ordered-block
      ``tools`` lists) and the gate is inactive.
    * **Shared** agent-root tools are exposed only when listed in
      ``import_tools`` (the loader already scopes *skill_funcs*); gate
      expressions from ``tool_constraints`` still apply.

    A tool with ``llm_invokable: false`` is never visible, whatever its
    ``requires`` gate says; ordered-block ``execute_tool`` steps still run it.

    Ordered-block ``tools`` lists use the same gating semantics as
    ``tool_constraints`` for skill-local tools. Callers apply any further
    trim, including the post-``search_knowledge`` drop, themselves.

    By default a gate is open when its ``requires`` expression holds for
    *memory_values*. Pass *gate_is_active* to decide that another way. The
    offerable catalog passes a check that opens every gate, because a tool that
    a later turn can unlock must still be in the catalog at build time.
    """
    is_gate_open = gate_is_active or functools.partial(
        _gated_tool_is_active, memory_values=memory_values
    )
    gates = skill_catalog.resolve_tool_gates(skill_id, active_target_id)
    gates_by_name = {gate.name: gate for gate in gates}
    llm_hidden = skill_catalog.llm_hidden_tool_names(skill_id, active_target_id)
    from rasa.mantle.tools.mcp_import_spec import get_bare_tool_name

    tool_names = {
        get_bare_tool_name(reference)
        for reference in skill_catalog.import_tool_names(skill_id)
    }
    constraint_names = skill_catalog.tool_constraint_names(skill_id)

    visible: list[str] = []
    candidate_names = list(skill_funcs)
    for name in mcp_tool_names:
        if name not in candidate_names:
            candidate_names.append(name)
    for name in candidate_names:
        # Memory validation tools (``run_after_setting_<entry>``) are engine-invoked
        # after a settable write; the LLM never calls them, so they are never
        # exposed in the tool list.
        if is_memory_validation_tool(name) or name in hidden_tool_names:
            continue
        # ``llm_invokable: false`` tools run only from ordered-block
        # ``execute_tool`` steps; the model is never offered them.
        if name in llm_hidden:
            continue
        if name in tool_names:
            gate = gates_by_name.get(name)
            if gate is None or is_gate_open(gate):
                visible.append(name)
            continue

        if name in constraint_names:
            gate = gates_by_name.get(name)
            if gate is not None and is_gate_open(gate):
                visible.append(name)
            continue

        visible.append(name)

    return sorted(
        visible, key=lambda name: (_has_requires_gate(gates_by_name.get(name)), name)
    )


def visible_custom_tool_names_for_skill(
    skill_catalog: SkillCatalog,
    skill_id: str,
    active_target_id: str,
    skill_tool_funcs: Optional[Mapping[str, Mapping[str, Callable]]],
    memory_values: Mapping[str, Any],
    mcp_tool_schemas: Optional[Mapping[str, Mapping[str, Any]]],
    response_registry: "ResponseRegistry",
) -> list[str]:
    """Return the custom-tool names the offer and LLM dispatch both use.

    Resolves this skill's callables, MCP schema names, and button-source
    names, then applies :func:`visible_custom_tool_names`. The post-search
    trim is not applied here.

    Args:
        skill_catalog: Catalog that owns the skill and its gates.
        skill_id: Skill whose tools are being listed.
        active_target_id: Compiled id of the active frame.
        skill_tool_funcs: Local tool callables keyed by skill id.
        memory_values: Current memory values for gate evaluation.
        mcp_tool_schemas: Listed MCP schemas keyed by skill id, then tool name.
        response_registry: Responses used to hide button-source tool names.

    Returns:
        Custom-tool names visible for this skill and target.
    """
    return visible_custom_tool_names(
        skill_catalog,
        skill_id,
        active_target_id,
        (skill_tool_funcs or {}).get(skill_id, {}),
        memory_values,
        mcp_tool_names=(mcp_tool_schemas or {}).get(skill_id, {}),
        hidden_tool_names=button_source_names_for_skill(
            skill_catalog,
            response_registry,
            skill_id,
        ),
    )


def llm_offerable_tool_funcs(
    skill_catalog: SkillCatalog,
    tool_funcs: Mapping[str, Mapping[str, Callable[..., Any]]],
    response_registry: "ResponseRegistry",
) -> dict[str, dict[str, Callable[..., Any]]]:
    """Return the tool callables the LLM can be offered, whatever memory holds.

    A tool is kept when :func:`visible_custom_tool_names` can list it for some
    target of its skill with every ``requires`` gate open. Tools the engine runs
    itself (``llm_invokable: false``, memory validation, button sources) never
    get an LLM schema and are dropped.

    Args:
        skill_catalog: Catalog that owns the skills and their gates.
        tool_funcs: Tool callables keyed by skill ID, then by tool name.
        response_registry: Responses used to find button-source tool names.

    Returns:
        The kept callables, keyed like *tool_funcs*.
    """
    offerable: dict[str, dict[str, Callable[..., Any]]] = {}
    for skill_id, funcs in tool_funcs.items():
        skill = skill_catalog.skills.get(skill_id)
        targets = (
            [target.target_id for target in iter_resolved_activation_targets(skill)]
            if skill is not None
            else []
        )
        hidden = button_source_names_for_skill(
            skill_catalog, response_registry, skill_id
        )
        names: set[str] = set()
        for target_id in targets or [""]:
            names.update(
                visible_custom_tool_names(
                    skill_catalog,
                    skill_id,
                    target_id,
                    funcs,
                    {},
                    hidden_tool_names=hidden,
                    gate_is_active=_every_gate_open,
                )
            )
        offerable[skill_id] = {
            name: func for name, func in funcs.items() if name in names
        }
    return offerable


def append_custom_tool_schemas(
    schemas: List[AgentToolSchema | Dict[str, Any]],
    *,
    skill_catalog: SkillCatalog,
    active_skill: Optional[Skill],
    active_target_id: Optional[str],
    skill_tool_funcs: Optional[Mapping[str, Mapping[str, Callable]]],
    custom_tool_schema: CustomToolSchemaBuilder,
    mcp_tool_schemas: Optional[Mapping[str, Mapping[str, AgentToolSchema]]],
    response_registry: "ResponseRegistry",
    memory_values: Mapping[str, Any],
) -> None:
    """Append gated custom tool schemas for the active skill, if any."""
    if active_target_id is None:
        return
    skill_id = active_skill.id if active_skill else active_target_id
    skill_funcs = (skill_tool_funcs or {}).get(skill_id, {})
    skill_mcp = (mcp_tool_schemas or {}).get(skill_id, {})
    if not skill_funcs and not skill_mcp:
        return
    active_tool_names = visible_custom_tool_names_for_skill(
        skill_catalog,
        skill_id,
        active_target_id,
        skill_tool_funcs,
        memory_values,
        mcp_tool_schemas,
        response_registry,
    )
    if active_tool_names:
        schemas.extend(
            build_custom_tool_schemas(
                active_tool_names,
                skill_funcs,
                mcp_schemas=skill_mcp,
                custom_tool_schema=custom_tool_schema,
            )
        )


def tool_gate_statuses(
    skill_catalog: SkillCatalog,
    skill_id: str,
    active_target_id: Optional[str],
    memory_values: Mapping[str, Any],
) -> dict[str, bool]:
    """Return the gate result per tool declared for the skill/target context.

    Uses the same gate resolution and fail-closed evaluation as the LLM
    schema builder, so ``False`` here means exactly "not offered to the LLM
    right now". Single source of truth for observability consumers (the
    Inspector's ``tools`` panel and the call record's ``gated_tool_names``)
    — never used for dispatch decisions.
    """
    gates = skill_catalog.resolve_tool_gates(skill_id, active_target_id or "")
    return {gate.name: _gated_tool_is_active(gate, memory_values) for gate in gates}


def inactive_gated_tool_names(
    skill_catalog: SkillCatalog,
    skill_id: str,
    active_target_id: Optional[str],
    memory_values: Mapping[str, Any],
) -> list[str]:
    """Return declared tool names whose gate is currently inactive.

    The complement of what the turn tool list offers for the same
    context: tools the author declared (skill-level or on the active target)
    that are withheld from the LLM because their ``requires`` expression
    evaluates falsy (or fails — fail closed, mirroring the schema builder).
    Used for observability (call-record metadata), never for dispatch
    decisions.
    """
    statuses = tool_gate_statuses(
        skill_catalog, skill_id, active_target_id, memory_values
    )
    return [name for name, active in statuses.items() if not active]
