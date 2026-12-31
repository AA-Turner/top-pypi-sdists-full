"""Resolve one authored child layer against a pinned parent configuration."""

from collections.abc import Iterator

from pydantic import JsonValue

from ...app_server.session.models.configuration import (
    AgentHarnessState,
    ConnectorAllowlistSelection,
    MaterializedSkillDefinition,
    MistralConnectorConfiguration,
    SubagentHarnessState,
    calculate_skill_catalog_fingerprint,
)
from ..capabilities.manager import check_direct_tool_names
from ..completion.config import parse_completion_config
from ..configuration import (
    build_capability_configuration_from_agent_config,
    build_harness_config_from_agent_config,
)
from ..errors import AgentConfigurationError
from ..session.definition import (
    SessionCapabilityDefinition,
    SessionConnectorDefinition,
    SessionDefinition,
)
from .control_plane import SessionControlPlaneError


def validate_subagent_catalog(parent: AgentHarnessState) -> None:
    """Validate authored layers without traversing inherited catalogs or binding resources."""
    for _entry, _resolved in _validated_subagent_layers(parent):
        pass


def validate_agent_tree(root: AgentHarnessState) -> None:
    """Refuse an agent configuration that a Session would refuse at its start or at a spawn,
    before any Session.

    It runs the check of the direct tool names that a Session runs on each agent, on the tools
    the configuration declares, since no MCP server or connector has listed its tools yet. It
    checks each authored layer at any depth, as a Session start does, and each subagent that
    the tree can start down to the root's maximum depth: also the siblings that a child starts
    from the catalog it inherits, resolved against that child as a spawn resolves them.
    """
    check_direct_tool_names(build_capability_configuration_from_agent_config(root).provided_tools)
    # Each authored layer, at any depth, as a Session start checks it.
    for entry, resolved in _validated_subagent_layers(root):
        _check_direct_tool_names_of(entry, resolved)
    policy = root.effective_subagent_policy()
    if policy is None:
        return
    # The least depth at which each configuration was expanded: a configuration met again at
    # a lesser depth can start children deeper, so it is expanded again.
    expanded: dict[str, int] = {}
    pending = [(root, "", 0)]
    while pending:
        current, path, depth = pending.pop()
        if depth >= policy.max_depth or not current.builtins.subagents:
            continue
        state = current.model_dump_json()
        if expanded.get(state, policy.max_depth) <= depth:
            continue
        expanded[state] = depth
        for name, layer in current.subagents.items():
            entry = f"{path}/{name}" if path else name
            resolved = _validated_layer(current, layer, entry)
            _check_direct_tool_names_of(entry, resolved)
            pending.append((resolved, entry, depth + 1))


def _check_direct_tool_names_of(entry: str, resolved: AgentHarnessState) -> None:
    try:
        check_direct_tool_names(
            build_capability_configuration_from_agent_config(resolved).provided_tools
        )
    except ValueError as error:
        raise ValueError(f"Subagent {entry!r} cannot be resolved: {error}") from error


def _validated_subagent_layers(
    parent: AgentHarnessState,
) -> Iterator[tuple[str, AgentHarnessState]]:
    """Each authored layer, by its path, resolved against the agent that declares it."""
    pending = [(parent, layer, name) for name, layer in parent.subagents.items()]
    while pending:
        current, layer, entry = pending.pop()
        resolved = _validated_layer(current, layer, entry)
        yield entry, resolved
        nested = layer.subagents if layer.subagents is not None else {}
        pending.extend((resolved, child, f"{entry}/{name}") for name, child in nested.items())


def _validated_layer(
    parent: AgentHarnessState, layer: SubagentHarnessState, entry: str
) -> AgentHarnessState:
    """``layer`` resolved against ``parent``, with the checks a Session start runs on it."""
    try:
        resolved = resolve_subagent_config(parent, layer)
        parse_completion_config(resolved.completion)
        build_harness_config_from_agent_config(resolved)
        build_capability_configuration_from_agent_config(resolved)
        tools = [(tool.namespace, tool.name) for tool in resolved.tools]
        if len(tools) != len(set(tools)):
            raise AgentConfigurationError("duplicate tool names")
        hooks = [hook.name for hook in resolved.hooks]
        if len(hooks) != len(set(hooks)):
            raise AgentConfigurationError("duplicate Hook names")
    except ValueError as error:
        raise ValueError(f"Subagent {entry!r} cannot be resolved: {error}") from error
    return resolved


def without_response_format(completion: dict[str, JsonValue]) -> dict[str, JsonValue]:
    """Return a copy of a completion without its `response_format`."""
    return {key: value for key, value in completion.items() if key != "response_format"}


