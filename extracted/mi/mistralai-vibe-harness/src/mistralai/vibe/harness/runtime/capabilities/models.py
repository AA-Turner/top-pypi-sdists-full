"""Serializable configuration and prepared state for host-provided capabilities."""

import json
from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING, Annotated, Literal, Self, assert_never

from pydantic import (
    AfterValidator,
    BeforeValidator,
    ConfigDict,
    Field,
    JsonValue,
    StringConstraints,
    model_validator,
)
from pydantic.alias_generators import to_camel
from pydantic_core import to_json

from ...app_server.session.models import content as session_content
from ...app_server.session.models.common import ToolKind
from ...app_server.session.models.configuration import (
    BuiltinsConfig,
    PluginSourceDefinition,
    SandboxAccess,
    ToolAnnotations,
)
from ...app_server.session.models.history import NoticeLevel
from ...core import protocol as core_protocol
from ...session_values import PositiveFiniteSeconds, UnknownValue
from ..content import to_core_content
from ..logging import get_logger
from ..model import RuntimeModel
from .file_pointers import FileInputPointer
from .skills import SkillSnapshot, SkillSourceConfiguration

logger = get_logger(__name__)

# Validated as objects, not node by node: see core_protocol.JsonPassthroughObject.
type JsonSchema = core_protocol.JsonPassthroughObject
type ModelAccess = Literal["direct", "programmatic", "both"]


class CapabilityBindingReference(RuntimeModel):
    """Serializable identity used by a Host to recover one live handler."""

    id: Annotated[str, Field(min_length=1)]


class ProvidedToolNamespaceOwner(RuntimeModel):
    """Serializable identity of the namespace source."""

    type: Annotated[str, Field(min_length=1, description="The type of namespace source.")]
    key: Annotated[str, Field(min_length=1, description="The namespace identifier.")]


class ProvidedToolKey(RuntimeModel):
    """Stable namespace and name used for tool grouping and execution routing."""

    namespace: Annotated[str, Field(min_length=1)]
    name: Annotated[str, Field(min_length=1)]

    @property
    def qualified_name(self) -> str:
        return f"{self.namespace}.{self.name}"


class ProvidedToolDefinition(RuntimeModel):
    key: ProvidedToolKey
    description: str = ""
    input_schema: JsonSchema = Field(default_factory=dict)
    output_schema: JsonSchema | None = None
    model_access: ModelAccess = "programmatic"
    direct_name: str | None = Field(default=None, exclude_if=lambda value: value is None)
    """The function name a direct tool has in the model's flat tool list. None means
    `key.name`. The stable ID stays `key.qualified_name`, so permission rules and
    hooks match the same tool whatever its model access."""
    binding: CapabilityBindingReference
    running_annotations: dict[str, JsonValue] = Field(default_factory=dict)
    annotations: ToolAnnotations | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
    )
    """The hints the tool's source gives: an agent config tool's as written, ``{}`` included;
    an MCP tool's known hints, None when it has none. Saved as released builds save them.
    Approvals and Hooks read them through the route's ``declared_annotations``."""
    namespace_owner: ProvidedToolNamespaceOwner = Field(
        default_factory=lambda: ProvidedToolNamespaceOwner(type="direct", key="client")
    )
    required_session_input_ids: list[str] = Field(default_factory=list)
    file_input: FileInputPointer | None = Field(
        default=None, exclude_if=lambda value: value is None
    )

    @property
    def direct_function_name(self) -> str:
        return self.direct_name or self.key.name


class AlwaysHookMatcher(RuntimeModel):
    type: Literal["always"] = "always"


class ToolNameHookMatcher(RuntimeModel):
    type: Literal["tool_names"] = "tool_names"
    tool_names: Annotated[list[str], Field(min_length=1)]


type HarnessHookMatcher = Annotated[
    AlwaysHookMatcher | ToolNameHookMatcher,
    Field(discriminator="type"),
]


class HarnessHookDefinition(RuntimeModel):
    id: Annotated[str, Field(min_length=1)]
    point: core_protocol.HookPoint
    matcher: HarnessHookMatcher = Field(default_factory=AlwaysHookMatcher)
    binding: CapabilityBindingReference
    required_session_input_ids: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_matcher(self) -> Self:
        tool_points = {"pre_tool_call", "post_tool_call"}
        if self.point not in tool_points and not isinstance(self.matcher, AlwaysHookMatcher):
            raise ValueError(f"{self.point} Hooks must use the always matcher")
        return self


class McpHttpSourceConfiguration(RuntimeModel):
    """One HTTP MCP catalog whose credentials are resolved by the Host."""

    transport: Literal["http"] = "http"
    id: Annotated[str, Field(min_length=1)]
    name: Annotated[str, Field(min_length=1)]
    namespace: Annotated[str, Field(min_length=1)]
    url: Annotated[str, Field(min_length=1)]
    auth_header_env_vars: dict[str, str] = Field(default_factory=dict)
    model_access: ModelAccess = "programmatic"
    disabled_tools: list[str] = Field(default_factory=list)
    tool_model_access: dict[str, ModelAccess] = Field(
        default_factory=dict, exclude_if=lambda value: not value
    )
    """Tool name to the model access of that tool, over `model_access`. Left out when empty, so
    every source reads as before."""
    startup_timeout_seconds: PositiveFiniteSeconds = 30.0
    tool_timeout_seconds: PositiveFiniteSeconds = 300.0

    @property
    def namespace_owner_key(self) -> str:
        return self.url

    @property
    def _listing_inputs_key(self) -> tuple[object, ...]:
        """Inputs that affect this source's saved tool listing.

        ``auth_header_env_vars`` compares configured environment variable names, not their
        runtime values: rotating a variable's value without changing the configuration reuses
        the saved listing until the source is explicitly listed again. Non-listing fields
        (``namespace``, ``model_access``, and timeouts) are excluded because preparing from a
        saved catalog re-applies them. The names in ``tool_model_access`` are
        included: only a fresh listing tells which of them the server does not list.
        """
        return (
            self.transport,
            self.id,
            self.name,
            frozenset(self.disabled_tools),
            frozenset(self.tool_model_access),
            self.url,
            tuple(sorted(self.auth_header_env_vars.items())),
        )


class McpIntegrationMetadata(RuntimeModel):
    """Display identity of the connector owning an MCP tool route."""

    id: Annotated[str, Field(min_length=1)]
    name: Annotated[str, Field(min_length=1)]
    display_name: str | None = None
    icon_url: str | None = None


class McpHostSourceConfiguration(RuntimeModel):
    """One MCP catalog addressed through a Host-owned source reference."""

    transport: Literal["host"] = "host"
    id: Annotated[str, Field(min_length=1)]
    name: Annotated[str, Field(min_length=1)]
    namespace: Annotated[str, Field(min_length=1)]
    source_ref: Annotated[str, Field(min_length=1)]
    model_access: ModelAccess = "programmatic"
    disabled_tools: list[str] = Field(default_factory=list)
    tool_model_access: dict[str, ModelAccess] = Field(
        default_factory=dict, exclude_if=lambda value: not value
    )
    """Tool name to the model access of that tool, over `model_access`. Left out when empty, so
    every source reads as before."""
    enabled_tools: list[str] | None = Field(default=None, exclude_if=lambda value: value is None)
    """The only tools the source mounts, when set: a connector a plugin added mounts only the
    tools its `connectors.json` declares. Left out when unset, so every source reads as before."""
    mcp_app_connector_id: Annotated[str | None, Field(min_length=1)] = None
    integration: McpIntegrationMetadata | None = None
    startup_timeout_seconds: PositiveFiniteSeconds = 30.0
    tool_timeout_seconds: PositiveFiniteSeconds = 300.0

    @property
    def namespace_owner_key(self) -> str:
        return self.source_ref

    @property
    def _listing_inputs_key(self) -> None:
        """Host-owned sources are never reused from a prior listing on refresh."""
        return None


