"""Map public Agent Configuration into private Runtime preparation inputs."""

import json
import posixpath
from collections.abc import Callable, Iterator, Mapping
from typing import cast

from pydantic import BaseModel, ConfigDict, JsonValue, TypeAdapter

from ..app_server.session.models.configuration import (
    AgentHarnessState,
    HookDefinition,
    MaterializedSkillDefinition,
    SkillInlineContentMigrationError,
    SubagentHarnessState,
    ToolDefinition,
)
from ..app_server.session.models.configuration import (
    AlwaysHookMatcher as AgentAlwaysHookMatcher,
)
from ..app_server.session.models.configuration import (
    ConnectorAllowlistSelection as AgentConnectorAllowlistSelection,
)
from ..app_server.session.models.configuration import (
    ConnectorAllSelection as AgentConnectorAllSelection,
)
from ..app_server.session.models.configuration import (
    HookMatcher as AgentHookMatcher,
)
from ..app_server.session.models.configuration import (
    LocalSkillSourceConfiguration as AgentLocalSkillSourceConfiguration,
)
from ..app_server.session.models.configuration import (
    McpHostSourceConfiguration as AgentMcpHostSourceConfiguration,
)
from ..app_server.session.models.configuration import (
    McpHttpSourceConfiguration as AgentMcpHttpSourceConfiguration,
)
from ..app_server.session.models.configuration import (
    McpSourceConfiguration as AgentMcpSourceConfiguration,
)
from ..app_server.session.models.configuration import (
    McpStdioSourceConfiguration as AgentMcpStdioSourceConfiguration,
)
from ..app_server.session.models.configuration import (
    PluginDefinition as AgentPluginDefinition,
)
from ..app_server.session.models.configuration import (
    PluginMcpServer as AgentPluginMcpServer,
)
from ..app_server.session.models.configuration import (
    PluginMcpStreamableHttpServer as AgentPluginMcpStreamableHttpServer,
)
from ..app_server.session.models.configuration import (
    RegistrySkillSourceConfiguration as AgentRegistrySkillSourceConfiguration,
)
from ..app_server.session.models.configuration import (
    ToolNameHookMatcher as AgentToolNameHookMatcher,
)
from ..core import protocol as core_protocol
from ..core import unmatched_permission_tool_patterns
from ._instructions import IN_CONTEXT
from .capabilities.identifiers import normalize_core_tool_identifier
from .capabilities.mcp_stdio_policy import ALLOW_STDIO_MCP_ENV, stdio_mcp_allowed
from .capabilities.models import (
    PLUGIN_VARIABLES,
    STREAMABLE_HTTP_BRIDGE_INTERPRETER,
    AlwaysHookMatcher,
    CapabilityBindingReference,
    CapabilityConfiguration,
    ConnectorAllowlistSelection,
    ConnectorAllSelection,
    HarnessHookDefinition,
    HarnessHookMatcher,
    McpHostSourceConfiguration,
    McpHttpSourceConfiguration,
    McpRemoteToolDefinition,
    McpSourceConfiguration,
    McpStdioSourceConfiguration,
    McpToolCatalog,
    MistralConnectorConfiguration,
    PluginCapabilityConfiguration,
    PluginMcpServerConfiguration,
    PluginMountTarget,
    ProvidedToolDefinition,
    ProvidedToolKey,
    ToolNameHookMatcher,
    plugin_data_root,
)
from .capabilities.skills import (
    LocalSkillSource,
    RegistrySkillSource,
    SkillSourceConfiguration,
    SkillSourceFile,
)
from .completion.config import CompletionConfig, parse_completion_config
from .completion.policy import CompletionRequestPolicy
from .completion.profile import (
    CatalogueEntry,
    CompiledProfile,
    CompletionWarning,
    ProfileError,
    Source,
    WarningCode,
    WarningSink,
)
from .completion.route_catalogue import compaction_shares_image_route
from .completion.route_profile import compile_completion_profile, core_model_facts
from .errors import AgentConfigurationError
from .hosts.streamable_http_bridge import HEADERS_ENV as STREAMABLE_HTTP_BRIDGE_HEADERS_ENV
from .sandbox.port import SandboxTransportSettings
from .session.configuration import (
    CompactionModelFacts,
    DeclaredBashMaxTimeout,
    build_default_harness_settings,
    declared_bash_max_timeout,
)
from .session.programs import ProgramExecutionPolicy
from .tools.policy import BuiltinToolPolicy, builtin_command_environment

AGENT_BASH_MAX_TIMEOUT_SETTING = "the agent's bash maximum timeout (bash_timeout.max_seconds)"
"""Names the agent's bash maximum in the error a sandbox or Host raises when it cannot run it."""