def resolve_subagent_config(
    parent: AgentHarnessState, child: SubagentHarnessState
) -> AgentHarnessState:
    """Replace present settings without expanding an inherited child catalog.

    Built-ins merge per field: each switch the child omits keeps the parent's resolved value.

    An inherited completion drops its `response_format`: a child's result is its final answer.
    A child never inherits the parent's `compaction_completion`: it compacts on its own
    `completion`, the one it runs.
    """
    values = {name: getattr(parent, name) for name in AgentHarnessState.model_fields}
    values.update(
        {name: getattr(child, name) for name in child.model_fields_set if name != "description"}
    )
    if "completion" not in child.model_fields_set:
        values["completion"] = without_response_format(parent.completion)
    values["compaction_completion"] = None
    # A child only narrows its parent's plugins: they are the Session's, which a set changes.
    values["plugin_names"] = _narrowed_plugin_names(parent.plugin_names, child.plugin_names)
    if "skills" in child.model_fields_set:
        skills = child.skills or []
        materialized = [skill for skill in skills if isinstance(skill, MaterializedSkillDefinition)]
        values["skill_catalog_fingerprint"] = (
            calculate_skill_catalog_fingerprint(materialized) if materialized else None
        )
        if "skill_sources" not in child.model_fields_set:
            values["skill_sources"] = []
    elif "skill_sources" in child.model_fields_set:
        values.update(skills=[], skill_catalog_fingerprint=None)
    if child.builtins is not None:
        builtins = child.builtins.apply(parent.builtins)
        values["builtins"] = builtins
        if not builtins.skills and not {"skills", "skill_sources"} & child.model_fields_set:
            values.update(skills=[], skill_sources=[], skill_catalog_fingerprint=None)
        if not builtins.subagents:
            values["subagent_policy"] = None
            if "subagents" not in child.model_fields_set:
                values["subagents"] = {}
    return AgentHarnessState.model_validate(values).model_copy(deep=True)


def _narrowed_plugin_names(parent: list[str] | None, child: list[str] | None) -> list[str] | None:
    if child is None:
        return None if parent is None else list(parent)
    if parent is None:
        return list(child)
    kept = set(parent)
    return [name for name in child if name in kept]


def resolve_child_definition(
    parent: SessionDefinition, config_name: str | None, *, instructions: str | None = None
) -> SessionDefinition:
    """Resolve one named child layer; the child keeps the tree's capability table unchanged.

    Every agent in a tree shares one capability table, which holds a row for each tool and
    Hook any agent in the tree declares. Routes come only from the child's resolved
    declarations, so rows it does not declare stay inert, and a grandchild can still bind a
    row its own parent does not use.

    A generic child, which names no configuration, inherits everything but the parent's
    `response_format`, since its result is its final answer, and the parent's
    `compaction_completion`, since a child compacts on the model it runs. `instructions`,
    which a fresh child's parent gives at spawn, replace the parent's, so a parent's role,
    such as a coordinator's, never reaches a child that cannot hold it. None keeps the
    parent's: a forked child does, so its prompt prefix stays the parent's.
    """
    if config_name is None:
        update: dict[str, object] = {
            "completion": without_response_format(parent.agent_config.completion),
            "compaction_completion": None,
        }
        if instructions is not None:
            update["instructions"] = instructions
        agent_config = parent.agent_config.model_copy(update=update)
        return parent.model_copy(update={"agent_config": agent_config})
    selected = parent.agent_config.subagents.get(config_name)
    if selected is None:
        raise SessionControlPlaneError(
            "subagent_type_not_found",
            f"No agent configuration named {config_name!r}; "
            "use tools.agents.list_configs() to discover available configurations",
        )
    config = resolve_subagent_config(parent.agent_config, selected)
    node = parent.subagent_connectors.get(config_name)
    resources = parent.connector_resources
    discovery = parent.connector_discovery
    if "connectors" in selected.model_fields_set:
        # Discovery filters live only in the record, so an every-connector child without one
        # discovers nothing, as a root without its recorded discovery does.
        resources, discovery = (
            (node.resources, node.discovery)
            if node is not None
            else (_named_connector_resources(config.connectors), None)
        )
    nested = parent.subagent_connectors
    if "subagents" in selected.model_fields_set:
        nested = node.subagents if node is not None else {}
    return parent.model_copy(
        update={
            "agent_config": config,
            "mcps": config.mcps,
            "connectors": config.connectors,
            "connector_resources": resources,
            "connector_discovery": discovery,
            "subagent_connectors": nested,
        }
    )


def caller_callback_capabilities(
    agent_config: AgentHarnessState,
) -> tuple[SessionCapabilityDefinition, ...]:
    """A callback row for each tool, Hook and guardrail binding the agent tree declares, once each.

    A host with no implementation of its own for these bindings answers each call through its
    caller. Each child's own layer is read, so a binding a child declares gets a row too.
    """
    bindings: dict[str, None] = {}
    pending: list[AgentHarnessState | SubagentHarnessState] = [agent_config]
    while pending:
        layer = pending.pop(0)
        guardrails = layer.guardrails if isinstance(layer, AgentHarnessState) else []
        for declared in (*(layer.tools or ()), *(layer.hooks or ()), *guardrails):
            bindings.setdefault(declared.binding_reference.id, None)
        pending.extend((layer.subagents or {}).values())
    return tuple(
        SessionCapabilityDefinition(binding_id=binding, kind="callback") for binding in bindings
    )


def _named_connector_resources(
    connectors: MistralConnectorConfiguration | None,
) -> tuple[SessionConnectorDefinition, ...]:
    if connectors is None or not isinstance(connectors.selection, ConnectorAllowlistSelection):
        return ()
    return tuple(
        SessionConnectorDefinition(
            connector_name=name,
            run_as=connectors.execution_identity,
            auto_auth=connectors.authentication == "interactive",
            credentials_name=connectors.credential_names.get(name),
        )
        for name in connectors.selection.connector_ids
    )