PLUGINS_ROOT = "/plugins"
"""Sandbox path every mounted plugin lives under, at `<name>/<version>`. Outside the workdir, as
the SDK's skills are, so nothing the model does in its workspace changes a plugin."""


PLUGIN_DATA_ROOT = "/plugin-data"
"""Sandbox path of the folders plugins may write to, one per plugin name, kept across versions."""

PLUGIN_VARIABLES: frozenset[str] = frozenset({"PLUGIN_ROOT", "PLUGIN_DATA"})
"""The `${VARIABLE}`s the Runtime expands in a plugin server's configuration, and sets in its
environment: the plugin's mounted root and its data folder."""

STREAMABLE_HTTP_BRIDGE_INTERPRETER = "python3"
"""What runs the bridge of a plugin's Streamable HTTP server in the sandbox: the bridge needs only
Python 3's standard library."""

PLUGIN_SERVER_IDLE_SECONDS = 300.0
"""How long a Session stays idle before its plugins' stdio servers stop. A server starts again at
its next tool call."""


def plugin_root(name: str, version: str) -> str:
    """The sandbox folder the plugin `name` at `version` is mounted in."""
    return f"{PLUGINS_ROOT}/{name}/{version}"


def plugin_data_root(name: str) -> str:
    """The sandbox folder the plugin `name` may write to: its `${PLUGIN_DATA}`."""
    return f"{PLUGIN_DATA_ROOT}/{name}"


class PluginMountTarget(RuntimeModel):
    """What the Host mounts for one plugin version, and where.

    `mount_ref` is the Host's own reference to the files; the Runtime passes it back as it got
    it. A mount is idempotent: mounting a plugin already in place changes nothing.
    """

    name: Annotated[str, Field(min_length=1)]
    version: Annotated[str, Field(min_length=1)]
    mount_ref: Annotated[str, Field(min_length=1)]

    @property
    def root(self) -> str:
        return plugin_root(self.name, self.version)


class McpStdioSourceConfiguration(RuntimeModel):
    """One stdio MCP catalog discovered through a retained sandbox child process.

    `env` is added to the process environment. It travels in activity inputs, so it is kept in
    the durable host's history: it must hold no secret until a payload codec encrypts them.
    """

    transport: Literal["stdio"] = "stdio"
    id: Annotated[str, Field(min_length=1)]
    name: Annotated[str, Field(min_length=1)]
    namespace: Annotated[str, Field(min_length=1)]
    command: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    args: list[str] = Field(default_factory=list)
    cwd: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)] | None = None
    # Left out when empty, so a source without it keeps the shape an older reader accepts.
    env: dict[str, str] = Field(default_factory=dict, exclude_if=lambda env: not env)
    model_access: ModelAccess = "programmatic"
    disabled_tools: list[str] = Field(default_factory=list)
    tool_model_access: dict[str, ModelAccess] = Field(
        default_factory=dict, exclude_if=lambda value: not value
    )
    """Tool name to the model access of that tool, over `model_access`. Left out when empty, so
    every source reads as before."""
    startup_timeout_seconds: PositiveFiniteSeconds = 30.0
    tool_timeout_seconds: PositiveFiniteSeconds = 300.0
    # The plugin whose server this is: the Host mounts it before it starts the process. Left
    # out when unset, so a source without it keeps the shape an older reader accepts.
    plugin: PluginMountTarget | None = Field(default=None, exclude_if=lambda value: value is None)
    # Set for a plugin's Streamable HTTP server: the process is the Runtime's bridge, run by
    # `command` (a Python 3 interpreter), which relays each line to the URL in `args[0]` with
    # the headers in `env`. The Host adds the bridge's source when it starts the process, so the
    # configuration, which activity inputs carry, holds only this mark.
    bridge: Literal["streamable-http"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )

    @property
    def namespace_owner_key(self) -> str:
        # The servers of one plugin share its namespace.
        if self.plugin is not None:
            return f"plugin:{self.plugin.name}"
        return json.dumps([self.command, self.args, self.cwd])

    @property
    def process_key(self) -> str:
        """What the server process runs: a source whose key changes needs a new process.

        A process belongs to one source: its start identity holds the source ID with this
        key's fingerprint, so compare sources by ID and key together, never by key alone.
        `env` changes the process, so it is in the key, but not in the namespace owner key:
        the tools keep their names. Tool selection and timeouts are not in it.
        """
        key: list[object] = [self.command, self.args, self.cwd, sorted(self.env.items())]
        if self.bridge is not None:
            # Left out when unset, so a stdio server keeps its key, and its process, across a
            # deploy.
            key.append(self.bridge)
        return json.dumps(key, separators=(",", ":"))

    @property
    def _listing_inputs_key(self) -> tuple[object, ...]:
        """Inputs that affect this source's saved tool listing.

        ``process_key`` covers ``command``, ``args``, ``cwd``, ``env``, and ``bridge``;
        ``plugin`` covers the mounted plugin target. Non-listing fields (``namespace``,
        ``model_access``, and timeouts) are excluded because preparing from a saved catalog
        re-applies them. The names in ``tool_model_access`` are
        included: only a fresh listing tells which of them the server does not list.
        """
        return (
            self.transport,
            self.id,
            self.name,
            frozenset(self.disabled_tools),
            frozenset(self.tool_model_access),
            self.process_key,
            None
            if self.plugin is None
            else (self.plugin.name, self.plugin.version, self.plugin.mount_ref),
        )


type McpSourceConfiguration = Annotated[
    McpHttpSourceConfiguration | McpHostSourceConfiguration | McpStdioSourceConfiguration,
    Field(discriminator="transport"),
]


class McpToolCallSucceeded(core_protocol.UnsetStructuredContentOmitted, RuntimeModel):
    """A tool call's result.

    The MCP hosts set `structured_content` only when the server sent it. It also stays unset
    when the result cap dropped it as a copy of the text. Unset, Core parses the text, so code
    still gets the JSON value of a JSON text.
    """

    type: Literal["mcp_tool_succeeded"] = "mcp_tool_succeeded"
    content: list[core_protocol.ContentBlock] = Field(default_factory=list)
    structured_content: JsonValue = None
    metadata: dict[str, JsonValue] = Field(
        default_factory=dict, exclude_if=lambda metadata: not metadata
    )
    """The server's `_meta` for the result. Never shown to the model."""
    annotations: dict[str, JsonValue] = Field(default_factory=dict)
    mocked: bool = Field(default=False, exclude_if=lambda mocked: not mocked)
    """A replacement implementation, such as a test double, produced this result, not the tool."""
    duration_ms: Annotated[int, Field(ge=0)] | None = Field(default=None, exclude=True)
    """How long the call to the server ran, in milliseconds, set by the host that made it.
    Not serialized: the dynamic router's result carries it next to this one."""


class McpToolCallFailed(core_protocol.UnsetStructuredContentOmitted, RuntimeModel):
    type: Literal["mcp_tool_failed"] = "mcp_tool_failed"
    message: Annotated[str, Field(min_length=1)]
    content: list[core_protocol.ContentBlock] = Field(default_factory=list)
    structured_content: JsonValue = None
    annotations: dict[str, JsonValue] = Field(default_factory=dict)
    fail_turn: bool = Field(default=False, exclude_if=lambda fail_turn: not fail_turn)
    """End the turn Failed with ``message`` instead of failing the call, as
    ``CapabilityInvocationFailed`` does. A host sets it for a call it answers itself, such as a mock
    whose agent uses ``tool_errors="raise"``; a server's failure never sets it."""
    mocked: bool = Field(default=False, exclude_if=lambda mocked: not mocked)
    """A replacement implementation, such as a test double, produced this result, not the tool."""
    duration_ms: Annotated[int, Field(ge=0)] | None = Field(default=None, exclude=True)
    """How long the call to the server ran, in milliseconds, set by the host that made it.
    Not serialized: the dynamic router's result carries it next to this one."""