# Core refuses more: `MAX_AGENT_TYPES` in harness/core/src/core/features/subagents/agent_types.rs.
MAX_CORE_AGENT_TYPES = 128
# Core lists at most `MAX_LISTED_DESCRIPTION_CHARS` (200) of each, in
# harness/core/src/core/features/subagents/prompts.rs; past it, its listing is the same.
MAX_CORE_AGENT_TYPE_DESCRIPTION_CHARS = 400


def agent_bash_timeout(agent_config: AgentHarnessState) -> core_protocol.BashTimeoutSettings | None:
    """The agent's bash timeouts as Core takes them, or ``None`` when the Host's apply.

    A Host that runs the agent's timeouts declares their maximum to its sandbox too, so
    both check the maximum the Session runs.
    """

    timeout = agent_config.bash_timeout
    if timeout is None:
        return None
    return core_protocol.BashTimeoutSettings(
        default_seconds=timeout.default_seconds, max_seconds=timeout.max_seconds
    )


def agent_large_output(
    agent_config: AgentHarnessState, host: core_protocol.LargeOutputPolicy | None
) -> core_protocol.LargeOutputPolicy | None:
    """The Host's large-output policy, with the agent's limits when it sets some.

    Only a Host that saves large results to files has limits to replace: under any other
    policy a result stays inline up to Core's hard limit, whatever the agent sets.
    """

    limits = agent_config.large_output
    if limits is None or not isinstance(host, core_protocol.FilesystemLargeOutputPolicy):
        return host
    return core_protocol.FilesystemLargeOutputPolicy(
        max_output_tokens=limits.max_output_tokens,
        model_visible_output_tokens=limits.model_visible_output_tokens,
    )


def validate_agent_large_output(
    agent_config: AgentHarnessState, host: core_protocol.LargeOutputPolicy, *, is_subagent: bool
) -> None:
    """Reject an agent's ``large_output`` on a Host that saves no large result to a file.

    There the limits do nothing (see ``agent_large_output``): each result stays inline up to
    Core's hard limit. Hosts check it when a new Session opens, a fork included. A subagent
    inherits its root's limits, and its Host may save no files: it is not checked, and keeps
    its results inline. A restored Session is not checked: it keeps running as it opened.
    """

    if is_subagent or agent_config.large_output is None:
        return
    if isinstance(host, core_protocol.FilesystemLargeOutputPolicy):
        return
    raise AgentConfigurationError(
        "large_output needs a Host that saves large tool results to files, and this Host "
        f"saves none (large-output policy {host.mode!r})"
    )


def agent_sandbox_transport(
    agent_config: AgentHarnessState, host: SandboxTransportSettings | None
) -> SandboxTransportSettings | None:
    """The Host's sandbox settings, with the agent's bash output limit when it sets one.

    The agent states it in ``large_output``, so it applies only to an agent that saves large
    results to files: a bash result above the Host's limit then reaches the model as an
    excerpt, and its file holds what the sandbox kept. The agent's limit replaces the Host's.
    """

    limits = agent_config.large_output
    if limits is None or limits.max_bash_output_bytes is None:
        return host
    return (host or SandboxTransportSettings()).model_copy(
        update={"max_bash_output_bytes": limits.max_bash_output_bytes}
    )


def agent_bash_max_timeout(agent_config: AgentHarnessState) -> DeclaredBashMaxTimeout:
    """The bash maximum a Session running ``agent_config`` declares to its sandbox and its Host."""

    return declared_bash_max_timeout(
        agent_bash_timeout(agent_config), setting=AGENT_BASH_MAX_TIMEOUT_SETTING
    )


def agent_type_definitions(
    subagents: Mapping[str, SubagentHarnessState],
) -> list[core_protocol.AgentTypeDefinition]:
    """The agent types Core lists for ``subagents``: sorted by name, at most Core's limit."""
    return [
        core_protocol.AgentTypeDefinition(
            name=name,
            description=" ".join(subagent.description.split())[
                :MAX_CORE_AGENT_TYPE_DESCRIPTION_CHARS
            ],
        )
        for name, subagent in sorted(subagents.items())[:MAX_CORE_AGENT_TYPES]
    ]


def resolve_session_id(agent_config: AgentHarnessState, session_id: str | None) -> str:
    """Return the id of the Session a Host opens: the caller's, else the agent's name."""
    return session_id or agent_config.name