type McpToolCallResult = Annotated[
    McpToolCallSucceeded | McpToolCallFailed,
    Field(discriminator="type"),
]


class ConnectorAllSelection(RuntimeModel):
    type: Literal["all"] = "all"


class ConnectorAllowlistSelection(RuntimeModel):
    type: Literal["allowlist"] = "allowlist"
    connector_ids: list[str]


type ConnectorSelection = Annotated[
    ConnectorAllSelection | ConnectorAllowlistSelection,
    Field(discriminator="type"),
]


class MistralConnectorConfiguration(RuntimeModel):
    """Typed connector selection and authentication policy."""

    selection: ConnectorSelection = Field(default_factory=ConnectorAllSelection)
    credential_names: dict[str, str] = Field(default_factory=dict)
    authentication: Literal["interactive", "existing_only"] = "interactive"
    execution_identity: Literal["auto", "deployment"] = "auto"
    plugin_connectors: list[str] = Field(default_factory=list, exclude_if=lambda value: not value)
    """The connector ids the Session's plugins declare (`connectors.json`), each once. The host
    adds the user's matching connectors to the selection, and marks their descriptors
    `declared_by_plugin`. Left out when empty, so a Session without them reads as before."""
    plugin_connector_tools: dict[str, list[str]] = Field(
        default_factory=dict, exclude_if=lambda value: not value
    )
    """The tools the Session's plugins declare for each id of `plugin_connectors`: the union
    across plugins. A connector the host adds for a plugin mounts only those tools."""
    tool_model_access: dict[str, dict[str, ModelAccess]] = Field(
        default_factory=dict, exclude_if=lambda value: not value
    )
    """Connector id to the model access of each tool it names. A connector's other tools are
    programmatic. Left out when empty, so a Session without it reads as before."""


type MistralConnectorStatus = Literal[
    "unsupported", "unavailable", "unauthenticated", "authenticated"
]


class MistralConnectorDescriptor(RuntimeModel):
    id: Annotated[str, Field(min_length=1)]
    name: Annotated[str, Field(min_length=1)]
    status: MistralConnectorStatus
    mcp_source: McpSourceConfiguration | None = None
    auth_only: bool = Field(default=False, exclude_if=lambda value: not value)
    """The connector gives credentials the Session's commands use, such as a Git provider's, and
    no MCP tools, so it never carries an MCP source."""
    unsupported_reason: Annotated[str, Field(min_length=1)] | None = None
    unavailable_reason: Annotated[str, Field(min_length=1)] | None = Field(
        default=None, exclude_if=lambda reason: reason is None
    )
    tool_catalog: "McpToolCatalog | None" = Field(
        default=None, exclude_if=lambda catalog: catalog is None
    )
    """The MCP source's tools, when the host learned them while listing the connector. The
    Runtime prepares the source from it instead of asking the host to list its tools again,
    and keeps it out of the connector snapshot: the source's own snapshot holds the tools."""
    declared_by_plugin: bool = Field(default=False, exclude_if=lambda value: not value)
    """The host listed the connector because a plugin of the Session declares it
    (`MistralConnectorConfiguration.plugin_connectors`), not because the selection names it."""

    @property
    def mcp_failed(self) -> bool:
        """Whether the MCP interface failed, independently of HTTP authentication."""

        return not self.auth_only and self.status in {"unavailable", "unsupported"}

    @model_validator(mode="before")
    @classmethod
    def read_legacy_authenticated_flag(cls, data: object) -> object:
        """Accept descriptors persisted before the status field replaced the boolean.

        Snapshots are retained per capability revision and replayed on resume, so a session that
        started on the previous shape must still rebind after a deploy.
        """

        if not isinstance(data, dict) or "status" in data:
            return data
        legacy = data.get("authenticated")
        if not isinstance(legacy, bool):
            return data
        promoted = {key: value for key, value in data.items() if key != "authenticated"}
        promoted["status"] = "authenticated" if legacy else "unauthenticated"
        return promoted

    @model_validator(mode="after")
    def validate_connector_state(self) -> Self:
        if self.auth_only and self.mcp_source is not None:
            raise ValueError("an authentication-only connector cannot carry an MCP source")
        if self.tool_catalog is not None and self.mcp_source is None:
            raise ValueError("only a connector with an MCP source carries a tool catalog")
        if self.status == "unsupported":
            # Distinct from "not authenticated yet": the connector cannot serve MCP at all, so no
            # credential would make it callable and no authentication may be offered for it.
            if self.mcp_source is not None:
                raise ValueError("an unsupported connector cannot carry an MCP source")
            if self.unsupported_reason is None:
                raise ValueError("an unsupported connector requires a reason")
            if self.unavailable_reason is not None:
                raise ValueError("an unsupported connector carries no unavailable reason")
            return self
        if self.unsupported_reason is not None:
            raise ValueError("only an unsupported connector carries an unsupported reason")
        if self.status == "unavailable":
            # A connector the host could not describe right now, such as a rate limit that
            # outlasted the retries. Unlike "unsupported", it can recover in this Session, so
            # the Runtime lists it again at later Turn starts.
            if self.mcp_source is not None:
                raise ValueError("an unavailable connector cannot carry an MCP source")
            if self.unavailable_reason is None:
                raise ValueError("an unavailable connector requires a reason")
            return self
        if self.unavailable_reason is not None:
            raise ValueError("only an unavailable connector carries an unavailable reason")
        if self.status == "authenticated" and self.mcp_source is None and not self.auth_only:
            raise ValueError("an authenticated connector requires an MCP source")
        if self.status == "unauthenticated" and self.mcp_source is not None:
            raise ValueError("an unauthenticated connector cannot carry an MCP source")
        return self


class PluginMcpServerConfiguration(RuntimeModel):
    """One MCP server of a plugin, and the tools its build-time manifest lists."""

    source: McpStdioSourceConfiguration
    catalog: "McpToolCatalog"


class PluginCapabilityConfiguration(RuntimeModel):
    """One plugin the Session has on: its skills and MCP servers, pinned to one version.

    Skill paths are absolute sandbox paths under the plugin's root. The model sees the plugin
    as one Core plugin context; the Host mounts its files at the first use.
    """

    target: PluginMountTarget
    description: str = ""
    skills: list[core_protocol.SkillDefinition] = Field(default_factory=list)
    mcp_servers: list[PluginMcpServerConfiguration] = Field(default_factory=list)
    # Where the sandbox's commands find the plugin's files, once the Runtime located them: a
    # sandbox may move every files root, as a managed sandbox does. Unset, `target.root`.
    located_root: str | None = None
    # The connector ids its `connectors.json` declares. Left out when empty, so a
    # materialization saved before connectors reads the same.
    connectors: list[str] = Field(default_factory=list, exclude_if=lambda value: not value)
    # The tools it declares for each of `connectors`. Left out when empty, as `connectors`.
    connector_tools: dict[str, list[str]] = Field(
        default_factory=dict, exclude_if=lambda value: not value
    )

    @property
    def name(self) -> str:
        return self.target.name

    @property
    def root(self) -> str:
        return self.located_root or self.target.root