def _compile_agent_completion_profile(
    config: CompletionConfig,
    *,
    compaction_threshold: int | None,
    catalogue: CatalogueEntry | None,
) -> CompiledProfile:
    try:
        return compile_completion_profile(
            config,
            compaction_threshold=compaction_threshold,
            catalogue=catalogue,
        )
    except ProfileError:
        if compaction_threshold is None:
            raise
        fallback = compile_completion_profile(
            config,
            compaction_threshold=None,
            catalogue=catalogue,
        )
        if fallback.profile.sources.get("context_window") is not Source.DEFAULT:
            raise
        warning = CompletionWarning(
            WarningCode.COMPACTION_THRESHOLD_IGNORED,
            config.model,
            f"compaction threshold {compaction_threshold} is outside the assumed "
            f"{fallback.profile.facts.context_window}-token context window for {config.model}; "
            f"ignoring it and using the default {fallback.profile.facts.compaction_threshold}",
        )
        return CompiledProfile(
            profile=fallback.profile,
            warnings=(*fallback.warnings, warning),
        )


def build_harness_config_from_agent_config(
    agent_config: AgentHarnessState,
    *,
    session_id: str | None = None,
    command_environment: core_protocol.CommandEnvironment | None = None,
    large_output: core_protocol.LargeOutputPolicy | None = None,
    builtin_policy: BuiltinToolPolicy | None = None,
    bash_timeout: core_protocol.BashTimeoutSettings | None = None,
    bash: core_protocol.BashSettings | None = None,
    catalogs: core_protocol.CatalogPlacement | None = None,
    warnings: WarningSink | None = None,
    catalogue: CatalogueEntry | None = None,
    compaction_catalogue: CatalogueEntry | None = None,
    refused_image_limit: int | None = None,
) -> core_protocol.HarnessConfig:
    """Build the Core base configuration before capability materialization.

    ``refused_image_limit`` is the limit a refusal for too many images named and the
    Session saved: the built configuration is held to it (``held_to_image_limit``), over
    every layer of the compile, the ``max_images`` setting included.

    Without a Host ``builtin_policy`` the file tools stay enabled and
    ``command_environment`` applies unchanged. ``bash_timeout`` is the Host's, used when
    the agent sets none; ``None`` is the agents SDK's, ``session.configuration.BASH_TIMEOUT``.
    A Host gives its sandbox the same maximum (see ``agent_bash_timeout``). The model facts come
    from compiling the completion route with ``catalogue``, the provider catalogue's
    entry when the host fetched one; its warnings go to ``warnings`` when given. An
    invalid route raises ``ProfileError``, a ``ValueError``. A separate
    ``compaction_completion`` route is compiled the same way, with
    ``compaction_catalogue``, for the input its model reads and its window.
    ``large_output`` is the Host's, with the agent's limits (see ``agent_large_output``).
    ``bash`` is the Host's bash settings; ``None`` offers no ``description`` on bash.
    ``catalogs`` is the Host's catalog placement; ``None`` keeps catalogs in the system prompt.

    The session tools are on only when the Host ``builtin_policy`` turns them on.
    """

    materialized_skills = [
        skill for skill in agent_config.skills if isinstance(skill, MaterializedSkillDefinition)
    ]
    if len(materialized_skills) != len(agent_config.skills):
        raise SkillInlineContentMigrationError(
            "skill_inline_content_migration_required: "
            "Unified Harness requires materialized SKILL.md paths"
        )
    completion = parse_completion_config(agent_config.completion)
    compiled = _compile_agent_completion_profile(
        completion,
        compaction_threshold=agent_config.auto_compact_threshold,
        catalogue=catalogue,
    )
    if warnings is not None:
        for warning in compiled.warnings:
            warnings.emit(warning)
    compaction_facts = compaction_model_facts(
        agent_config,
        agent_modalities=list(compiled.profile.facts.input_modalities),
        catalogue=compaction_catalogue,
        warnings=warnings,
    )
    file_system = True
    if builtin_policy is not None:
        file_system = builtin_policy.sandbox_access != "none"
        if not file_system:
            # Without file tools the model cannot read a saved result back, so it stays inline.
            large_output = None
        command_environment = builtin_command_environment(
            command_environment or core_protocol.UnixCommandEnvironment(), builtin_policy
        )
    builtins = agent_config.builtins
    config = core_protocol.HarnessConfig(
        task_id=resolve_session_id(agent_config, session_id),
        system_instructions=agent_config.instructions,
        settings=build_default_harness_settings(
            compaction=core_protocol.AutomaticCompactionPolicy(),
            model_facts=core_model_facts(compiled.profile.facts),
            compaction_model=compaction_facts,
            in_context=IN_CONTEXT.get(
                (
                    compaction_facts.instruction_bundle
                    if compaction_facts is not None
                    else compiled.profile.instruction_bundle
                )
                or ""
            ),
            turn=core_protocol.TurnSettings(
                max_iterations=agent_config.max_iterations,
                max_identical_tool_failures=agent_config.max_identical_tool_failures,
            ),
            command_environment=command_environment,
            large_output=agent_large_output(agent_config, large_output),
            bash_timeout=agent_bash_timeout(agent_config) or bash_timeout,
            bash=bash,
            catalogs=catalogs,
            file_system=file_system,
            skills=builtins.skills,
            programmatic=builtins.programmatic_enabled,
            programmatic_sleep=builtins.programmatic_sleep,
            sessions=builtin_policy is not None and builtin_policy.sessions,
            permissions=(
                core_protocol.PermissionPolicy.model_validate(
                    agent_config.permission_policy.model_dump(mode="json")
                )
                if agent_config.permission_policy is not None
                else None
            ),
        ),
        capabilities=core_protocol.HarnessCapabilitySet(
            skills=[
                core_protocol.SkillDefinition(
                    name=skill.name,
                    description=skill.description,
                    path=skill.path,
                )
                for skill in materialized_skills
            ],
            agent_types=agent_type_definitions(agent_config.subagents),
        ),
        skill_catalog_fingerprint=agent_config.skill_catalog_fingerprint,
    )
    if refused_image_limit is None:
        return config
    compaction = (
        parse_completion_config(agent_config.compaction_completion)
        if agent_config.compaction_completion is not None
        else None
    )
    return held_to_image_limit(
        config,
        refused_image_limit,
        compaction=compaction_shares_image_route(completion, compaction),
    )