class CapabilityConfiguration(RuntimeModel):
    """Runtime-private declarations derived by hosts from AgentConfig."""

    provided_tools: list[ProvidedToolDefinition] = Field(default_factory=list)
    guardrails: list[HarnessHookDefinition] = Field(
        default_factory=list,
        exclude_if=lambda value: not value,
    )
    hooks: list[HarnessHookDefinition] = Field(default_factory=list)
    mcps: list[McpSourceConfiguration] = Field(default_factory=list)
    connectors: MistralConnectorConfiguration | None = None
    skill_sources: list[SkillSourceConfiguration] = Field(default_factory=list)
    builtins: BuiltinsConfig = Field(default_factory=BuiltinsConfig)
    sandbox_access: SandboxAccess | None = None
    # Left out when empty, so a materialization saved before plugins reads the same.
    plugins: list[PluginCapabilityConfiguration] = Field(
        default_factory=list, exclude_if=lambda value: not value
    )
    # Plugins the Host lists at the Session's start, such as the AI Registry's.
    plugin_sources: list[PluginSourceDefinition] = Field(
        default_factory=list, exclude_if=lambda value: not value
    )
    # A revision with another key lists `plugin_sources` again, even when they are the same.
    plugin_listing_key: str = Field(default="", exclude_if=lambda value: value == "")
    # The names of the `plugins` that the listing of `plugin_sources` gave: a later revision
    # with the same sources and key keeps them, pinned, rather than listing again.
    listed_plugins: list[str] = Field(default_factory=list, exclude_if=lambda value: not value)
    # Keeps only the plugins with these names, declared or listed; None keeps them all.
    plugin_names: list[str] | None = Field(default=None, exclude_if=lambda value: value is None)

    @model_validator(mode="before")
    @classmethod
    def drop_legacy_flags(cls, data: object) -> object:
        """Accept configurations persisted before built-ins replaced the flag list.

        Materializations are retained per capability revision and replayed on resume. A
        restored AgentConfig with a non-empty flag list fails before this state is read.
        """

        if not isinstance(data, dict) or "flags" not in data:
            return data
        return {key: value for key, value in data.items() if key != "flags"}


def mcp_tool_binding_id(source_id: str, tool_name: str) -> str:
    """The binding of the tool ``tool_name`` that the MCP source ``source_id`` lists."""
    return f"mcp:{source_id}:{tool_name}"


# A listed tool field other than the declared ones is kept up to this size of JSON, so a
# server's large icons (data: URIs) or vendor fields do not grow every checkpoint and approval.
# Dropped annotations leave MCP's default hints, which assume the worst.
MAX_KEPT_TOOL_FIELD_BYTES = 32 * 1024


def json_size(value: object) -> int:
    """The size in bytes of ``value`` written as compact JSON."""
    return len(to_json(value, fallback=repr))


class McpRemoteToolDefinition(RuntimeModel):
    """One tool as an MCP server or the connectors service lists it, read and written by MCP's
    names as aliases: ``inputSchema`` for ``input_schema``, ``_meta`` for ``meta``.

    The Runtime reads the name, description, schemas and ``_meta``. Every other field the server
    lists stays in ``model_extra`` as listed, such as ``title`` or ``annotations``, with fields that
    MCP adds later too, unless its JSON is over ``MAX_KEPT_TOOL_FIELD_BYTES``: such a field is
    dropped, with a warning. A null is a field the server leaves out, as MCP's own clients read it.
    ``model_dump(mode="json", by_alias=True, exclude_none=True)`` gives back the whole tool.
    """

    # A listed tool reads by its MCP names and by its snake_case names, which some connector
    # answers use. It writes the snake_case names by default, as the local session journal does,
    # and MCP's names with by_alias, as the Workflows payload converter does. Unlike other Runtime
    # values, it keeps the fields it does not declare.
    model_config = ConfigDict(
        extra="allow", alias_generator=to_camel, validate_by_name=True, validate_by_alias=True
    )
    # Pydantic's way to validate the undeclared fields as JSON, which pyright reads as an override.
    __pydantic_extra__: dict[str, JsonValue] = Field(init=False)  # pyright: ignore[reportIncompatibleVariableOverride]

    name: Annotated[str, Field(min_length=1)]
    description: str = Field(default="", exclude_if=lambda value: not value)
    meta: core_protocol.JsonPassthroughObject | None = Field(
        default=None, validation_alias="_meta", serialization_alias="_meta"
    )
    input_schema: JsonSchema = Field(default_factory=dict)
    output_schema: JsonSchema | None = None

    @model_validator(mode="before")
    @classmethod
    def _read_listed_fields(cls, data: object) -> object:
        # A null is a field the server leaves out. Snapshots that held the undeclared fields in
        # "other_fields" read them as listed fields. A tool that lists a field by both names is
        # read by MCP's name, and the snake_case one is dropped, not kept as an extra field. An
        # undeclared field over MAX_KEPT_TOOL_FIELD_BYTES is dropped.
        if not isinstance(data, dict):
            return data
        saved = data.get("other_fields")
        fields = {
            field: value
            for field, value in {**(saved if isinstance(saved, dict) else {}), **data}.items()
            if field != "other_fields" and value is not None
        }
        declared: set[str] = set()
        for name, info in cls.model_fields.items():
            mcp_name = info.validation_alias or info.alias
            if mcp_name != name and mcp_name in fields:
                fields.pop(name, None)
            declared.update(key for key in (name, mcp_name) if isinstance(key, str))
        for field in [field for field in fields if field not in declared]:
            size = json_size(fields[field])
            if size > MAX_KEPT_TOOL_FIELD_BYTES:
                del fields[field]
                logger.warning(
                    "mcp_tool_listed_field_dropped",
                    tool=fields.get("name"),
                    field=field,
                    size=size,
                    limit=MAX_KEPT_TOOL_FIELD_BYTES,
                )
        return fields


type ConnectorNoticeStatus = Literal["unsupported", "unavailable", "unauthenticated"]


class ConnectorNoticeDetails(RuntimeModel):
    """The connector a notice is about, for clients that act on it rather than show it."""

    connector: Annotated[str, Field(min_length=1)]
    status: ConnectorNoticeStatus
    reason: str | None = None


MCP_INSTRUCTIONS_MAX_CHARS = 4_000
_MCP_INSTRUCTIONS_TRUNCATED = "\n[Instructions truncated.]"


def _bound_mcp_instructions(value: str | None) -> str | None:
    """Drop blank instructions and cut long ones to `MCP_INSTRUCTIONS_MAX_CHARS`.

    The cut text ends with a marker and still fits the limit, so bounding it again leaves
    it unchanged.
    """

    if value is None or not value.strip():
        return None
    value = value.strip()
    if len(value) <= MCP_INSTRUCTIONS_MAX_CHARS:
        return value
    kept = MCP_INSTRUCTIONS_MAX_CHARS - len(_MCP_INSTRUCTIONS_TRUNCATED)
    return value[:kept] + _MCP_INSTRUCTIONS_TRUNCATED


type McpInstructions = Annotated[str | None, AfterValidator(_bound_mcp_instructions)]
"""An MCP server's `initialize` instructions, bounded on validation, so no model that holds
them can put an oversized value in a Workflow activity result, a snapshot, or the Core
configuration."""


class McpToolCatalog(RuntimeModel):
    """One MCP source's tools and the instructions its server returned at `initialize`."""

    tools: list[McpRemoteToolDefinition] = Field(default_factory=list)
    instructions: McpInstructions = Field(default=None, exclude_if=lambda value: value is None)


class CapabilitySourceNotice(RuntimeModel):
    """Safe public and model-visible text retained for one failed source."""

    source_id: str
    public_message: str
    context_message: str
    # Omitted when unset: materializations are replayed on resume, so the field stays
    # absent for notices that have no connector.
    connector: ConnectorNoticeDetails | None = Field(
        default=None, exclude_if=lambda connector: connector is None
    )
    # Why an MCP source failed, such as "credential_rejected", when the Host said. A string, not
    # a closed set, so a reason added by a later release still loads here; omitted when unset,
    # as `connector` is.
    reason: str | None = Field(default=None, exclude_if=lambda reason: reason is None)


TOOL_SCHEMA_NOT_OBJECT = "tool_schema_not_object"
"""The reason of the notice for a listed source whose tools the Runtime left out because their
input schema's type is not ``object``. The source works, so it is not listed again."""

DECLARED_TOOLS_NOT_FOUND = "declared_tools_not_found"
"""The reason of the notice for a listed source whose `enabled_tools` or `tool_model_access` name
tools its catalog does not list, such as a plugin's `connectors.json` after a rename. The source
works, so it is not listed again."""