def compaction_model_facts(
    agent_config: AgentHarnessState,
    *,
    agent_modalities: list[str],
    catalogue: CatalogueEntry | None = None,
    warnings: WarningSink | None = None,
) -> CompactionModelFacts | None:
    """The facts of the separate compaction model, or ``None`` without ``compaction_completion``.

    Without one, compaction runs on the agent model and uses its facts. An invalid route
    raises ``ProfileError``, a ``ValueError``.

    A summary request leaves room for the compaction model's pinned ``max_tokens``: the
    summary budget is at most ``window - max_tokens``. Only a known window says what room
    the cap leaves; a guessed one, or a cap that leaves none, keeps the default budget.
    """

    if agent_config.compaction_completion is None:
        return None
    config = parse_completion_config(agent_config.compaction_completion)
    compiled = compile_completion_profile(config, compaction_threshold=None, catalogue=catalogue)
    if warnings is not None:
        for warning in compiled.warnings:
            warnings.emit(warning)
    facts = compiled.profile.facts
    budget = facts.compaction_threshold_max
    cap = config.pinned_max_tokens()
    if cap is not None and compiled.profile.sources["context_window"] is not Source.DEFAULT:
        room = facts.context_window - cap
        if room > 0:
            budget = min(budget, room)
    modalities = list(facts.input_modalities)
    return CompactionModelFacts(
        instruction_bundle=compiled.profile.instruction_bundle,
        # Each InputModality value is the Core literal of the same name.
        input_modalities=(
            None
            if modalities == agent_modalities
            else cast("list[core_protocol.InputModality]", modalities)
        ),
        window=core_protocol.CompactionModelWindow(
            context_window=facts.context_window,
            summary_budget=budget,
        ),
        max_images=facts.max_images,
    )


def held_to_image_limit(
    config: core_protocol.HarnessConfig, limit: int, *, compaction: bool
) -> core_protocol.HarnessConfig:
    """`config` with the agent model's image limit at most `limit`; its other fields kept.

    With `compaction`, a separate compaction model on the agent's route is held to
    `limit` too; one without a limit of its own takes the agent model's.
    """
    settings = config.settings
    context = settings.context
    update: dict[str, object] = {}
    if context.model_facts.max_images is None or context.model_facts.max_images > limit:
        update["model_facts"] = context.model_facts.model_copy(update={"max_images": limit})
    if (
        compaction
        and context.compaction_model_max_images is not None
        and context.compaction_model_max_images > limit
    ):
        update["compaction_model_max_images"] = limit
    if not update:
        return config
    return config.model_copy(
        update={
            "settings": settings.model_copy(update={"context": context.model_copy(update=update)})
        }
    )


def agent_program_policy(
    agent_config: AgentHarnessState, host_policy: ProgramExecutionPolicy
) -> ProgramExecutionPolicy:
    """Return the Host's program limits with the agent's time budget, when it sets one."""

    seconds = agent_config.program_timeout_seconds
    if seconds is None:
        return host_policy
    return host_policy.with_timeout_seconds(seconds)


def resolve_stream_idle_seconds(
    agent_config: AgentHarnessState,
    policy: CompletionRequestPolicy,
    *,
    call_deadline_seconds: float | None = None,
) -> float:
    """Return the silence a model stream may keep after its first output, at Session start.

    A null or omitted limit takes the operator's default from ``policy``; a positive
    limit up to the operator's ceiling applies as is. A limit above the ceiling, or not
    below ``call_deadline_seconds`` (a Host's limit on one model call), here or on any
    subagent layer, raises ``AgentConfigurationError``. The Session keeps the result
    for its lifetime (see `restored_stream_idle_seconds`).
    """

    _check_subagent_stream_idle_limits(agent_config.subagents, policy, call_deadline_seconds)
    return _resolve_layer_stream_idle_seconds(
        agent_config.stream_idle_timeout_seconds, policy, call_deadline_seconds
    )


def restored_stream_idle_seconds(saved: float | None, policy: CompletionRequestPolicy) -> float:
    """Return the limit a restored Session keeps: the one it started with.

    A Session saved before the limit was recorded takes the operator's default.
    """

    return policy.stream_idle_timeout_seconds if saved is None else saved


def check_stream_idle_refresh(
    agent_config: AgentHarnessState,
    policy: CompletionRequestPolicy,
    *,
    session_seconds: float,
    call_deadline_seconds: float | None = None,
) -> None:
    """Refuse a refresh that changes the Session's limit or adds a subagent layer out of bounds.

    The root limit is fixed when the Session starts, so a refresh must resolve to the same
    one. Restating it is accepted even when the operator has since lowered the bounds, as a
    restore keeps it; a different root limit is refused, naming the bound it is out of.
    The limits subagent layers set are checked against the current bounds. A layer that
    inherits a root limit kept above a lowered ceiling is not refused here: its spawn, a
    new Session, is. Raises ``AgentConfigurationError``.
    """

    _check_subagent_stream_idle_limits(agent_config.subagents, policy, call_deadline_seconds)
    authored = agent_config.stream_idle_timeout_seconds
    requested = policy.stream_idle_timeout_seconds if authored is None else authored
    if requested == session_seconds:
        return
    _resolve_layer_stream_idle_seconds(authored, policy, call_deadline_seconds)
    raise AgentConfigurationError(
        f"stream_idle_timeout_seconds is fixed when the Session starts: it is "
        f"{session_seconds:g} seconds, and a refresh cannot change it to {requested:g}"
    )


def _resolve_layer_stream_idle_seconds(
    authored: float | None, policy: CompletionRequestPolicy, call_deadline_seconds: float | None
) -> float:
    resolved = policy.resolve_stream_idle_seconds(authored)
    if (
        authored is not None
        and call_deadline_seconds is not None
        and authored >= call_deadline_seconds
    ):
        raise AgentConfigurationError(
            f"stream_idle_timeout_seconds {authored:g} must be below the "
            f"{call_deadline_seconds:g} seconds this Host allows one model call"
        )
    return resolved


def _check_subagent_stream_idle_limits(
    layers: Mapping[str, SubagentHarnessState],
    policy: CompletionRequestPolicy,
    call_deadline_seconds: float | None,
    prefix: str = "",
) -> None:
    for name, layer in layers.items():
        try:
            _resolve_layer_stream_idle_seconds(
                layer.stream_idle_timeout_seconds, policy, call_deadline_seconds
            )
        except AgentConfigurationError as error:
            raise AgentConfigurationError(f"Subagent {prefix + name!r}: {error}") from error
        _check_subagent_stream_idle_limits(
            layer.subagents or {}, policy, call_deadline_seconds, f"{prefix}{name}/"
        )


def validate_session_input_declarations(
    agent_config: AgentHarnessState,
    session_inputs: Mapping[str, JsonValue],
) -> None:
    """Reject a Session start whose declared session inputs cannot all resolve."""

    unresolved: list[str] = []
    seen: set[str] = set()
    for tool in agent_config.tools:
        for input_id in tool.required_session_input_ids:
            if input_id not in session_inputs and input_id not in seen:
                seen.add(input_id)
                unresolved.append(f"tool {tool.name!r} requires {input_id!r}")
    for hook in (*agent_config.guardrails, *agent_config.hooks):
        for input_id in hook.required_session_input_ids:
            if input_id not in session_inputs and input_id not in seen:
                seen.add(input_id)
                unresolved.append(f"hook {hook.name!r} requires {input_id!r}")
    if unresolved:
        raise AgentConfigurationError("Missing required session inputs: " + "; ".join(unresolved))


def validate_session_input_schema_isolation(agent_config: AgentHarnessState) -> None:
    """Reject a dependency ID that collides with a model-visible input property."""

    for tool in agent_config.tools:
        properties = tool.input_schema.get("properties")
        model_visible = properties.keys() if isinstance(properties, dict) else []
        collisions = [
            input_id for input_id in tool.required_session_input_ids if input_id in model_visible
        ]
        if collisions:
            raise AgentConfigurationError(
                f"tool {tool.name!r} declares context dependencies that collide with its "
                f"model-visible input schema: {', '.join(sorted(collisions))}"
            )