class McpSourceSnapshot(RuntimeModel):
    type: Literal["mcp"] = "mcp"
    status: Literal["succeeded"] = "succeeded"
    source: McpSourceConfiguration
    tools: list[McpRemoteToolDefinition] = Field(default_factory=list)
    instructions: McpInstructions = Field(default=None, exclude_if=lambda value: value is None)
    """The server's `initialize` instructions, kept so a later revision prepared from this
    snapshot still describes the source's tool group."""

    @property
    def catalog(self) -> McpToolCatalog:
        return McpToolCatalog(tools=self.tools, instructions=self.instructions)


class FailedMcpSourceSnapshot(RuntimeModel):
    type: Literal["mcp"] = "mcp"
    status: Literal["failed"] = "failed"
    source: McpSourceConfiguration
    failure_code: Annotated[str, Field(min_length=1)]


type McpSourceSnapshotResult = Annotated[
    McpSourceSnapshot | FailedMcpSourceSnapshot,
    Field(discriminator="status"),
]


class MistralConnectorCatalog(RuntimeModel):
    """Resolved connectors and the independent MCP discovery outcome."""

    connectors: list[MistralConnectorDescriptor]
    mcp_catalog_status: Literal["available", "unavailable"] = "available"

    @classmethod
    def from_listing(cls, listing: object) -> Self:
        """Normalize legacy list-returning hosts at the Runtime boundary."""

        if isinstance(listing, cls):
            return listing
        return cls.model_validate({"connectors": listing})


class MistralConnectorSourceSnapshot(RuntimeModel):
    type: Literal["mistral_connectors"] = "mistral_connectors"
    status: Literal["succeeded"] = "succeeded"
    configuration: MistralConnectorConfiguration
    connectors: list[MistralConnectorDescriptor] = Field(default_factory=list)
    catalog_unavailable: bool = Field(default=False, exclude_if=lambda value: not value)

    def http_credential_identities(self) -> dict[str, str]:
        """Identity context for this snapshot's declared HTTP credentials."""

        return {
            f"http_credential:{connector.id}": (
                f"The HTTP credential binding uses connector {connector.name!r} "
                f"with connector ID {connector.id!r}. It adds no MCP tools."
            )
            for connector in self.connectors
            if connector.auth_only
        }

    def recovery_context(self) -> dict[str, str]:
        """Available sources, without letting HTTP auth hide a failed MCP interface."""

        failed_mcp_ids = {connector.id for connector in self.connectors if connector.mcp_failed}
        healthy: dict[str, str] = (
            {}
            if self.catalog_unavailable
            else {self.type: "Connector information is available again."}
        )

        for connector in self.connectors:
            if connector.status != "authenticated":
                continue
            if connector.auth_only and connector.id in failed_mcp_ids:
                continue

            source_id = f"{self.type}:{connector.id}"
            text = (
                f"Connector {connector.name!r} authentication is now available."
                if connector.auth_only
                else f"Connector {connector.name!r} tools are now available."
            )
            healthy[source_id] = f"{healthy[source_id]} {text}" if source_id in healthy else text

        return healthy

    def http_credential_recoveries(self, healthy: Mapping[str, str]) -> dict[str, str]:
        """Eligible HTTP context from the caller's ordered, merged healthy-source map."""

        return {
            source_id: healthy[source_id]
            for connector in self.connectors
            if connector.auth_only
            and connector.status == "authenticated"
            and (source_id := f"{self.type}:{connector.id}") in healthy
        }


class FailedMistralConnectorSourceSnapshot(RuntimeModel):
    type: Literal["mistral_connectors"] = "mistral_connectors"
    status: Literal["failed"] = "failed"
    configuration: MistralConnectorConfiguration
    failure_code: Annotated[str, Field(min_length=1)]


type MistralConnectorSourceSnapshotResult = Annotated[
    MistralConnectorSourceSnapshot | FailedMistralConnectorSourceSnapshot,
    Field(discriminator="status"),
]


type CapabilitySourceSnapshot = Annotated[
    McpSourceSnapshotResult | MistralConnectorSourceSnapshotResult,
    Field(discriminator="type"),
]


class ProvidedToolExecutionRoute(RuntimeModel):
    type: Literal["provided_tool"] = "provided_tool"
    tool: ProvidedToolKey
    binding: CapabilityBindingReference
    running_annotations: dict[str, JsonValue] = Field(default_factory=dict)
    annotations: ToolAnnotations | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
    )
    """The hints as the tool's definition holds them, saved as released builds save them.
    Approvals and Hooks read ``declared_annotations``."""
    required_session_input_ids: list[str] = Field(default_factory=list)
    file_input: FileInputPointer | None = Field(
        default=None, exclude_if=lambda value: value is None
    )

    @property
    def declared_annotations(self) -> ToolAnnotations | None:
        """The hints the tool declares, copied to each approval of it and each tool-call Hook
        invocation. None when it declares none: an empty hints object declares none, as for
        Agents SDK and MCP tools."""
        return None if self.annotations == ToolAnnotations() else self.annotations


class HookExecutionRoute(RuntimeModel):
    type: Literal["hook"] = "hook"
    hook_id: str
    point: core_protocol.HookPoint
    order: Annotated[int, Field(ge=0)]
    binding: CapabilityBindingReference
    required_session_input_ids: list[str] = Field(default_factory=list)


type ActionExecutionRoute = Annotated[
    ProvidedToolExecutionRoute | HookExecutionRoute,
    Field(discriminator="type"),
]


class SessionMaterialization(RuntimeModel):
    """Serializable Core configuration and routes pinned to one revision."""

    revision: Annotated[int, Field(ge=0)]
    configuration: CapabilityConfiguration
    core_capabilities: core_protocol.HarnessCapabilitySet
    # One Core plugin context per plugin the Session has on. Left out when empty, so a
    # materialization saved before plugins reads the same.
    core_plugins: list[core_protocol.PluginContextDefinition] = Field(
        default_factory=list, exclude_if=lambda value: not value
    )
    routes: dict[str, ActionExecutionRoute] = Field(default_factory=dict)
    source_snapshots: list[CapabilitySourceSnapshot] = Field(default_factory=list)
    source_notices: list[CapabilitySourceNotice] = Field(default_factory=list)
    skill_snapshot: SkillSnapshot = Field(default_factory=SkillSnapshot)
    skill_catalog_fingerprint: Annotated[str | None, Field(pattern=r"^[0-9a-f]{64}$")] = None
    namespace_owners: dict[str, ProvidedToolNamespaceOwner] = Field(default_factory=dict)
    # The kind of each namespace this revision keeps an owner for but no longer serves: a
    # refresh that drops a connector drops its snapshot, but its tools stay connector tools.
    # A namespace this revision serves takes its kind from the revision's sources.
    namespace_kinds: dict[str, ToolKind] = Field(default_factory=dict)

    def all_skills(self) -> list[core_protocol.SkillDefinition]:
        """The skills the model can read: the agent's, then each plugin's."""
        return core_protocol.catalog_skills(self.core_capabilities.skills, self.core_plugins)

    def plugin_for_path(self, path: str) -> PluginCapabilityConfiguration | None:
        """The plugin whose root, as the sandbox's commands see it, holds the file `path`."""
        for plugin in self.configuration.plugins:
            if path.startswith(f"{plugin.root}/"):
                return plugin
        return None

    def provided_tool_route(
        self, group_name: str, tool_name: str
    ) -> ProvidedToolExecutionRoute | None:
        route = self.routes.get(f"provided:{group_name}.{tool_name}")
        return route if isinstance(route, ProvidedToolExecutionRoute) else None

    def stdio_sources(self) -> list[McpStdioSourceConfiguration]:
        """The stdio MCP sources of this revision, those that failed to list included."""
        return [
            snapshot.source
            for snapshot in self.source_snapshots
            if isinstance(snapshot, McpSourceSnapshot | FailedMcpSourceSnapshot)
            and isinstance(snapshot.source, McpStdioSourceConfiguration)
        ]

    def listed_mcp_tool(
        self, binding: CapabilityBindingReference
    ) -> tuple[McpSourceConfiguration, McpRemoteToolDefinition] | None:
        """The MCP source and the tool it listed for ``binding``, as this revision saved them."""
        for snapshot in self.source_snapshots:
            if not isinstance(snapshot, McpSourceSnapshot):
                continue
            for tool in snapshot.tools:
                if mcp_tool_binding_id(snapshot.source.id, tool.name) == binding.id:
                    return snapshot.source, tool
        return None


class ProvidedToolInvocation(RuntimeModel):
    type: Literal["provided_tool"] = "provided_tool"
    action_id: str
    turn_id: str
    call_id: str
    tool: ProvidedToolKey
    arguments: dict[str, JsonValue] = Field(default_factory=dict)
    injected_session_inputs: dict[str, JsonValue] = Field(default_factory=dict)
    invocation_key: str | None = Field(default=None, exclude_if=lambda key: key is None)
    """A key the host drew once for this invocation and keeps for each run of it, such as an
    activity it runs again or a Workflow it replays: the callable keys the requests it sends on
    it. Omitted by a host that runs each invocation once."""


class CapabilityAbandonment(RuntimeModel):
    """Stable identity delivered after Core stops owning a pending Action."""

    type: Literal["provided_tool", "hook"]
    action_id: str
    turn_id: str
    binding_id: str


class HookNotice(RuntimeModel):
    """A display-only notice emitted by a Harness Hook."""

    level: NoticeLevel = "info"
    message: str
    details: JsonValue = None
    annotations: dict[str, JsonValue] = Field(default_factory=dict)


class HookInvocationBase(RuntimeModel):
    action_id: str
    """The ID of the Core action that runs the Hook."""
    turn_id: str
    """The ID of the turn the Hook runs in."""
    binding_id: str
    """The ID of the capability binding that runs the Hook."""
    injected_session_inputs: dict[str, JsonValue] = Field(default_factory=dict)
    """The JSON values of the Session inputs the Hook declares, by input ID."""
    invocation_key: str | None = Field(default=None, exclude_if=lambda key: key is None)
    """A key the host drew once for this invocation and keeps for each run of it, such as an
    activity it runs again or a Workflow it replays: the callable keys the requests it sends on
    it. Omitted by a host that runs each invocation once."""


class PreAgentTurnHookInvocation(HookInvocationBase):
    type: Literal["pre_agent_turn_hook"] = "pre_agent_turn_hook"
    user_content: list[core_protocol.ContentBlock]
    """The user's message; empty for a turn that starts on context."""
    input_kind: core_protocol.TurnInputKind | UnknownValue = Field(
        default="user", exclude_if=lambda value: value == "user"
    )
    """Whether the turn starts on the user's input or on context, such as a child's result.

    Left out when ``"user"``, so a worker that predates it reads a user turn as before. A kind
    added after this version reads as an ``UnknownValue``, so the invocation is still read.
    """
    context_messages: list[core_protocol.HookContextMessage] = Field(
        default_factory=list, exclude_if=lambda messages: not messages
    )
    """Read-only: the context that reaches the model at the turn's start, in the model's order,
    such as a child's message or result as the model reads it, a background process's end,
    context the host adds, such as a sandbox notice, then context sent with the message. Left out
    when empty, so a worker that predates it reads the invocation as before."""


# The usage a model-call Hook reads is the one Core measured: its category id is open, so an
# invocation from a newer Core still reads.
HookContextCategory = core_protocol.HookContextCategory
HookContextUsage = core_protocol.HookContextUsage


class PreLlmCallHookInvocation(HookInvocationBase):
    type: Literal["pre_llm_call_hook"] = "pre_llm_call_hook"


class PostCompactionHookInvocation(HookInvocationBase):
    type: Literal["post_compaction_hook"] = "post_compaction_hook"
    input: core_protocol.PostCompactionHookInput


class PostCompactionHookContinue(RuntimeModel):
    type: Literal["post_compaction_continue"] = "post_compaction_continue"
    additional_context: Annotated[str, Field(min_length=1)] | None = None


class PostLlmCallHookInvocation(HookInvocationBase):
    type: Literal["post_llm_call_hook"] = "post_llm_call_hook"
    candidate: core_protocol.CompletionCandidate
    context: HookContextUsage | None = Field(default=None, exclude_if=lambda value: value is None)
    """Experimental, read-only: how full the model's context is with the reply, and what fills
    it. None only for a Hook left pending by an earlier release, whose Core did not measure
    it."""


class PostAgentTurnHookInvocation(HookInvocationBase):
    type: Literal["post_agent_turn_hook"] = "post_agent_turn_hook"
    candidate: core_protocol.CompletionCandidate
    context: HookContextUsage | None = Field(default=None, exclude_if=lambda value: value is None)
    """Experimental, read-only: how full the model's context is with the reply, and what fills
    it. None only for a Hook left pending by an earlier release, whose Core did not measure
    it."""


class PreToolCallHookInvocation(HookInvocationBase):
    type: Literal["pre_tool_call_hook"] = "pre_tool_call_hook"
    tool_call: core_protocol.HookToolCall
    """The tool call: its ``call_id``, and in ``call`` the tool and the arguments."""
    tool_annotations: ToolAnnotations | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    """The hints the called tool declares in the call's capability revision, as its approvals
    carry them, such as an MCP server's ``readOnlyHint``. None for a tool that declares none
    (``{}`` included), and for a built-in. Left out when None: a worker whose harness predates
    the field refuses it when set, but a Hook runs on the build of the Session's harness."""


class PostToolCallHookInvocation(HookInvocationBase):
    type: Literal["post_tool_call_hook"] = "post_tool_call_hook"
    tool_call: core_protocol.HookToolCall
    """The tool call: its ``call_id``, and in ``call`` the tool and the arguments."""
    tool_result: core_protocol.ToolResult
    """The tool's result."""
    # Omitted at 0, so a worker whose harness predates the field reads the invocation when
    # the tool took no time; it refuses one with a duration above 0.
    duration_ms: Annotated[int, Field(ge=0)] = Field(default=0, exclude_if=lambda value: value == 0)
    """How long the tool ran, in milliseconds of Host time."""
    tool_annotations: ToolAnnotations | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    """The hints the called tool declares when its call ran, as for ``pre_tool_call``; when the
    Hook was restored from saved state, or carried by a continue-as-new, the hints of the
    Hook's own revision. Left out when None."""


type CapabilityInvocation = Annotated[
    ProvidedToolInvocation
    | PreAgentTurnHookInvocation
    | PreLlmCallHookInvocation
    | PostCompactionHookInvocation
    | PostLlmCallHookInvocation
    | PostAgentTurnHookInvocation
    | PreToolCallHookInvocation
    | PostToolCallHookInvocation,
    Field(discriminator="type"),
]


class ProvidedToolInvocationSucceeded(core_protocol.UnsetStructuredContentOmitted, RuntimeModel):
    type: Literal["provided_tool_succeeded"] = "provided_tool_succeeded"
    content: list[core_protocol.ContentBlock] = Field(default_factory=list)
    structured_content: JsonValue = None
    metadata: dict[str, JsonValue] = Field(default_factory=dict)
    annotations: dict[str, JsonValue] = Field(default_factory=dict)
    refresh_capabilities_requested: bool = False
    mocked: bool = Field(default=False, exclude_if=lambda mocked: not mocked)
    """A replacement implementation, such as a test double, produced this result, not the tool."""
    duration_ms: Annotated[int, Field(ge=0)] | None = Field(default=None, exclude=True)
    """How long the tool ran, in milliseconds, measured by the host that ran it.
    Not serialized, because an older Runtime rejects unknown fields."""

    def to_core_result(self) -> core_protocol.ToolSuccessResult:
        """The result Core records for this success; partial results are built the same way."""

        core_result = core_protocol.ToolSuccessResult.model_validate(
            {"content": self.content, **({"_meta": self.metadata} if self.metadata else {})}
        )
        if "structured_content" in self.model_fields_set:
            core_result = core_result.model_copy(
                update={"structured_content": self.structured_content}
            )
            core_result.model_fields_set.add("structured_content")
        return core_result