def validate_permission_policy_tools(agent_config: AgentHarnessState, *, is_subagent: bool) -> None:
    """Reject a permission pattern that names a namespace of the agent's tools but none of them.

    The agent's tools are those the agent tree declares, with every subagent's, and the
    built-ins. They do not depend on the Session's user or on an external server, so a
    pattern that matches none of them can never apply. A namespace outside them, or one that
    an MCP source of the tree also claims, is not checked: an MCP server or a connector lists
    its tools only when a Session starts.

    Hosts check it when a Session opens, where authoring mistakes appear. A refresh is not
    checked: the policy stays the one the Session opened with, while a refresh may remove a
    tool on purpose. A subagent's resolved configuration holds the root's policy but only its
    own tools, so a subagent Session is not checked: its root checked the same policy against
    the whole tree.
    """

    policy = agent_config.permission_policy
    if is_subagent or policy is None:
        return
    layers = list(_agent_tree_layers(agent_config))
    unmatched = _UNMATCHED_TOOL_PATTERNS.validate_json(
        unmatched_permission_tool_patterns(
            core_protocol.PermissionPolicy.model_validate(
                policy.model_dump(mode="json")
            ).model_dump_json(),
            tool_ids=sorted(
                {
                    *(_tool_id(tool) for tools, _mcps in layers for tool in tools),
                    *core_protocol.ALWAYS_RESERVED_RUNTIME_BUILTIN_TOOL_NAMES,
                }
            ),
            open_namespaces=sorted(
                {
                    normalize_core_tool_identifier(source.namespace or name)
                    for _tools, mcps in layers
                    for name, source in mcps.items()
                }
            ),
        )
    )
    if not unmatched:
        return
    first = unmatched[0]
    raise AgentConfigurationError(
        f"permission rule {first.rule_index} for tools "
        f"{list(policy.rules[first.rule_index].tools)!r}: tools pattern {first.pattern!r} "
        f"matches no tool in namespace {first.namespace!r}, so the rule never applies. "
        f"The tools in {first.namespace!r} are: {', '.join(first.namespace_tool_ids)}"
    )