class ProvidedToolInvocationFailed(core_protocol.UnsetStructuredContentOmitted, RuntimeModel):
    type: Literal["provided_tool_failed"] = "provided_tool_failed"
    error: core_protocol.ProtocolError
    content: list[core_protocol.ContentBlock] = Field(default_factory=list)
    structured_content: JsonValue = None
    metadata: dict[str, JsonValue] = Field(default_factory=dict)
    annotations: dict[str, JsonValue] = Field(default_factory=dict)
    mocked: bool = Field(default=False, exclude_if=lambda mocked: not mocked)
    """A replacement implementation, such as a test double, produced this result, not the tool."""
    duration_ms: Annotated[int, Field(ge=0)] | None = Field(default=None, exclude=True)
    """How long the tool ran, in milliseconds, measured by the host that ran it.
    Not serialized, because an older Runtime rejects unknown fields."""

    def to_core_result(self) -> core_protocol.ToolFailureResult:
        """The result Core records for this failure."""

        core_result = core_protocol.ToolFailureResult.model_validate(
            {
                "content": self.content,
                "error": self.error,
                **({"_meta": self.metadata} if self.metadata else {}),
            }
        )
        if "structured_content" in self.model_fields_set:
            core_result = core_result.model_copy(
                update={"structured_content": self.structured_content}
            )
            core_result.model_fields_set.add("structured_content")
        return core_result


class CapabilityInvocationFailed(RuntimeModel):
    type: Literal["capability_failed"] = "capability_failed"
    error: core_protocol.ProtocolError
    fail_turn: bool = Field(
        default=False,
        description=(
            "Provided tools only: end the turn Failed with `error` (Core `fail_turn`) instead of "
            "failing the call, so the model never reads it. The SDK sets it for "
            "`tool_errors='raise'`."
        ),
    )
    annotations: dict[str, JsonValue] = Field(
        default_factory=dict, exclude_if=lambda annotations: not annotations
    )
    """With ``fail_turn``: annotations for the call's history entry, as a provided tool's result
    carries them."""
    mocked: bool = Field(default=False, exclude_if=lambda mocked: not mocked)
    """A replacement implementation, such as a test double, produced this result, not the tool."""
    duration_ms: Annotated[int, Field(ge=0)] | None = Field(default=None, exclude=True)
    """How long the tool ran before its call failed, in milliseconds, measured by the host that
    ran it. Not serialized, because an older Runtime rejects unknown fields."""


_SESSION_CONTENT_BLOCKS = (
    session_content.TextContentBlock,
    session_content.ImageContentBlock,
    session_content.AudioContentBlock,
    session_content.ResourceLinkContentBlock,
    session_content.EmbeddedResourceContentBlock,
    # Converted only to be refused with the reason Turn input gives for a block of an unknown type.
    session_content.UnknownContentBlock,
)


def _session_blocks_to_core(value: object) -> object:
    # Hook authors build content with the Session blocks the SDK exports; the Turn runs Core blocks.
    # A Hook names no image reference, so none is accepted. A Core block's source key stays until
    # Hook execution checks it against the invocation (`hooks._with_shown_image_sources_only`).
    if not isinstance(value, list | tuple):
        return value
    return [
        to_core_content([block])[0] if isinstance(block, _SESSION_CONTENT_BLOCKS) else block
        for block in value
    ]


_HookContent = Annotated[list[core_protocol.ContentBlock], BeforeValidator(_session_blocks_to_core)]
"""Hook result content: Core blocks, or Session blocks converted with ``to_core_content``."""
type _HookContentInput = Sequence[core_protocol.ContentBlock | session_content.ContentBlock]
"""What a caller may pass for Hook result content.

The result classes declare it in an ``__init__`` signature for type checkers only, so the field,
what the Runtime reads, stays typed as Core blocks.
"""


class ReplaceAssistantContent(core_protocol.ReplaceAssistantContent):
    """Replace the model's reply with ``content``, from ``post_llm_call`` or ``post_agent_turn``."""

    content: Annotated[_HookContent, Field(min_length=1)]
    """The content in place of the model's reply, such as
    ``[agents.TextContentBlock(text="...")]``; at least one block."""

    if TYPE_CHECKING:

        def __init__(
            self, *, type: Literal["replace_assistant_content"] = ..., content: _HookContentInput
        ) -> None: ...


def _hook_acceptance(value: object) -> object:
    # A replacement given as a dict may hold Session blocks too.
    if isinstance(value, dict) and value.get("type") == "replace_assistant_content":
        return ReplaceAssistantContent.model_validate(value)
    return value


_HookAcceptance = Annotated[
    core_protocol.AgentCompletionAcceptance, BeforeValidator(_hook_acceptance)
]


class PreAgentTurnHookContinue(RuntimeModel):
    type: Literal["pre_agent_turn_continue"] = "pre_agent_turn_continue"
    user_content: _HookContent
    """The content the model sees in place of the user's message: at least one block for a
    user turn. A context turn keeps its context whatever the hook answers: content here joins
    it as context, after it, and empty adds nothing."""

    if TYPE_CHECKING:

        def __init__(
            self, *, type: Literal["pre_agent_turn_continue"] = ..., user_content: _HookContentInput
        ) -> None: ...


class PreAgentTurnHookSkip(RuntimeModel):
    type: Literal["pre_agent_turn_skip"] = "pre_agent_turn_skip"
    reason: _HookContent = Field(default_factory=list)
    """The text the turn ends with."""

    if TYPE_CHECKING:

        def __init__(
            self, *, type: Literal["pre_agent_turn_skip"] = ..., reason: _HookContentInput = ...
        ) -> None: ...


class PreLlmCallHookContinue(RuntimeModel):
    type: Literal["pre_llm_call_continue"] = "pre_llm_call_continue"


class PreLlmCallHookSkip(RuntimeModel):
    type: Literal["pre_llm_call_skip"] = "pre_llm_call_skip"
    reason: _HookContent = Field(default_factory=list)
    """The text the turn ends with."""

    if TYPE_CHECKING:

        def __init__(
            self, *, type: Literal["pre_llm_call_skip"] = ..., reason: _HookContentInput = ...
        ) -> None: ...


class PostLlmCallHookAccept(RuntimeModel):
    type: Literal["post_llm_call_accept"] = "post_llm_call_accept"
    acceptance: _HookAcceptance = Field(default_factory=core_protocol.AcceptCandidate)
    """The default keeps the response as the model gave it.
    ``hook.ReplaceAssistantContent(content=[...])`` replaces its content."""


class PostLlmCallHookRetry(RuntimeModel):
    type: Literal["post_llm_call_retry"] = "post_llm_call_retry"
    feedback: Annotated[_HookContent, Field(min_length=1)]
    """What the model reads before it answers again."""

    if TYPE_CHECKING:

        def __init__(
            self, *, type: Literal["post_llm_call_retry"] = ..., feedback: _HookContentInput
        ) -> None: ...


class PostLlmCallHookReject(RuntimeModel):
    type: Literal["post_llm_call_reject"] = "post_llm_call_reject"
    reason: Annotated[_HookContent, Field(min_length=1)]
    """The text the turn ends with."""

    if TYPE_CHECKING:

        def __init__(
            self, *, type: Literal["post_llm_call_reject"] = ..., reason: _HookContentInput
        ) -> None: ...


class PostAgentTurnHookAccept(RuntimeModel):
    type: Literal["post_agent_turn_accept"] = "post_agent_turn_accept"
    acceptance: _HookAcceptance = Field(default_factory=core_protocol.AcceptCandidate)
    """The default keeps the answer as the model gave it.
    ``hook.ReplaceAssistantContent(content=[...])`` replaces its content."""


class PostAgentTurnHookRetry(RuntimeModel):
    type: Literal["post_agent_turn_retry"] = "post_agent_turn_retry"
    feedback: Annotated[_HookContent, Field(min_length=1)]
    """What the model reads before it answers again."""

    if TYPE_CHECKING:

        def __init__(
            self, *, type: Literal["post_agent_turn_retry"] = ..., feedback: _HookContentInput
        ) -> None: ...


class PostAgentTurnHookReject(RuntimeModel):
    type: Literal["post_agent_turn_reject"] = "post_agent_turn_reject"
    reason: Annotated[_HookContent, Field(min_length=1)]
    """The text the turn ends with."""

    if TYPE_CHECKING:

        def __init__(
            self, *, type: Literal["post_agent_turn_reject"] = ..., reason: _HookContentInput
        ) -> None: ...


class PreToolCallHookContinue(RuntimeModel):
    type: Literal["pre_tool_call_continue"] = "pre_tool_call_continue"
    effective_arguments: dict[str, JsonValue] = Field(default_factory=dict)
    """The arguments the tool runs with, in place of the model's. The default, ``{}``, runs it
    with no arguments. A top-level argument the tool does not declare and the model did not send
    fails the call, unless the tool's schema allows other arguments or combines schemas at its top
    level, with ``anyOf``, ``oneOf``, ``allOf``, ``$ref`` or a similar keyword."""


class PreToolCallHookSkip(RuntimeModel):
    type: Literal["pre_tool_call_skip"] = "pre_tool_call_skip"
    reason: _HookContent = Field(default_factory=list)
    """What the model sees in place of the tool result."""

    if TYPE_CHECKING:

        def __init__(
            self, *, type: Literal["pre_tool_call_skip"] = ..., reason: _HookContentInput = ...
        ) -> None: ...


class PostToolCallHookContinue(RuntimeModel):
    type: Literal["post_tool_call_continue"] = "post_tool_call_continue"
    tool_result: core_protocol.ToolResult
    """The result the model sees, in place of the tool's."""


class HookNotRun:
    """Marks the result of a Hook that was not called, which writes no Hook run."""

    __slots__ = ()


class PreAgentTurnHookNotRun(PreAgentTurnHookContinue, HookNotRun):
    pass


class PreLlmCallHookNotRun(PreLlmCallHookContinue, HookNotRun):
    pass


class PostCompactionHookNotRun(PostCompactionHookContinue, HookNotRun):
    pass


class PostLlmCallHookNotRun(PostLlmCallHookAccept, HookNotRun):
    pass


class PostAgentTurnHookNotRun(PostAgentTurnHookAccept, HookNotRun):
    pass


class PreToolCallHookNotRun(PreToolCallHookContinue, HookNotRun):
    pass


class PreToolCallHookSkipNotRun(PreToolCallHookSkip, HookNotRun):
    pass


class PostToolCallHookNotRun(PostToolCallHookContinue, HookNotRun):
    pass


type CapabilityInvocationResult = Annotated[
    ProvidedToolInvocationSucceeded
    | ProvidedToolInvocationFailed
    | CapabilityInvocationFailed
    | PreAgentTurnHookContinue
    | PreAgentTurnHookSkip
    | PreLlmCallHookContinue
    | PreLlmCallHookSkip
    | PostCompactionHookContinue
    | PostLlmCallHookAccept
    | PostLlmCallHookRetry
    | PostLlmCallHookReject
    | PostAgentTurnHookAccept
    | PostAgentTurnHookRetry
    | PostAgentTurnHookReject
    | PreToolCallHookContinue
    | PreToolCallHookSkip
    | PostToolCallHookContinue,
    Field(discriminator="type"),
]


type HookInvocation = (
    PreAgentTurnHookInvocation
    | PreLlmCallHookInvocation
    | PostCompactionHookInvocation
    | PostLlmCallHookInvocation
    | PostAgentTurnHookInvocation
    | PreToolCallHookInvocation
    | PostToolCallHookInvocation
)


def hook_not_run_result(invocation: HookInvocation) -> CapabilityInvocationResult:
    """The result of a Hook not called for ``invocation``, which writes no Hook run."""

    match invocation:
        case PreAgentTurnHookInvocation(user_content=user_content):
            return PreAgentTurnHookNotRun(user_content=user_content)
        case PreLlmCallHookInvocation():
            return PreLlmCallHookNotRun()
        case PostCompactionHookInvocation():
            return PostCompactionHookNotRun()
        case PostLlmCallHookInvocation():
            return PostLlmCallHookNotRun()
        case PostAgentTurnHookInvocation():
            return PostAgentTurnHookNotRun()
        case PreToolCallHookInvocation(tool_call=tool_call):
            return PreToolCallHookNotRun(effective_arguments=tool_call.call.arguments)
        case PostToolCallHookInvocation(tool_result=tool_result):
            return PostToolCallHookNotRun(tool_result=tool_result)
        case _:
            assert_never(invocation)


__all__ = [
    "MCP_INSTRUCTIONS_MAX_CHARS",
    "ActionExecutionRoute",
    "AlwaysHookMatcher",
    "CapabilityAbandonment",
    "CapabilityBindingReference",
    "CapabilityConfiguration",
    "CapabilitySourceNotice",
    "CapabilitySourceSnapshot",
    "ConnectorAllSelection",
    "ConnectorAllowlistSelection",
    "ConnectorNoticeDetails",
    "ConnectorSelection",
    "FailedMcpSourceSnapshot",
    "FailedMistralConnectorSourceSnapshot",
    "CapabilityInvocation",
    "CapabilityInvocationFailed",
    "CapabilityInvocationResult",
    "HarnessHookDefinition",
    "HarnessHookMatcher",
    "HookExecutionRoute",
    "HookInvocation",
    "HookInvocationBase",
    "HookContextCategory",
    "HookContextUsage",
    "HookNotRun",
    "HookNotice",
    "ModelAccess",
    "McpHostSourceConfiguration",
    "McpHttpSourceConfiguration",
    "McpInstructions",
    "McpStdioSourceConfiguration",
    "McpRemoteToolDefinition",
    "McpSourceConfiguration",
    "McpSourceSnapshot",
    "McpSourceSnapshotResult",
    "McpToolCallFailed",
    "McpToolCallResult",
    "McpToolCallSucceeded",
    "McpToolCatalog",
    "MistralConnectorConfiguration",
    "MistralConnectorDescriptor",
    "MistralConnectorCatalog",
    "MistralConnectorSourceSnapshot",
    "MistralConnectorSourceSnapshotResult",
    "ProvidedToolDefinition",
    "ProvidedToolExecutionRoute",
    "ProvidedToolInvocation",
    "ProvidedToolInvocationFailed",
    "ProvidedToolInvocationSucceeded",
    "ProvidedToolKey",
    "PostAgentTurnHookAccept",
    "PostAgentTurnHookInvocation",
    "PostAgentTurnHookReject",
    "PostAgentTurnHookRetry",
    "PostCompactionHookContinue",
    "PostLlmCallHookAccept",
    "PostCompactionHookInvocation",
    "PostLlmCallHookInvocation",
    "PostLlmCallHookReject",
    "PostLlmCallHookRetry",
    "PostToolCallHookContinue",
    "PostToolCallHookInvocation",
    "ReplaceAssistantContent",
    "PreAgentTurnHookContinue",
    "PreAgentTurnHookInvocation",
    "PreAgentTurnHookSkip",
    "PreLlmCallHookContinue",
    "PreLlmCallHookInvocation",
    "PreLlmCallHookSkip",
    "PreToolCallHookContinue",
    "PreToolCallHookInvocation",
    "PreToolCallHookSkip",
    "PreToolCallHookSkipNotRun",
    "SessionMaterialization",
    "ToolNameHookMatcher",
    "hook_not_run_result",
]