class _UnmatchedToolPattern(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    rule_index: int
    pattern: str
    namespace: str
    namespace_tool_ids: list[str]


_UNMATCHED_TOOL_PATTERNS = TypeAdapter(list[_UnmatchedToolPattern])
_DEFAULT_TOOL_NAMESPACE = "client"


def _agent_tree_layers(
    agent_config: AgentHarnessState,
) -> Iterator[tuple[list[ToolDefinition], Mapping[str, AgentMcpSourceConfiguration]]]:
    """Yield the tools and MCP sources that each layer of the tree declares."""

    yield agent_config.tools, agent_config.mcps
    pending: list[SubagentHarnessState] = list(agent_config.subagents.values())
    while pending:
        layer = pending.pop()
        yield layer.tools or [], layer.mcps or {}
        pending.extend((layer.subagents or {}).values())


def _tool_id(tool: ToolDefinition) -> str:
    return f"{tool.namespace or _DEFAULT_TOOL_NAMESPACE}.{tool.name}"


def build_capability_configuration_from_agent_config(
    agent_config: AgentHarnessState,
) -> CapabilityConfiguration:
    """Build private capability declarations from one public AgentHarnessState."""

    return CapabilityConfiguration(
        provided_tools=[
            _provided_tool_definition_from_agent_tool(tool) for tool in agent_config.tools
        ],
        guardrails=[
            _hook_definition_from_agent_hook(guardrail) for guardrail in agent_config.guardrails
        ],
        hooks=[_hook_definition_from_agent_hook(hook) for hook in agent_config.hooks],
        mcps=[
            _mcp_source_from_agent_mcp(name, raw_config)
            for name, raw_config in agent_config.mcps.items()
        ],
        connectors=connector_configuration_from_agent_config(agent_config),
        skill_sources=[
            _skill_source_from_agent_source(source) for source in agent_config.skill_sources
        ],
        builtins=agent_config.builtins,
        sandbox_access=agent_config.sandbox_access,
        plugins=[plugin_capability_configuration(plugin) for plugin in agent_config.plugins],
        plugin_sources=list(agent_config.plugin_sources),
        plugin_listing_key=agent_config.plugin_listing_key,
        plugin_names=(
            None if agent_config.plugin_names is None else list(agent_config.plugin_names)
        ),
    )


def plugin_capability_configuration(
    plugin: AgentPluginDefinition,
) -> PluginCapabilityConfiguration:
    """One plugin's skills and MCP servers, with paths under the root the Host mounts it at.

    A plugin's servers run with no stdio opt-in: the sandbox isolates them, as it isolates
    `bash`. Their tools are named `<plugin>.<tool>`, whatever the server.
    """

    target = PluginMountTarget(name=plugin.name, version=plugin.version, mount_ref=plugin.mount_ref)
    root = target.root
    plugin_env = {"PLUGIN_ROOT": root, "PLUGIN_DATA": plugin_data_root(plugin.name)}
    assert plugin_env.keys() == PLUGIN_VARIABLES

    def expand(value: str) -> str:
        for name, expanded in plugin_env.items():
            value = value.replace(f"${{{name}}}", expanded)
        return value

    def server_cwd(cwd: str | None) -> str:
        if cwd is None:
            return root
        return posixpath.normpath(posixpath.join(root, expand(cwd)))

    return PluginCapabilityConfiguration(
        target=target,
        description=plugin.description,
        skills=[
            core_protocol.SkillDefinition(
                name=f"{plugin.name}:{skill.name}",
                description=skill.description,
                path=f"{root}/{skill.path}",
            )
            for skill in plugin.skills
        ],
        mcp_servers=[
            PluginMcpServerConfiguration(
                source=_plugin_server_source(
                    plugin,
                    server,
                    target=target,
                    plugin_env=plugin_env,
                    expand=expand,
                    server_cwd=server_cwd,
                ),
                catalog=McpToolCatalog(
                    tools=[McpRemoteToolDefinition.model_validate(tool) for tool in server.tools],
                    instructions=server.instructions,
                ),
            )
            for server in plugin.mcp_servers
        ],
        connectors=list(dict.fromkeys(connector.id for connector in plugin.connectors)),
        connector_tools={connector.id: list(connector.tools) for connector in plugin.connectors},
    )


def _plugin_server_source(
    plugin: AgentPluginDefinition,
    server: AgentPluginMcpServer,
    *,
    target: PluginMountTarget,
    plugin_env: dict[str, str],
    expand: Callable[[str], str],
    server_cwd: Callable[[str | None], str],
) -> McpStdioSourceConfiguration:
    """The stdio source that runs one plugin server in the sandbox.

    A Streamable HTTP server is a stdio source too: the Host runs the Runtime's bridge for it,
    which relays each message from the sandbox, so the server gets the stdio servers' lazy
    start, idle stop and process reuse.
    """

    common = {
        "id": f"plugin:{plugin.name}:{server.name}",
        "name": server.name,
        # The Core identifier: `pdf-studio` tools are `pdf_studio.<tool>`.
        "namespace": normalize_core_tool_identifier(plugin.name),
        "plugin": target,
    }
    transport = server.server
    if isinstance(transport, AgentPluginMcpStreamableHttpServer):
        headers = {name: expand(value) for name, value in transport.headers.items()}
        return McpStdioSourceConfiguration(
            **common,
            command=STREAMABLE_HTTP_BRIDGE_INTERPRETER,
            args=[expand(transport.url)],
            # The bridge reads no file, and the Host does not mount the plugin for it: it runs
            # in the process server's own folder.
            cwd=None,
            env={
                **plugin_env,
                **({STREAMABLE_HTTP_BRIDGE_HEADERS_ENV: json.dumps(headers)} if headers else {}),
            },
            bridge="streamable-http",
        )
    return McpStdioSourceConfiguration(
        **common,
        command=expand(transport.command),
        args=[expand(arg) for arg in transport.args],
        cwd=server_cwd(transport.cwd),
        env={**plugin_env, **{name: expand(value) for name, value in transport.env.items()}},
    )


def _provided_tool_definition_from_agent_tool(
    tool: ToolDefinition,
) -> ProvidedToolDefinition:
    namespace = tool.namespace or _DEFAULT_TOOL_NAMESPACE
    return ProvidedToolDefinition(
        key=ProvidedToolKey(namespace=namespace, name=tool.name),
        description=tool.description,
        input_schema=tool.input_schema,
        output_schema=tool.output_schema or None,
        model_access=tool.model_access,
        binding=CapabilityBindingReference(id=tool.binding_reference.id),
        annotations=tool.annotations,
        required_session_input_ids=list(tool.required_session_input_ids),
    )


def _hook_definition_from_agent_hook(hook: HookDefinition) -> HarnessHookDefinition:
    return HarnessHookDefinition(
        id=hook.name,
        point=_hook_point_from_agent_hook(hook.type),
        matcher=_hook_matcher_from_agent_hook(hook.matcher),
        binding=CapabilityBindingReference(id=hook.binding_reference.id),
        required_session_input_ids=list(hook.required_session_input_ids),
    )


def _mcp_source_from_agent_mcp(
    name: str,
    config: AgentMcpSourceConfiguration,
) -> McpSourceConfiguration:
    if isinstance(config, AgentMcpHostSourceConfiguration):
        return McpHostSourceConfiguration(
            id=config.id or name,
            name=config.name or name,
            namespace=config.namespace or name,
            source_ref=config.source_ref or name,
            model_access=config.model_access,
            disabled_tools=list(config.disabled_tools),
            tool_model_access=dict(config.tool_model_access),
            startup_timeout_seconds=config.startup_timeout_seconds,
            tool_timeout_seconds=config.tool_timeout_seconds,
        )

    if isinstance(config, AgentMcpStdioSourceConfiguration):
        if not stdio_mcp_allowed():
            raise AgentConfigurationError(
                f"stdio MCP source {name!r} is not enabled on this Runtime: stdio MCP support is "
                f"incomplete, and the operator must set {ALLOW_STDIO_MCP_ENV}=1 to enable it"
            )
        return McpStdioSourceConfiguration(
            id=config.id or name,
            name=config.name or name,
            namespace=config.namespace or name,
            command=config.command,
            args=list(config.args),
            cwd=config.cwd,
            env=dict(config.env),
            model_access=config.model_access,
            disabled_tools=list(config.disabled_tools),
            tool_model_access=dict(config.tool_model_access),
            startup_timeout_seconds=config.startup_timeout_seconds,
            tool_timeout_seconds=config.tool_timeout_seconds,
        )
    if isinstance(config, AgentMcpHttpSourceConfiguration):
        return McpHttpSourceConfiguration(
            id=config.id or name,
            name=config.name or name,
            namespace=config.namespace or name,
            url=config.url,
            auth_header_env_vars=dict(config.auth_header_env_vars),
            model_access=config.model_access,
            disabled_tools=list(config.disabled_tools),
            tool_model_access=dict(config.tool_model_access),
            startup_timeout_seconds=config.startup_timeout_seconds,
            tool_timeout_seconds=config.tool_timeout_seconds,
        )
    raise AgentConfigurationError(f"unsupported MCP source configuration for {name!r}")


def connector_configuration_from_agent_config(
    agent_config: AgentHarnessState,
) -> MistralConnectorConfiguration | None:
    """The connector part of `build_capability_configuration_from_agent_config`, built alone."""

    if agent_config.connectors is None:
        return None
    selection = agent_config.connectors.selection
    if isinstance(selection, AgentConnectorAllSelection):
        runtime_selection = ConnectorAllSelection()
    elif isinstance(selection, AgentConnectorAllowlistSelection):
        runtime_selection = ConnectorAllowlistSelection(connector_ids=list(selection.connector_ids))
    else:
        raise AgentConfigurationError("unsupported connector selection")
    return MistralConnectorConfiguration(
        selection=runtime_selection,
        credential_names=dict(agent_config.connectors.credential_names),
        authentication=agent_config.connectors.authentication,
        execution_identity=agent_config.connectors.execution_identity,
        tool_model_access={
            connector_id: dict(tools)
            for connector_id, tools in agent_config.connectors.tool_model_access.items()
        },
    )


def _skill_source_from_agent_source(
    source: AgentLocalSkillSourceConfiguration | AgentRegistrySkillSourceConfiguration,
) -> SkillSourceConfiguration:
    if isinstance(source, AgentLocalSkillSourceConfiguration):
        return LocalSkillSource(
            files=[
                SkillSourceFile(path=file.path, content_base64=file.content_base64)
                for file in source.files
            ]
        )
    if isinstance(source, AgentRegistrySkillSourceConfiguration):
        return RegistrySkillSource(id=source.id, version=source.version)
    raise AssertionError(f"unsupported skill source: {source!r}")


def _hook_point_from_agent_hook(hook_type: str) -> core_protocol.HookPoint:
    if hook_type in {
        "pre_agent_turn",
        "pre_llm_call",
        "post_llm_call",
        "post_compaction",
        "post_agent_turn",
        "pre_tool_call",
        "post_tool_call",
    }:
        return cast(core_protocol.HookPoint, hook_type)
    if hook_type in {"pre_mcp_tool_call", "pre_client_tool_call"}:
        return "pre_tool_call"
    if hook_type in {"post_mcp_tool_call", "post_client_tool_call"}:
        return "post_tool_call"
    raise AgentConfigurationError(f"unsupported Hook type {hook_type!r}")


def _hook_matcher_from_agent_hook(
    matcher: AgentHookMatcher,
) -> HarnessHookMatcher:
    if isinstance(matcher, AgentAlwaysHookMatcher):
        return AlwaysHookMatcher()
    if isinstance(matcher, AgentToolNameHookMatcher):
        return ToolNameHookMatcher(tool_names=matcher.tool_names)
    raise AssertionError(f"unsupported Hook matcher: {matcher!r}")


__all__ = [
    "agent_bash_max_timeout",
    "AGENT_BASH_MAX_TIMEOUT_SETTING",
    "agent_bash_timeout",
    "agent_large_output",
    "agent_sandbox_transport",
    "build_capability_configuration_from_agent_config",
    "build_harness_config_from_agent_config",
    "connector_configuration_from_agent_config",
    "held_to_image_limit",
]
