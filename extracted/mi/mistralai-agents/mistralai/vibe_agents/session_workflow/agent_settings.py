"""An agent's settings in the shape of the Agents SDK's ``Agent(...)`` arguments, and how a patch changes them.

``AgentSettings`` is the JSON form of the data that ``agents.Agent(...)`` takes: the model and its loop
settings, the sandbox (``environment``), the connectors, the MCP servers and the skills. Code (tools, Hooks,
guardrails, subagents, an output type), secrets and redaction are not settings. Each nested type has
the fields of the authoring class it stands for, with the same names and defaults, so an agent written
in Python and the same agent written as JSON say the same thing. A type that holds only data, such as
``Network`` or ``Builtins``, is the authoring class itself; the settings of a class that also holds code,
such as ``agents.MistralSandbox``, are ``agents.MistralSandboxSettings``. ``LocalSkillBundleSettings`` is the
exception: it names the skill's folder (``directory``) and never holds its files.

Every field of ``AgentSettings`` is optional, and one left out means that the settings do not describe
it. An entry told apart by its ``kind`` (a connector, a binding, the sandbox, a skill) reads as an
``Unknown…Settings`` entry when a newer release added its kind: a reader keeps it, and what runs the settings
refuses it (``unknown_kinds``). A field that a newer release adds still makes the settings unreadable to an older
reader.

Tools and hooks read the settings of the Session they run in, after the Session's own changes, with
``experimental.agent_settings(ctx)``: that reader fills the sandbox's kind and bindings for now, and, for a tool
or a turn hook, the model and the reasoning effort.

``AgentSettingsPatch`` changes some settings of an agent, and ``apply_patch`` merges it:

- the top level, ``environment`` and ``builtins`` merge key by key;
- any other value replaces the agent's: a list, the ``mcps`` map, ``network``, ``egress`` and
  ``permission_policy``;
- an ``environment`` of another ``kind`` replaces the whole environment;
- a patch never holds ``null``, so it cannot clear a setting by accident.

The settings check the types and the single values, with the rules of ``settings_rules`` that ``Agent(...)``
also applies, and a few rules across settings that a merge can break, such as a binding that the network
blocks. The other checks of ``Agent(...)`` run where settings become an agent (``to_authoring``), and what a
host or the platform refuses to run is checked where the settings are used.
"""

import re
from collections.abc import Callable, Mapping, Sequence
from typing import Annotated, Any, ClassVar, Final, Literal, Self, get_args
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Discriminator,
    Field,
    GetJsonSchemaHandler,
    Tag,
    ValidationError,
    field_validator,
    model_validator,
)
from pydantic.json_schema import JsonSchemaValue
from pydantic_core import CoreSchema, to_json

from mistralai.vibe.harness.app_server import session as harness_session
from mistralai.vibe.harness.app_server.session import BuiltinsConfig, McpHttpSourceConfiguration, ToolModelAccess
from mistralai.vibe.harness.app_server.session.models.configuration import MAX_PROGRAM_TIMEOUT_SECONDS
from mistralai.vibe.harness.session_values import EXPERIMENTAL
from mistralai.vibe_agents.sdk.authoring.experimental import warn_experimental
from mistralai.vibe_agents.session_workflow.bash_timeout import BashTimeout
from mistralai.vibe_agents.session_workflow.session_environment import (
    SessionGitProviderIntegration,
    SessionMistralApiBinding,
    SessionWorkspaceHeaderBindings,
)
from mistralai.vibe_agents.session_workflow.settings_rules import (
    MISTRAL_SANDBOX_SECRET_REFERENCE_PATTERN,
    NetworkMode,
    SandboxAccess,
    check_egress,
    check_header_affix,
    check_mistral_sandbox_network,
    check_network,
    check_path_prefix,
    check_permission_rule,
    check_permissions,
    check_secret_header,
    connector_declaration_error,
    http_url,
    mistral_sandbox_header_bindings_error,
    normalize_allow_cidrs,
    normalize_host,
    normalize_network_hosts,
)

ReasoningEffort = Literal["off", "none", "minimal", "low", "medium", "high", "xhigh", "max"]
type LlmProvider = Literal["mistral", "openai", "anthropic"]
type ToolErrors = Literal["hide", "show", "raise"]

# A patch is copied into the Session row, each child's row and start input, and each continue-as-new input:
# its long values are capped so that a text that fits the root's start fits every spawn too.
SESSION_INSTRUCTIONS_MAX_LENGTH: Final = 64_000
"""The most characters of ``instructions`` in a patch."""
SESSION_SETUP_SCRIPT_MAX_LENGTH: Final = 16_000
"""The most characters of ``environment.setup_script`` in a patch."""
SESSION_PERMISSION_POLICY_MAX_BYTES: Final = 32_000
"""The most bytes of ``permission_policy`` in a patch, as compact JSON."""


def _is_none(value: object) -> bool:
    return value is None


class _SettingsModel(BaseModel):
    # An unknown field fails instead of being dropped: settings must not run with part of them missing. A value
    # in `auth_header_env_vars` may be a credential pasted in place of a variable name: an error never echoes it.
    # A setting with no value is not written (`exclude_if=_is_none` on each optional field): the settings do not
    # describe it, and a reader that predates it still reads them.
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)


UNKNOWN_KIND_TAG: Final = "unknown_kind"
"""The tag of the member of an open union that holds an entry of a kind this release does not know."""


class _UnknownKindSettings(BaseModel):
    """An entry of a kind that this release does not know, which a newer release wrote.

    The settings keep it as they read it, with every key, so a reader that only stores or forwards them loses
    nothing. What would run it refuses it (``unknown_kinds``): an agent never runs without part of its settings.
    """

    # Every key of the newer kind is kept, and written back unchanged.
    model_config = ConfigDict(extra="allow", frozen=True, hide_input_in_errors=True)
    # The kinds of the union's other members, which such an entry never has: `_open_union` sets them from the members
    # it tells apart, so a kind that joins the union cannot be left out.
    _known_kinds: ClassVar[frozenset[str]] = frozenset()

    kind: str = Field(min_length=1, max_length=64)
    """The kind that this release does not know."""

    @field_validator("kind")
    @classmethod
    def _check_kind(cls, kind: str) -> str:
        if kind in cls._known_kinds:
            raise ValueError(f"{kind!r} is a known kind")
        return kind

    @classmethod
    def __get_pydantic_json_schema__(cls, core_schema: CoreSchema, handler: GetJsonSchemaHandler) -> JsonSchemaValue:
        # The discriminator is a function, which JSON Schema cannot express: the union is a bare `oneOf`, where an
        # entry of a known kind must match its own member only. The Workflows API validates a Session's start input
        # against this schema.
        json_schema = handler(core_schema)
        handler.resolve_ref_schema(json_schema)["properties"]["kind"]["not"] = {"enum": sorted(cls._known_kinds)}
        return json_schema


def _open_union(
    unknown: type[_UnknownKindSettings], *members: type[BaseModel], default: str | None = None
) -> Discriminator:
    """The discriminator of an open union: an entry of a kind that none of ``members`` has reads as ``unknown``, the
    union's member tagged ``UNKNOWN_KIND_TAG``. ``default``: the kind of an entry that names none."""

    known = frozenset(member.model_fields["kind"].default for member in members)
    unknown._known_kinds = unknown._known_kinds | known
    return _kind_discriminator(lambda value: _kind_tag(value, known, default=default))


def _kind_tag(value: object, known: frozenset[str], *, default: str | None) -> str | None:
    """The tag of ``value`` in an open union of the ``known`` kinds: its ``kind``, ``UNKNOWN_KIND_TAG`` for another
    one, ``default`` without one, and ``None`` for a ``kind`` that is not a string."""

    kind = value.get("kind") if isinstance(value, Mapping) else getattr(value, "kind", None)
    if kind is None:
        return default
    if not isinstance(kind, str):
        return None
    return kind if kind in known else UNKNOWN_KIND_TAG


def _kind_discriminator(tag_of: Callable[[object], str | None]) -> Discriminator:
    # A `kind` that names no member: the error says so instead of naming the function.
    return Discriminator(
        tag_of,
        custom_error_type="kind_missing",
        custom_error_message="Needs a string `kind` that this field takes",
        custom_error_context={"discriminator": "kind"},
    )


class Network(BaseModel):
    """Outbound network of a sandbox. Build it with `none()`, `all()` or `allow(hosts=...)`."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    mode: NetworkMode = "none"
    """``"none"`` for no outbound connection, ``"all"`` for every one, ``"allow"`` for the listed hosts only."""
    hosts: tuple[str, ...] = ()
    """The ``host`` or ``host:port`` entries an ``"allow"`` network reaches over HTTPS; empty otherwise."""

    @classmethod
    def none(cls) -> Self:
        """No outbound connection."""

        return cls(mode="none")

    @classmethod
    def all(cls) -> Self:
        """Every outbound connection."""

        return cls(mode="all")

    @classmethod
    def allow(cls, *, hosts: Sequence[str]) -> Self:
        """Only HTTPS connections to the listed ``host`` or ``host:port`` entries. Wildcards are not accepted.

        Args:
            hosts: The ``host`` or ``host:port`` entries, at least one.
        """

        if isinstance(hosts, str):
            raise TypeError(f"Network.allow takes a sequence of hosts, not a string: write hosts=({hosts!r},)")
        return cls(mode="allow", hosts=tuple(hosts))

    def reaches(self, host: str) -> bool:
        """Whether this network opens connections to ``host``, a ``host[:port]`` entry.

        Args:
            host: The ``host`` or ``host:port`` entry to check.
        """

        return self.mode == "all" or (self.mode == "allow" and normalize_host(host) in self.hosts)

    @field_validator("hosts")
    @classmethod
    def _validate_hosts(cls, hosts: tuple[str, ...]) -> tuple[str, ...]:
        return normalize_network_hosts(hosts)

    @model_validator(mode="after")
    def _validate_mode(self) -> Self:
        check_network(self.mode, self.hosts)
        return self


class EgressPolicy(BaseModel):
    """The IP addresses a `MistralSandbox` can open connections to, on top of its `network`.

    Pass `EgressPolicy.custom(allow_cidrs=...)` as `MistralSandbox(egress=...)`, which takes only `custom()`.
    `block_all()` and `allow_all()` describe `MistralSandbox.egress_policy` for `Network.none()` and
    `Network.all()`.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    mode: Literal["block_all", "allow_all", "custom"] = "block_all"
    """`"custom"` opens `allow_cidrs`; `"block_all"` and `"allow_all"` stand for `Network.none()` and
    `Network.all()`."""
    allow_cidrs: tuple[str, ...] = ()
    """The IP addresses or CIDR ranges to open, such as `"203.0.113.0/24"`."""

    @classmethod
    def block_all(cls) -> "EgressPolicy":
        """Block every outbound connection: the `egress_policy` of a `MistralSandbox` with `Network.none()`."""
        return cls(mode="block_all")

    @classmethod
    def allow_all(cls) -> "EgressPolicy":
        """Allow every outbound connection: the `egress_policy` of a `MistralSandbox` with `Network.all()`."""
        return cls(mode="allow_all")

    @classmethod
    def custom(cls, *, allow_cidrs: Sequence[str]) -> "EgressPolicy":
        """Open the listed addresses on top of `Network.none()`.

        Args:
            allow_cidrs: The IP addresses or CIDR ranges to open, such as `"203.0.113.0/24"`.
        """
        return cls(mode="custom", allow_cidrs=tuple(allow_cidrs))

    @field_validator("allow_cidrs")
    @classmethod
    def _validate_allow_cidrs(cls, entries: tuple[str, ...]) -> tuple[str, ...]:
        return normalize_allow_cidrs(entries)

    @model_validator(mode="after")
    def _validate_mode(self) -> Self:
        check_egress(self.mode, self.allow_cidrs)
        return self


class HeaderBindingSettings(_SettingsModel):
    """``agents.HeaderBinding`` with its secret's reference: Sandbox Proxy adds a workspace secret as a header of
    the HTTPS requests that a Mistral sandbox sends to one host.

    Only the agent's code binds a secret, with ``Agent(secrets=...)``: a Session or a patch cannot give this
    binding. The settings hold the secret's reference, never its value.
    """

    kind: Literal["header_binding"] = "header_binding"
    """Always ``"header_binding"``."""
    host: str
    """The host whose requests get the header."""
    header: str
    """The name of the header, such as ``"Authorization"``."""
    secret_ref: str = Field(pattern=MISTRAL_SANDBOX_SECRET_REFERENCE_PATTERN)
    """The secret's reference, ``"secret:workspace:NAME"``, as ``agents.MistralSecret.workspace(NAME)`` gives it.
    ``NAME`` is lowercase letters, digits, underscores and hyphens."""
    path_prefix: str = "/"
    """Only requests whose path starts with it get the header."""
    prefix: str = ""
    """The text before the secret's value, such as ``"Bearer "``."""
    suffix: str = ""
    """The text after the secret's value."""

    @field_validator("host")
    @classmethod
    def _validate_host(cls, host: str) -> str:
        return normalize_host(host)

    @field_validator("header")
    @classmethod
    def _validate_header(cls, header: str) -> str:
        return check_secret_header(header)

    @field_validator("prefix", "suffix")
    @classmethod
    def _validate_affix(cls, affix: str) -> str:
        return check_header_affix(affix)

    @field_validator("path_prefix")
    @classmethod
    def _validate_path_prefix(cls, path_prefix: str) -> str:
        return check_path_prefix(path_prefix)


class UnknownHeaderBindingSettings(_UnknownKindSettings):
    """A binding of a Mistral sandbox of a kind that this release does not know, which a newer release wrote.

    A reader keeps it with every key and writes it back unchanged; what runs the settings refuses it.
    """


_binding_union = _open_union(
    UnknownHeaderBindingSettings,
    SessionGitProviderIntegration,
    SessionMistralApiBinding,
    SessionWorkspaceHeaderBindings,
    HeaderBindingSettings,
)

type SessionHeaderBindingSettings = Annotated[
    Annotated[SessionGitProviderIntegration, Tag("git_provider")]
    | Annotated[SessionMistralApiBinding, Tag("mistral_api")]
    | Annotated[SessionWorkspaceHeaderBindings, Tag("workspace_header_bindings")]
    | Annotated[UnknownHeaderBindingSettings, Tag(UNKNOWN_KIND_TAG)],
    _binding_union,
]
"""One binding that a Session or a patch gives a Mistral sandbox. None of them binds a secret of the agent."""

type SandboxHeaderBindingSettings = Annotated[
    Annotated[SessionGitProviderIntegration, Tag("git_provider")]
    | Annotated[SessionMistralApiBinding, Tag("mistral_api")]
    | Annotated[SessionWorkspaceHeaderBindings, Tag("workspace_header_bindings")]
    | Annotated[HeaderBindingSettings, Tag("header_binding")]
    | Annotated[UnknownHeaderBindingSettings, Tag(UNKNOWN_KIND_TAG)],
    _binding_union,
]
"""One binding of a Mistral sandbox. Git access is a ``git_provider`` entry, whether the agent's
``GitHubBinding`` or the Session's ``agent.environment`` gives it. A ``header_binding`` comes only from the agent's
code."""


def _binding_kinds(bindings: Any) -> frozenset[str]:
    union, *_ = get_args(bindings.__value__)
    members = (get_args(tagged)[0] for tagged in get_args(union))
    return frozenset(
        member.model_fields["kind"].default for member in members if not issubclass(member, _UnknownKindSettings)
    )


SANDBOX_HEADER_BINDING_KINDS: Final = _binding_kinds(SandboxHeaderBindingSettings)
"""The ``kind`` of each binding that ``SandboxHeaderBindingSettings`` takes."""
# The bindings that only the agent's code gives: a Session or a patch cannot.
_AGENT_ONLY_BINDING_KINDS: Final = SANDBOX_HEADER_BINDING_KINDS - _binding_kinds(SessionHeaderBindingSettings)


class NoSandboxSettings(_SettingsModel):
    """``agents.NoSandbox``: no shell and no files."""

    kind: Literal["none"] = "none"
    """Always ``"none"``."""


class BashkitSandboxSettings(_SettingsModel):
    """``agents.BashkitSandbox``: a sandbox that runs in the agent's process.

    A value left out takes the default of ``BashkitSandbox``.
    """

    kind: Literal["bashkit"] = "bashkit"
    """Always ``"bashkit"``."""
    instance_id: str | None = Field(default=None, exclude_if=_is_none)
    """A name for the sandbox's folders, together with each session's ID."""
    network: Network | None = Field(default=None, exclude_if=_is_none)
    """``Network.none()``, the default, ``Network.all()`` or ``Network.allow(hosts=...)``."""
    block_private_ips: bool | None = Field(default=None, exclude_if=_is_none)
    """Whether private and loopback addresses stay refused whatever ``network`` allows."""
    access: SandboxAccess | None = Field(default=None, exclude_if=_is_none)
    """The sandbox tools the model gets: "files" gives the file tools, "full" adds bash, and "none" gives neither. Left
    out, every level the sandbox supports."""


class MistralSandboxSettings(_SettingsModel):
    """``agents.MistralSandbox``: a sandbox that Mistral runs for each Session.

    A value left out takes the default of the worker that makes the sandbox.
    """

    kind: Literal["mistral"] = "mistral"
    """Always ``"mistral"``."""
    image: str | None = Field(default=None, exclude_if=_is_none)
    """The container image to run. Defaults to Mistral's public sandbox image."""
    supports_background_processes: bool | None = Field(default=None, exclude_if=_is_none)
    """Whether the model can keep commands running in the background. Defaults to ``True`` when you leave out ``image``
    and to ``False`` when you pass it."""
    instance_type: str | None = Field(default=None, exclude_if=_is_none)
    """The instance size, such as ``"small"``, ``"medium"``, ``"large"`` or ``"2xlarge"``. Defaults to ``"medium"``."""
    region: str | None = Field(default=None, exclude_if=_is_none)
    """The region the sandbox runs in. Defaults to ``"nl-north-1"``, the only Mistral Cloud region that can block
    traffic, and to ``"default"`` on a self-hosted Cloud Runtime."""
    name_prefix: str | None = Field(default=None, exclude_if=_is_none)
    """The start of the sandbox's name. Defaults to ``"unknown"``."""
    ttl_seconds: int | None = Field(default=None, exclude_if=_is_none)
    """How long after its creation Mistral Cloud deletes the sandbox, whatever happens. When neither this option nor
    its environment variable is set, a durable session's sandbox lives as long as the session can: until the
    session's lifetime limit, counted from its first run, plus ``AGENTS_SDK_LIMIT_GRACE_SECONDS``. An in-process
    run's sandbox gets 24 hours."""
    idle_timeout_seconds: int | None = Field(default=None, exclude_if=_is_none)
    """The seconds idle before the sandbox sleeps. Defaults to ``0``, which never sleeps."""
    default_exec_timeout_seconds: int | None = Field(default=None, exclude_if=_is_none)
    """The time limit of a command that does not set its own. Defaults to ``30``, while ``LocalDockerSandbox`` and
    ``DangerousLocalSandbox`` wait ``600``: raise it when a command such as a test run or a ``git clone`` takes
    longer."""
    privileged: bool | None = Field(default=None, exclude_if=_is_none)
    """Whether the container runs privileged. Defaults to ``False``."""
    docker_daemon_enabled: bool | None = Field(default=None, exclude_if=_is_none)
    """Whether to start a Docker daemon in the sandbox, which also makes it privileged. Defaults to ``False``."""
    docker_daemon_network_mode: str | None = Field(default=None, exclude_if=_is_none)
    """The network mode passed to that Docker daemon. Defaults to ``"auto"``."""
    enable_light_sleep: bool | None = Field(default=None, exclude_if=_is_none)
    """Whether the sandbox uses light sleep, which wakes faster than deep sleep. Defaults to ``True``."""
    setup_script: str | None = Field(default=None, exclude_if=_is_none)
    """A shell command run once after the sandbox starts."""
    setup_script_timeout_seconds: int | None = Field(default=None, exclude_if=_is_none)
    """The time limit of ``setup_script``. Defaults to ``300``."""
    readiness_max_retries: int | None = Field(default=None, exclude_if=_is_none)
    """How many times the SDK probes the started sandbox before it gives up. Defaults to ``10``."""
    readiness_interval_seconds: float | None = Field(default=None, exclude_if=_is_none)
    """The seconds between two readiness probes. Defaults to ``2.0``."""
    readiness_probe_timeout_seconds: int | None = Field(default=None, exclude_if=_is_none)
    """The time limit of one readiness probe. Defaults to ``5``."""
    wait_ready_timeout_seconds: int | None = Field(default=None, exclude_if=_is_none)
    """How long the SDK waits for the sandbox to be ready. Defaults to ``300``."""
    enable_mesh: bool | None = Field(default=None, exclude_if=_is_none)
    """Whether the Mistral Cloud service mesh is on for the sandbox. Defaults to ``False``."""
    network: Network | None = Field(default=None, exclude_if=_is_none)
    """``Network.none()``, the default, or ``Network.all()``."""
    egress: EgressPolicy | None = Field(default=None, exclude_if=_is_none)
    """``EgressPolicy.custom(allow_cidrs=...)``, the IP addresses to open on top of ``Network.none()``."""
    header_bindings: tuple[SandboxHeaderBindingSettings, ...] = ()
    """The bindings the sandbox runs with: the agent's own, or the Session's, which replace them."""
    pre_provisioned_sandbox_id: str | None = Field(default=None, exclude_if=_is_none)
    """The ID of a running Mistral Cloud sandbox to use instead of creating one."""
    access: SandboxAccess | None = Field(default=None, exclude_if=_is_none)
    """The sandbox tools the model gets: "files" gives the file tools, "full" adds bash, and "none" gives neither. Left
    out, every level the sandbox supports."""

    @model_validator(mode="after")
    def _check_network_and_bindings(self) -> Self:
        network = Network.none() if self.network is None else self.network
        check_mistral_sandbox_network(
            network.mode, None if self.egress is None else (self.egress.mode, self.egress.allow_cidrs)
        )
        for binding in self.header_bindings:
            if (problem := _blocked_binding(network, binding)) is not None:
                raise ValueError(problem)
        _one_binding_per_provider(self.header_bindings)
        problem = mistral_sandbox_header_bindings_error(
            "MistralSandbox",
            [binding for binding in self.header_bindings if isinstance(binding, HeaderBindingSettings)],
            with_workspace_rules=any(
                isinstance(binding, SessionWorkspaceHeaderBindings) for binding in self.header_bindings
            ),
        )
        if problem is not None:
            raise ValueError(problem)
        return self


def _blocked_binding(network: Network, binding: SandboxHeaderBindingSettings) -> str | None:
    # The rules of `network_blocks` for an authored binding, and of a Session's Git access, on the settings' entries.
    if isinstance(binding, UnknownHeaderBindingSettings):
        # Its rules are a newer release's: what runs the binding refuses it.
        return None
    if isinstance(binding, SessionGitProviderIntegration | HeaderBindingSettings):
        reached = network.reaches(binding.host)
        return None if reached else f"a {binding.kind} binding needs network access to {binding.host}"
    return None if network.mode != "none" else f"a {binding.kind} binding needs an open network"


class UnknownSandboxSettings(_UnknownKindSettings):
    """A sandbox of a kind that this release does not know, which a newer release wrote.

    A reader keeps it with every key and writes it back unchanged; what runs the settings refuses it.
    """


# Built now, not in the lazy alias below: it sets the known kinds that the patch's sandbox kind reads.
_sandbox_union = _open_union(UnknownSandboxSettings, NoSandboxSettings, BashkitSandboxSettings, MistralSandboxSettings)

type SandboxSettings = Annotated[
    Annotated[NoSandboxSettings, Tag("none")]
    | Annotated[BashkitSandboxSettings, Tag("bashkit")]
    | Annotated[MistralSandboxSettings, Tag("mistral")]
    | Annotated[UnknownSandboxSettings, Tag(UNKNOWN_KIND_TAG)],
    _sandbox_union,
]
"""``agents.Sandbox``: the settings of a sandbox, by its ``kind``: ``"none"``, ``"bashkit"`` or ``"mistral"``."""
type SandboxKind = Literal["none", "bashkit", "mistral"]


URL_PATH_SAFE_CONNECTOR_NAME: Final = re.compile(r"(?!\.{1,2}$)[A-Za-z0-9_.-]+")
"""What a connector or credentials name may hold where a caller other than the agent's author sets it (the shared
worker's agents, a Session's ``connectors``, the connectors that ``all_connectors()`` finds): the worker puts it
unencoded into a URL path on the platform's API host, so a ``/``, a ``?`` or a ``..`` segment would reach another
route there with the executing user's token. Every name that the connectors API accepts passes.
``ConnectorSettings`` itself keeps any name, so stored settings that hold an older name still load."""

# Mistral's unified search: the one gateway connector whose calls carry the Session's other connectors.
UNIFIED_SEARCH_CONNECTOR_NAME: Final = "unified_search"
GATEWAY_CONNECTOR_NAMES: Final = frozenset({"web_search", UNIFIED_SEARCH_CONNECTOR_NAME})
"""The connector names of the gateway connectors, such as ``WebSearch()`` and ``UnifiedSearch()``: the agent's code
mounts them, and a Session keeps them (``SessionAgentSettingsPatch.connectors``), so a Session that named one would
mount it twice."""


class _ListEntry(_SettingsModel):
    """An entry of a list that tells its entries apart by ``kind``.

    ``kind`` counts as set even when it holds its default, so a dump that leaves out unset fields, as
    ``merge_patches`` makes, keeps it, and the list reads the entry again.
    """

    @model_validator(mode="after")
    def _kind_is_set(self) -> Self:
        self.__pydantic_fields_set__.add("kind")
        return self


class ConnectorSettings(_SettingsModel):
    """``agents.connector(name)``: one connector that the workspace set up in Studio."""

    kind: Literal["connector"] = "connector"
    """Always "connector": a connector named by connector_name."""
    connector_name: str = Field(min_length=1)
    """The name of the connector, as the workspace set it up in Studio."""
    run_as: Literal["auto", "deployment"] = "auto"
    """Whose credentials the connector uses: "auto" for the Session's user, "deployment" for the deployment's."""
    auto_auth: bool = True
    """Whether the Session asks its user to sign in when the connector needs it."""
    credentials_name: str | None = Field(default=None, exclude_if=_is_none)
    """The name of the stored credentials to use, when the user has more than one."""
    allow_mcp_ui: bool = False
    """Whether the connector's tools may show MCP UI to the user."""


class AllConnectorsSettings(_ListEntry):
    """``agents.all_connectors()``: every connector that the Session's user connected, as of the Session's start."""

    kind: Literal["all_connectors"] = "all_connectors"
    """Always ``"all_connectors"``."""
    exclude: tuple[str, ...] = ()
    """Connector names to drop from the set."""
    max_connectors: int | None = Field(default=None, exclude_if=_is_none, ge=1)
    """The most discovered connectors the agent mounts, the first by name. ``None`` sets no cap."""
    auto_auth: bool = True
    """Whether the agent may ask the user to connect a connector it found unconnected."""
    allow_mcp_ui: bool = False
    """Whether MCP app resources are shown for every discovered connector."""


class UnknownConnectorSettings(_UnknownKindSettings):
    """A connector entry of a kind that this release does not know, which a newer release wrote.

    A reader keeps it with every key and writes it back unchanged; what runs the settings refuses it.
    """


# A named connector is the common case, so it needs no `kind`.
_connector_union = _open_union(UnknownConnectorSettings, ConnectorSettings, AllConnectorsSettings, default="connector")

type ConnectorEntry = Annotated[
    Annotated[ConnectorSettings, Tag("connector")]
    | Annotated[AllConnectorsSettings, Tag("all_connectors")]
    | Annotated[UnknownConnectorSettings, Tag(UNKNOWN_KIND_TAG)],
    _connector_union,
]


LOCAL_SKILLS_FOLDER: Final = "skills"
"""The folder that holds the local skills that the settings name."""
SKILL_DIRECTORY: Final = re.compile(rf"^{LOCAL_SKILLS_FOLDER}/[A-Za-z0-9][A-Za-z0-9_.-]*$")
"""A ``local_skill_bundle``'s ``directory``: one folder of the agent's ``skills/`` folder. A deployed agent reads no
other file of its code."""


class LocalSkillBundleSettings(_ListEntry):
    """``agents.LocalSkillBundle.from_directory(path)``: a skill folder that ships with the agent's code.

    The settings name the folder and never hold its files: a deployed agent reads them from its own copy of the code.
    """

    kind: Literal["local_skill_bundle"] = "local_skill_bundle"
    """Always ``"local_skill_bundle"``."""
    directory: str = Field(pattern=SKILL_DIRECTORY.pattern, max_length=len(LOCAL_SKILLS_FOLDER) + 1 + 255)
    """The skill's folder, such as ``"skills/release-checklist"``: a folder of the ``skills/`` folder that holds the
    agent's local skills. The folder name starts with a letter or a digit and holds only letters, digits, ``_``,
    ``.`` and ``-``."""


class RegistrySkillSettings(_ListEntry):
    """``agents.RegistrySkill``: one skill of the workspace's AI Registry."""

    kind: Literal["registry_skill"] = "registry_skill"
    """Always ``"registry_skill"``."""
    id: UUID
    """The skill's ID in the AI Registry."""
    version: int | None = Field(default=None, exclude_if=_is_none, ge=1)
    """The exact version to use. A skill available to the agent as sandbox files needs it, so every session gets the
    same files, wherever the agent runs."""


class AllRegistrySkillsSettings(_ListEntry):
    """``agents.all_registry_skills()``: every skill of the AI Registry that the Session's user can use."""

    kind: Literal["all_registry_skills"] = "all_registry_skills"
    """Always ``"all_registry_skills"``."""


class UnknownSkillSettings(_UnknownKindSettings):
    """A skill of a kind that this release does not know, which a newer release wrote.

    A reader keeps it with every key and writes it back unchanged; what runs the settings refuses it.
    """


_skill_union = _open_union(
    UnknownSkillSettings, LocalSkillBundleSettings, RegistrySkillSettings, AllRegistrySkillsSettings
)

type SkillEntry = Annotated[
    Annotated[LocalSkillBundleSettings, Tag("local_skill_bundle")]
    | Annotated[RegistrySkillSettings, Tag("registry_skill")]
    | Annotated[AllRegistrySkillsSettings, Tag("all_registry_skills")]
    | Annotated[UnknownSkillSettings, Tag(UNKNOWN_KIND_TAG)],
    _skill_union,
]


SKILLS_MAX_COUNT: Final = 64
"""The most entries of ``skills``: a Session repeats them in each child start."""


def skill_key(entry: LocalSkillBundleSettings | RegistrySkillSettings) -> str:
    """What one entry of ``skills`` names: a list names each skill once."""

    return entry.directory if isinstance(entry, LocalSkillBundleSettings) else str(entry.id)


def _check_skills(skills: tuple[SkillEntry, ...]) -> None:
    if sum(isinstance(entry, AllRegistrySkillsSettings) for entry in skills) > 1:
        raise ValueError("skills holds more than one all_registry_skills entry")
    keys = [skill_key(entry) for entry in skills if isinstance(entry, LocalSkillBundleSettings | RegistrySkillSettings)]
    if len(keys) != len(set(keys)):
        raise ValueError("skills names the same skill twice")


class RemoteMCPSettings(_SettingsModel):
    """``agents.RemoteMCP``: an MCP server that is not a Studio connector."""

    url: str = Field(min_length=1)
    """The server's ``http://`` or ``https://`` endpoint."""
    auth_header_env_vars: dict[str, str] = Field(default_factory=dict)
    """Header name to the name of the environment variable that holds the header's full value, read where the agent
    runs."""
    # A `model_` attribute's docstring is not read: pydantic reserves the prefix.
    model_access: ToolModelAccess = Field(
        default="programmatic",
        description='How the model reaches the server\'s tools: ``"direct"``, ``"programmatic"`` or ``"both"``.',
    )
    disabled_tools: tuple[str, ...] = ()
    """The server's own names of tools to leave out."""
    startup_timeout_seconds: float = Field(default=30.0, gt=0)
    """How long listing the server's tools may take. Defaults to 30."""
    tool_timeout_seconds: float = Field(default=300.0, gt=0)
    """How long one tool call may take. Defaults to 300."""
    namespace: str | None = Field(default=None, exclude_if=_is_none, min_length=1)
    """The namespace of the server's tools. Defaults to its key in ``mcps``."""
    id: str | None = Field(default=None, exclude_if=_is_none, min_length=1)
    """The server's ID, which ``Notice.source`` and ``ContextMessage.source`` give for it. Defaults to its key in
    ``mcps``."""
    name: str | None = Field(default=None, exclude_if=_is_none, min_length=1)
    """The server's name in the messages the model gets about it, such as when its tools cannot be used. Defaults to
    its key in ``mcps``."""

    @field_validator("url")
    @classmethod
    def _require_http_url(cls, url: str) -> str:
        return http_url(url)

    @field_validator("auth_header_env_vars")
    @classmethod
    def _require_variable_names(cls, value: dict[str, str]) -> dict[str, str]:
        checked: dict[str, str] = McpHttpSourceConfiguration.validate_auth_header_env_vars(value)
        return checked


def _one_binding_per_provider(bindings: tuple[SandboxHeaderBindingSettings, ...]) -> None:
    # Two bindings of one Git provider would write the same credential files in the sandbox. Header bindings
    # follow the rules of a Mistral sandbox instead, which take several.
    keys = [
        (binding.kind, binding.provider) if isinstance(binding, SessionGitProviderIntegration) else (binding.kind,)
        for binding in bindings
        if not isinstance(binding, HeaderBindingSettings | UnknownHeaderBindingSettings)
    ]
    if len(keys) != len(set(keys)):
        raise ValueError("header_bindings names the same Git provider, or the same kind of binding, twice")


def _check_connectors(connectors: tuple[ConnectorEntry, ...]) -> None:
    selections = [entry for entry in connectors if isinstance(entry, AllConnectorsSettings)]
    if len(selections) > 1:
        raise ValueError("connectors holds more than one all_connectors entry")
    named = [entry for entry in connectors if isinstance(entry, ConnectorSettings)]
    if (problem := connector_declaration_error(named, selections[0] if selections else None)) is not None:
        raise ValueError(problem)


class ProgrammaticToolCallingConfig(BaseModel):
    """Options of programmatic tool calling. Passing them turns the feature on."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    sleep: bool = True
    """Let programs wait with `tools.self.sleep`."""


class Builtins(BaseModel):
    """Built-in features of the agent. Each is on by default, except the experimental `wake_idle_on_commands`; set a
    field to False to opt out.

    File and shell tools are not here: they come from the sandbox `access` level.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    skills: bool = True
    """The `skill` tool, offered while the agent has at least one skill. An agent with it off cannot declare skills."""
    subagents: bool = True
    """Starting subagents. Needs programmatic tool calling. An agent with it off cannot declare subagents."""
    programmatic_tool_calling: bool | ProgrammaticToolCallingConfig = True
    """`run_typescript` and your tools as typed functions, plus `search_tool_functions` when there is
    something to discover. A tool that a program calls runs within the program's time budget, 60 seconds by
    default, and fails with `tool_timeout` once it has run for the whole budget (a synchronous tool keeps
    running): give a slow tool `model_access="direct"`, or raise the budget with
    `Agent(program_timeout_seconds=...)`, or, for every local agent that sets none,
    `agents.local_runtime(program_timeout_seconds=...)`."""
    background_processes: bool | None = None
    """Long-running processes, called from programs. Need `full` sandbox access and programmatic tool calling.

    `None` turns them on when the sandbox supports them.
    """
    wake_idle_on_commands: bool = Field(
        default=False, exclude_if=lambda value: not value, json_schema_extra=EXPERIMENTAL
    )
    """Experimental; whether input from work the agent started, a direct subagent's message or result or a
    background process's end, starts a turn in the idle agent. Off, the input waits for the agent's next turn. Passing
    ``True`` warns ``ExperimentalWarning`` once per process. Subagents inherit it."""

    @model_validator(mode="after")
    def _check_with_the_harness(self) -> Self:
        BuiltinsConfig.model_validate(self, from_attributes=True)
        if self.wake_idle_on_commands:
            # From this validator: pydantic's `__init__`, then the caller's line.
            warn_experimental("Builtins.wake_idle_on_commands", stacklevel=3)
        return self

    @classmethod
    def none(cls) -> Self:
        """No built-in features. With the default `NoSandbox`, the model sees only your tools.

        A sandbox still gives the file and shell tools its `access` level allows.
        """

        return cls(skills=False, subagents=False, programmatic_tool_calling=False, background_processes=False)


class PermissionRule(harness_session.PermissionRule):
    """Whether calls of the tools that match ``tools`` run, ask for an approval or are refused.

    A policy applies the first rule whose ``tools`` match the call's stable tool ID, such as
    ``client.deploy_service``, not the name the model sees; a call that matches no rule gets the
    policy's ``default``. In the rule that applies:

    1. A ``denylist`` pattern matches: deny.
    2. A ``sensitive`` pattern matches: ask.
    3. ``allowlist`` is not empty: allow if a pattern matches, otherwise ask.
    4. Otherwise: the rule's ``decision``.

    Patterns are case-sensitive globs that match the whole text. Argument patterns match the call's
    arguments as JSON with sorted keys, with or without a space after ``:`` and ``,``, such as
    ``'*"environment": "production"*'``. A ``tools`` pattern with no namespace and no wildcard, such
    as ``deploy_service``, matches no tool, so it raises ``ValueError``.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    @model_validator(mode="after")
    def _reject_patterns_that_cannot_match(self) -> Self:
        check_permission_rule(self.tools, allowlist=self.allowlist, denylist=self.denylist, sensitive=self.sensitive)
        return self


class PermissionPolicy(harness_session.PermissionPolicy):
    model_config = ConfigDict(extra="forbid", frozen=True)

    rules: tuple[PermissionRule, ...] = ()


# A number of seconds that JSON can carry, as Agent(...) takes it: a number, never a bool or a string. A stream limit
# of infinity or NaN would never stop a stalled call.
_FiniteSeconds = Annotated[float, Field(strict=True, allow_inf_nan=False)]


class AgentSettings(_SettingsModel):
    """The data of an agent: the arguments of ``agents.Agent(...)`` that are neither code nor secrets.

    A field left out (``None``) is one the settings do not describe: ``experimental.agent_settings(ctx)``
    describes the sandbox's kind, and the network and the bindings other than a ``HeaderBinding`` of a
    ``MistralSandbox``, and also ``model`` and ``reasoning_effort`` for a tool or a hook other than a sandbox hook.
    """

    model: str | None = Field(default=None, exclude_if=_is_none, min_length=1)
    """The model, such as ``"mistral-large-4"``."""
    provider: LlmProvider | None = Field(default=None, exclude_if=_is_none)
    """Whose API serves the model: ``"mistral"``, ``"openai"`` or ``"anthropic"``."""
    instructions: str | None = Field(default=None, exclude_if=_is_none)
    """The instructions to the model."""
    keyed_instructions: dict[harness_session.InstructionsKey, harness_session.InstructionsContent] | None = Field(
        default=None, exclude_if=_is_none
    )
    """Standing instructions that each session starts with, by key, in delivery order."""
    description: str | None = Field(default=None, exclude_if=_is_none)
    """What the agent does, in a sentence."""
    reasoning_effort: ReasoningEffort | None = Field(default=None, exclude_if=_is_none)
    """How much the model reasons, from ``"off"`` to ``"max"``."""
    temperature: float | None = Field(default=None, exclude_if=_is_none, ge=0, le=2, strict=True)
    """The sampling temperature, from ``0`` to ``2``."""
    max_iterations: int | None = Field(default=None, exclude_if=_is_none, gt=0)
    """The most steps of the agent loop in one turn."""
    first_output_timeout_seconds: float | None = Field(default=None, exclude_if=_is_none, gt=0)
    """How long one model call waits for its first output."""
    max_identical_tool_failures: int | None = Field(
        default=None, exclude_if=_is_none, gt=0, strict=True, json_schema_extra=EXPERIMENTAL
    )
    """Experimental. The most times in a row that the same tool call may fail the same way before the turn stops."""
    stream_idle_timeout_seconds: _FiniteSeconds | None = Field(
        default=None, exclude_if=_is_none, gt=0, json_schema_extra=EXPERIMENTAL
    )
    """Experimental. How long a model call may stay silent after its first output before it is stopped."""
    program_timeout_seconds: _FiniteSeconds | None = Field(
        default=None, exclude_if=_is_none, gt=0, le=MAX_PROGRAM_TIMEOUT_SECONDS, json_schema_extra=EXPERIMENTAL
    )
    """Experimental. How long each program the model runs with ``run_typescript`` may run, its tool calls included."""
    bash_timeout: BashTimeout | None = Field(default=None, exclude_if=_is_none, json_schema_extra=EXPERIMENTAL)
    """Experimental. How long a bash command may run: ``default_seconds`` when the call gives no timeout, and at most
    ``max_seconds``."""
    auto_compact_threshold: int | None = Field(default=None, exclude_if=_is_none, gt=0)
    """The number of tokens at which the loop summarizes older turns."""
    permission_mode: Literal["auto", "ask", "deny"] | None = Field(default=None, exclude_if=_is_none)
    """Which tool calls need an approval."""
    permission_policy: PermissionPolicy | None = Field(default=None, exclude_if=_is_none)
    """The permission rules."""
    builtins: Builtins | None = Field(default=None, exclude_if=_is_none)
    """The built-in features."""
    tool_errors: ToolErrors | None = Field(default=None, exclude_if=_is_none)
    """What the model sees when a tool fails unexpectedly: ``"hide"``, ``"show"`` or ``"raise"``."""
    environment: SandboxSettings | None = Field(default=None, exclude_if=_is_none)
    """The agent's sandbox: its ``kind`` (``"none"``, ``"bashkit"`` or ``"mistral"``) and its settings.
    ``None`` when the settings do not describe it, as for a custom or a local sandbox. A kind that a newer release
    adds reads as ``UnknownSandboxSettings``."""
    connectors: tuple[ConnectorEntry, ...] | None = Field(default=None, exclude_if=_is_none)
    """The connectors, each ``{"connector_name": ...}``, or ``{"kind": "all_connectors"}``. A gateway connector,
    such as ``WebSearch()``, is code, like a tool: the settings do not describe it. An entry of a kind that a newer
    release adds reads as ``UnknownConnectorSettings``."""
    mcps: dict[str, RemoteMCPSettings] | None = Field(default=None, exclude_if=_is_none)
    """The MCP servers that are not connectors, by name."""
    skills: tuple[SkillEntry, ...] | None = Field(default=None, exclude_if=_is_none, max_length=SKILLS_MAX_COUNT)
    """The skills, at most 64, each ``{"kind": "local_skill_bundle", "directory": ...}``, ``{"kind":
    "registry_skill", "id": ...}`` or ``{"kind": "all_registry_skills"}``. A kind that a newer release adds reads as
    ``UnknownSkillSettings``. ``None`` for an agent without skills, and for skills the settings cannot name, such as a
    bundle built from its files, a folder outside the agent's ``skills/`` folder, ``agents.SandboxWorkspaceSkills``,
    or more than 64 skills. ``experimental.agent_settings(ctx)`` leaves them out."""

    @model_validator(mode="after")
    def _check_connectors_and_permissions(self) -> Self:
        if self.connectors is not None:
            _check_connectors(self.connectors)
        # The authoring default of a mode the settings leave out.
        check_permissions(self.permission_mode or "auto", has_policy=self.permission_policy is not None)
        return self

    @model_validator(mode="after")
    def _check_skills(self) -> Self:
        if self.skills is not None:
            _check_skills(self.skills)
        return self


def _never_null(schema: dict[str, Any]) -> None:
    # A patch refuses `null`, so its schema does not offer it: a client generated from it never sends one.
    for field in schema.get("properties", {}).values():
        if (options := field.get("anyOf")) is not None:
            kept = [option for option in options if option != {"type": "null"}]
            if len(kept) == 1:
                del field["anyOf"]
                field.update(kept[0])
            else:
                field["anyOf"] = kept
        if "default" in field and field["default"] is None:
            del field["default"]


class _PatchModel(_SettingsModel):
    model_config = ConfigDict(json_schema_extra=_never_null)

    @model_validator(mode="before")
    @classmethod
    def _refuse_null(cls, data: object) -> object:
        if isinstance(data, Mapping):
            if nulls := sorted(str(key) for key, value in data.items() if value is None):
                raise ValueError(f"a patch cannot set null: leave out {', '.join(nulls)} to keep the agent's value")
        return data


class SessionSandboxSettingsPatch(_PatchModel):
    """The changes to the agent's sandbox that a Session's ``agent=`` can name. Which ones an agent takes is listed on
    ``SessionAgentCustomization``; the others raise ``SdkError`` when the session starts. A field left out keeps the
    agent's value."""

    kind: SandboxKind | None = Field(default=None, exclude_if=_is_none)
    """The kind of the sandbox: "none", "bashkit" or "mistral". Left out, the fields apply to the agent's own kind;
    another kind replaces the whole sandbox. A Session cannot set it: only an ``AgentSettingsPatch`` can."""
    supports_background_processes: bool | None = Field(default=None, exclude_if=_is_none)
    """Whether the model can keep commands running in the background. A Session cannot set it: only an
    ``AgentSettingsPatch`` can."""
    instance_type: str | None = Field(default=None, exclude_if=_is_none)
    """The instance size, such as ``"small"``, ``"medium"``, ``"large"`` or ``"2xlarge"``. A Session cannot set it:
    only an ``AgentSettingsPatch`` can."""
    region: str | None = Field(default=None, exclude_if=_is_none)
    """The region the sandbox runs in. A Session cannot set it: only an ``AgentSettingsPatch`` can."""
    name_prefix: str | None = Field(default=None, exclude_if=_is_none)
    """The start of the sandbox's name. A Session cannot set it: only an ``AgentSettingsPatch`` can."""
    ttl_seconds: int | None = Field(default=None, exclude_if=_is_none)
    """How long after its creation Mistral Cloud deletes the sandbox, whatever happens."""
    idle_timeout_seconds: int | None = Field(default=None, exclude_if=_is_none)
    """The seconds idle before the sandbox sleeps."""
    default_exec_timeout_seconds: int | None = Field(default=None, exclude_if=_is_none)
    """The time limit of a command that does not set its own."""
    enable_light_sleep: bool | None = Field(default=None, exclude_if=_is_none)
    """Whether the sandbox uses light sleep, which wakes faster than deep sleep."""
    setup_script_timeout_seconds: int | None = Field(default=None, exclude_if=_is_none)
    """The time limit of ``setup_script``."""
    readiness_max_retries: int | None = Field(default=None, exclude_if=_is_none)
    """How many times the SDK probes the started sandbox before it gives up."""
    readiness_interval_seconds: float | None = Field(default=None, exclude_if=_is_none)
    """The seconds between two readiness probes."""
    readiness_probe_timeout_seconds: int | None = Field(default=None, exclude_if=_is_none)
    """The time limit of one readiness probe."""
    wait_ready_timeout_seconds: int | None = Field(default=None, exclude_if=_is_none)
    """How long the SDK waits for the sandbox to be ready."""
    block_private_ips: bool | None = Field(default=None, exclude_if=_is_none)
    """Whether private and loopback addresses stay refused whatever ``network`` allows. A Session cannot set it:
    only an ``AgentSettingsPatch`` can."""
    header_bindings: tuple[SessionHeaderBindingSettings, ...] | None = Field(default=None, exclude_if=_is_none)
    """The bindings of the sandbox. They replace the agent's own list."""

    @model_validator(mode="after")
    def _only_fields_of_its_kind(self) -> Self:
        # A patch that names its kind holds only that kind's fields; without a kind, the agent's sandbox decides.
        if self.kind is None:
            return self
        settings: dict[SandboxKind, type[_SettingsModel]] = {
            "none": NoSandboxSettings,
            "bashkit": BashkitSandboxSettings,
            "mistral": MistralSandboxSettings,
        }
        if foreign := sorted(self.model_fields_set - set(settings[self.kind].model_fields)):
            raise ValueError(f"a {self.kind!r} sandbox has no {', '.join(foreign)}")
        return self

    @model_validator(mode="after")
    def _one_binding_per_provider(self) -> Self:
        if self.header_bindings is not None:
            _one_binding_per_provider(self.header_bindings)
        return self


class SandboxSettingsPatch(SessionSandboxSettingsPatch):
    """Changes to the agent's sandbox. Without ``kind``, the fields apply to the agent's own kind."""

    instance_id: str | None = Field(default=None, exclude_if=_is_none)
    """A name for the sandbox's folders, together with each session's ID."""
    image: str | None = Field(default=None, exclude_if=_is_none)
    """The container image to run."""
    privileged: bool | None = Field(default=None, exclude_if=_is_none)
    """Whether the container runs privileged."""
    docker_daemon_enabled: bool | None = Field(default=None, exclude_if=_is_none)
    """Whether to start a Docker daemon in the sandbox, which also makes it privileged."""
    docker_daemon_network_mode: str | None = Field(default=None, exclude_if=_is_none)
    """The network mode passed to that Docker daemon."""
    setup_script: str | None = Field(default=None, exclude_if=_is_none, max_length=SESSION_SETUP_SCRIPT_MAX_LENGTH)
    """A shell command run once after the sandbox starts."""
    enable_mesh: bool | None = Field(default=None, exclude_if=_is_none)
    """Whether the Mistral Cloud service mesh is on for the sandbox."""
    network: Network | None = Field(default=None, exclude_if=_is_none)
    """``Network.none()``, the default, or ``Network.all()``."""
    egress: EgressPolicy | None = Field(default=None, exclude_if=_is_none)
    """``EgressPolicy.custom(allow_cidrs=...)``, the IP addresses to open on top of ``Network.none()``."""
    pre_provisioned_sandbox_id: str | None = Field(default=None, exclude_if=_is_none)
    """The ID of a running Mistral Cloud sandbox to use instead of creating one."""
    access: SandboxAccess | None = Field(default=None, exclude_if=_is_none)
    """The sandbox tools the model gets: "files" gives the file tools, "full" adds bash, and "none" gives neither. Left
    out, every level the sandbox supports."""


def _environment_patch_kind(value: object) -> str | None:
    # A patch names no kind, or a known one: either is the patch model.
    tag = _kind_tag(value, UnknownSandboxSettings._known_kinds, default="patch")
    return tag if tag in (None, UNKNOWN_KIND_TAG) else "patch"


# A patch of a newer sandbox kind carries that kind's own fields, which the patch model does not know: it reads as
# `UnknownSandboxSettings`, with every key, and what applies the patch refuses it.
_environment_patch_union = _kind_discriminator(_environment_patch_kind)

type SessionEnvironmentPatch = Annotated[
    Annotated[SessionSandboxSettingsPatch, Tag("patch")] | Annotated[UnknownSandboxSettings, Tag(UNKNOWN_KIND_TAG)],
    _environment_patch_union,
]
"""The changes to the sandbox that one Session may make, or a sandbox of a kind that a newer release adds."""

type EnvironmentPatch = Annotated[
    Annotated[SandboxSettingsPatch, Tag("patch")] | Annotated[UnknownSandboxSettings, Tag(UNKNOWN_KIND_TAG)],
    _environment_patch_union,
]
"""The changes to the agent's sandbox, or a sandbox of a kind that a newer release adds."""


class BuiltinsSettingsPatch(_PatchModel):
    """Changes to the built-in features of an agent. A feature left out keeps the agent's value."""

    skills: bool | None = Field(default=None, exclude_if=_is_none)
    """The `skill` tool, offered while the agent has at least one skill. An agent with it off cannot declare skills."""
    subagents: bool | None = Field(default=None, exclude_if=_is_none)
    """Starting subagents. Needs programmatic tool calling. An agent with it off cannot declare subagents."""
    programmatic_tool_calling: bool | ProgrammaticToolCallingConfig | None = Field(default=None, exclude_if=_is_none)
    """`run_typescript` and your tools as typed functions, plus `search_tool_functions` when there is
    something to discover."""
    background_processes: bool | None = Field(default=None, exclude_if=_is_none)
    """Long-running processes, called from programs. Need `full` sandbox access and programmatic tool calling.
    ``True`` or ``False``: a patch cannot set them back to "on when the sandbox supports them"."""


class SessionAgentSettingsPatch(_PatchModel):
    """The changes to some settings of an agent that one Session may make. A setting left out keeps the agent's
    value."""

    model: str | None = Field(default=None, exclude_if=_is_none, min_length=1)
    """A model name, such as ``"mistral-large-4"``."""
    instructions: str | None = Field(default=None, exclude_if=_is_none, max_length=SESSION_INSTRUCTIONS_MAX_LENGTH)
    """Instructions that replace the agent's own."""
    reasoning_effort: ReasoningEffort | None = Field(default=None, exclude_if=_is_none)
    """How much the model reasons, from ``"off"`` to ``"max"``."""
    temperature: float | None = Field(default=None, exclude_if=_is_none, ge=0, le=2, strict=True)
    """The sampling temperature, from ``0`` to ``2``."""
    max_iterations: int | None = Field(default=None, exclude_if=_is_none, gt=0)
    """The most steps of the agent loop in one turn."""
    first_output_timeout_seconds: float | None = Field(default=None, exclude_if=_is_none, gt=0)
    """How long one model call waits for its first output."""
    bash_timeout: BashTimeout | None = Field(default=None, exclude_if=_is_none, json_schema_extra=EXPERIMENTAL)
    """Experimental. How long a bash command may run: ``default_seconds`` when the call gives no timeout, and at most
    ``max_seconds``."""
    auto_compact_threshold: int | None = Field(default=None, exclude_if=_is_none, gt=0)
    """The number of tokens at which the loop summarizes older turns."""
    builtins: BuiltinsSettingsPatch | None = Field(default=None, exclude_if=_is_none)
    """Built-in features to turn on or off. A feature left out keeps the agent's value."""
    environment: SessionEnvironmentPatch | None = Field(default=None, exclude_if=_is_none)
    """Changes to the sandbox: the arguments of ``agents.MistralSandbox`` or ``agents.BashkitSandbox``. A key left
    out keeps the agent's value, and a list replaces the agent's. ``header_bindings`` takes ``{"kind":
    "mistral_api"}``, ``{"kind": "workspace_header_bindings"}`` and the ``git_provider`` bindings of Sandbox Proxy. A
    kind that a newer release adds reads as ``agents.UnknownSandboxSettings``, and what applies the patch refuses it."""
    connectors: tuple[ConnectorEntry, ...] | None = Field(default=None, exclude_if=_is_none)
    """Connectors, each ``{"connector_name": ...}`` with the options of ``agents.connector``, or
    ``{"kind": "all_connectors"}`` with the options of ``agents.all_connectors``. They replace the agent's, except
    its gateway connectors, such as ``WebSearch()``, which are code: an empty list leaves only those. A Session
    cannot name a gateway connector, and its connector and credentials names may use only letters, digits, ``_``,
    ``.`` and ``-``."""
    skills: tuple[SkillEntry, ...] | None = Field(default=None, exclude_if=_is_none, max_length=SKILLS_MAX_COUNT)
    """Skills, as ``AgentSettings.skills`` holds them: at most 64. They replace the agent's: an empty list leaves
    none. A ``local_skill_bundle`` names a folder of the agent's ``skills/`` folder, which the agent's code ships:
    settings cannot bring a skill's files. A Session takes ``all_registry_skills``, which reads the AI Registry as
    its user, and no ``registry_skill``."""

    @model_validator(mode="after")
    def _check_connectors(self) -> Self:
        if self.connectors is not None:
            _check_connectors(self.connectors)
        return self

    @model_validator(mode="after")
    def _check_skills(self) -> Self:
        if self.skills is not None:
            _check_skills(self.skills)
        return self


class AgentSettingsPatch(SessionAgentSettingsPatch):
    """Changes to some settings of an agent. A setting left out keeps the agent's value.

    It has every setting of ``AgentSettings`` except ``description``, which describes the agent itself. A patch
    sets values, and never removes one: it cannot clear the agent's ``egress`` or ``permission_policy``. So no
    patch opens the network of a sandbox with a custom ``egress``, or sets ``permission_mode`` to ``"ask"`` or
    ``"deny"`` on an agent with a ``permission_policy``: the merged settings refuse both.
    """

    provider: LlmProvider | None = Field(default=None, exclude_if=_is_none)
    """Whose API serves the model: ``"mistral"``, ``"openai"`` or ``"anthropic"``."""
    permission_mode: Literal["auto", "ask", "deny"] | None = Field(default=None, exclude_if=_is_none)
    """Which tool calls need an approval, as ``Agent(permission_mode=...)``."""
    permission_policy: PermissionPolicy | None = Field(default=None, exclude_if=_is_none)
    """Permission rules. They replace the agent's rules."""
    tool_errors: ToolErrors | None = Field(default=None, exclude_if=_is_none)
    """What the model sees when a tool fails unexpectedly: ``"hide"``, ``"show"`` or ``"raise"``."""
    keyed_instructions: dict[harness_session.InstructionsKey, harness_session.InstructionsContent] | None = Field(
        default=None, exclude_if=_is_none
    )
    """Standing instructions that each session starts with, by key. They replace the agent's."""
    max_identical_tool_failures: int | None = Field(
        default=None, exclude_if=_is_none, gt=0, strict=True, json_schema_extra=EXPERIMENTAL
    )
    """Experimental. The most times in a row that the same tool call may fail the same way before the turn stops."""
    stream_idle_timeout_seconds: _FiniteSeconds | None = Field(
        default=None, exclude_if=_is_none, gt=0, json_schema_extra=EXPERIMENTAL
    )
    """Experimental. How long a model call may stay silent after its first output before it is stopped."""
    program_timeout_seconds: _FiniteSeconds | None = Field(
        default=None, exclude_if=_is_none, gt=0, le=MAX_PROGRAM_TIMEOUT_SECONDS, json_schema_extra=EXPERIMENTAL
    )
    """Experimental. How long each program the model runs with ``run_typescript`` may run, its tool calls included."""
    mcps: dict[str, RemoteMCPSettings] | None = Field(default=None, exclude_if=_is_none)
    """MCP servers by name, each with the options of ``agents.RemoteMCP``. They replace the agent's."""
    environment: EnvironmentPatch | None = Field(default=None, exclude_if=_is_none)
    """Changes to the sandbox: the arguments of ``agents.MistralSandbox`` or ``agents.BashkitSandbox``. A key left
    out keeps the agent's value, and a list replaces the agent's. ``header_bindings`` takes ``{"kind":
    "mistral_api"}``, ``{"kind": "workspace_header_bindings"}`` and the ``git_provider`` bindings of Sandbox Proxy. A
    kind that a newer release adds reads as ``agents.UnknownSandboxSettings``, and what applies the patch refuses it."""

    @field_validator("permission_policy")
    @classmethod
    def _permission_policy_size(cls, value: PermissionPolicy | None) -> PermissionPolicy | None:
        if value is not None and len(to_json(value)) > SESSION_PERMISSION_POLICY_MAX_BYTES:
            raise ValueError(f"permission_policy is over {SESSION_PERMISSION_POLICY_MAX_BYTES} bytes of JSON")
        return value

    @model_validator(mode="after")
    def _check_permissions(self) -> Self:
        # A patch that sets one of the two is checked once merged with the agent's other.
        if self.permission_mode is not None:
            check_permissions(self.permission_mode, has_policy=self.permission_policy is not None)
        return self


# The settings that only the agent's code sets, which `SessionAgentSettingsPatch` leaves out. `provider` runs
# with the worker's credential for another provider; the worker's tool handlers keep the `tool_errors` they
# were registered with; `permission_mode` and `permission_policy` are the author's guardrails around the tools,
# connectors and secrets that a Session keeps.
_AGENT_ONLY_SETTINGS = ("permission_mode", "permission_policy", "provider", "tool_errors")
# The worker would connect to any address, private ones included, until the MCP host refuses them.
_NOT_YET_SESSION_SETTINGS = ("mcps",)
# Sandbox settings that act with the platform's or the worker host's authority, that name the worker's files,
# or that change the author's guardrails around the sandbox: its tools, network and code.
_AGENT_ONLY_SANDBOX_SETTINGS = (
    "access",
    "docker_daemon_enabled",
    "docker_daemon_network_mode",
    "egress",
    "enable_mesh",
    "image",
    "instance_id",
    "network",
    "pre_provisioned_sandbox_id",
    "privileged",
    "setup_script",
)


def session_refused_settings(data: Mapping[str, object]) -> list[str]:
    """Why a Session's ``agent`` names a setting that only the agent's code sets, for each one it names."""

    issues = [f"{name} is set by the agent's code, not by a Session" for name in _AGENT_ONLY_SETTINGS if name in data]
    issues.extend(f"{name} cannot be changed by a Session yet" for name in _NOT_YET_SESSION_SETTINGS if name in data)
    environment = data.get("environment")
    # A sandbox of a newer kind has that kind's own rules: what applies it refuses it (`unknown_kinds`).
    if isinstance(environment, Mapping) and _environment_patch_kind(environment) != UNKNOWN_KIND_TAG:
        issues.extend(
            f"environment.{name} is set by the agent's code, not by a Session"
            for name in _AGENT_ONLY_SANDBOX_SETTINGS
            if name in environment
        )
        bindings = environment.get("header_bindings")
        if isinstance(bindings, Sequence):
            issues.extend(
                f"environment.header_bindings: a {kind} binds a secret, which only the agent's code does"
                for kind in sorted(
                    _AGENT_ONLY_BINDING_KINDS
                    & {str(binding.get("kind")) for binding in bindings if isinstance(binding, Mapping)}
                )
            )
    return issues


# What every worker has applied since Sessions could change their agent: the completion's settings.
_COMPLETION_SETTINGS = frozenset({"model", "reasoning_effort", "additional_instructions"})


PLATFORM_AGENT_SESSION_SETTINGS: Final = frozenset(
    {"environment.header_bindings", "auto_compact_threshold", "connectors", "skills"}
)
"""What a Session may change on a Mistral platform agent (a name with a dot).
A setting joins this list when a product needs it, with its bounds. ``connectors`` replaces the agent's connectors,
except its gateway connectors, which are code; no Session connector runs as the deployment
(``session_patch_issues``). ``skills`` replaces the agent's skills; a local skill is one of the folders of the
agent's ``skills/`` folder, never a skill the Session brings."""

WORKER_SESSION_SETTINGS: Final = frozenset(
    {
        "instructions",
        "temperature",
        "max_iterations",
        "first_output_timeout_seconds",
        "bash_timeout",
        "auto_compact_threshold",
        "builtins",
        "connectors",
        "environment.ttl_seconds",
        "environment.idle_timeout_seconds",
        "environment.default_exec_timeout_seconds",
        "environment.enable_light_sleep",
        "environment.setup_script_timeout_seconds",
        "environment.readiness_max_retries",
        "environment.readiness_interval_seconds",
        "environment.readiness_probe_timeout_seconds",
        "environment.wait_ready_timeout_seconds",
        "environment.header_bindings",
    }
)
"""What a Session may change beyond the completion's settings on an ``agents serve``, ``agents deploy`` or shared
worker agent: what the shared worker runs as an agent's settings, except the author's guardrails, which only the
agent's settings set (``session_refused_settings``), and the sandbox's kind: a Session never adds a sandbox, and
with it a shell, that the author did not give the agent. The shared worker checks the agent's settings with the
Session's again, with its own bounds.

The Agents API takes them only for a caller who may update the agent, and on an ``agents serve`` or
``agents deploy`` agent only when its workers run a release that applies each one; an older worker refuses them. The
worker cannot tell who started a Session, so a Session Workflow started without the Agents API takes them from
anyone allowed to start it, as its attested caller.

A list of its own, unlike a platform agent's, whose worker ships with the control plane: a setting joins it with the
first release whose workers apply it, which the Agents API checks before it takes the setting."""


CONTROL_PLANE_SESSION_SETTINGS: Final = frozenset({"environment.instance_type"})
"""What the control plane itself sets on a platform agent's Session, such as the sandbox size it gives some users. A
client may not: the control plane refuses them in a Session's request, and the worker takes them. Unlike
``PLATFORM_AGENT_SESSION_SETTINGS``, the worker does not bound them: it cannot tell who started the Session, so whoever
can start its Workflow directly picks any size, billed sizes included."""


def settings_the_agent_refuses(patch: SessionAgentSettingsPatch, *, platform_agent: bool, on_worker: bool) -> list[str]:
    """The settings that ``patch`` changes and the agent does not take, as ``changed_settings`` names them.

    ``on_worker``: the worker's check, which also takes ``CONTROL_PLANE_SESSION_SETTINGS`` on a platform agent. The
    worker cannot tell who started the Session; the control plane refuses them from a client.
    """

    allowed = PLATFORM_AGENT_SESSION_SETTINGS if platform_agent else WORKER_SESSION_SETTINGS
    if platform_agent and on_worker:
        allowed |= CONTROL_PLANE_SESSION_SETTINGS
    return sorted(changed_settings(patch) - allowed)


def changed_settings(patch: SessionAgentSettingsPatch) -> frozenset[str]:
    """The settings that ``patch`` changes beyond the completion's, as paths such as ``"environment.ttl_seconds"``.

    The completion's settings (``model``, ``reasoning_effort`` and a Session's ``additional_instructions``)
    are left out: every agent takes them. ``instructions`` is counted.
    """

    paths = {name for name in patch.model_fields_set if name not in _COMPLETION_SETTINGS and name != "environment"}
    if patch.environment is not None:
        paths.update(f"environment.{name}" for name in patch.environment.model_fields_set)
    return frozenset(paths)


def session_patch_issues(patch: SessionAgentSettingsPatch) -> list[str]:
    """Every value of the patch that one Session may not set, whatever the agent.

    A Session acts as its caller: it may not lift the worker's own protections or act as the deployment.
    """

    issues: list[str] = []
    if isinstance(patch.environment, SessionSandboxSettingsPatch) and patch.environment.block_private_ips is False:
        issues.append("environment.block_private_ips cannot be turned off by a Session")
    for entry in patch.connectors or ():
        if not isinstance(entry, ConnectorSettings):
            continue
        if entry.run_as == "deployment":
            issues.append(f"connector {entry.connector_name!r} cannot run as the deployment in a Session")
        if entry.connector_name in GATEWAY_CONNECTOR_NAMES:
            # The worker keeps the agent's gateway connectors next to the Session's: refused here, before the
            # Session is stored, rather than by the worker once it is stored.
            issues.append(f"connector {entry.connector_name!r} comes from the agent's code: a Session keeps it")
        issues.extend(
            f"connector name {name!r} may use only letters, digits, '_', '.' and '-', and cannot be '.' or '..'"
            for name in (entry.connector_name, entry.credentials_name)
            if name is not None and not URL_PATH_SAFE_CONNECTOR_NAME.fullmatch(name)
        )
    if any(isinstance(entry, RegistrySkillSettings) for entry in patch.skills or ()):
        # The worker reads a declared Registry skill with the deployment's credential: one that a Session names would
        # reach the Registry as the deployment. `all_registry_skills` reads it as the Session's user.
        issues.append("a Session's skills cannot name a registry_skill: use all_registry_skills")
    return issues


# Merged key by key; every other setting is replaced whole.
_MERGED_BY_KEY = frozenset({"environment", "builtins"})


def _merge(current: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
    """``current`` with ``patch`` over it: ``environment`` and ``builtins`` merge key by key, an ``environment`` of
    another kind and any other value replace."""

    merged = dict(current)
    for name, value in patch.items():
        held = merged.get(name)
        if name not in _MERGED_BY_KEY or not isinstance(held, dict):
            merged[name] = value
        elif name == "environment" and value.get("kind", held.get("kind")) != held.get("kind"):
            merged[name] = value
        else:
            merged[name] = {**held, **value}
    return merged


def apply_patch(settings: AgentSettings, patch: AgentSettingsPatch) -> AgentSettings:
    """The agent's settings with the patch applied, validated as a whole."""

    # A patch holds no null, so the dump writes exactly what it sets, with the full value of each.
    changes = patch.model_dump(mode="json")
    if "environment" in changes and settings.environment is None and "kind" not in changes["environment"]:
        raise ValueError("the settings do not describe the agent's environment: the patch must give its kind")
    if (
        "environment" in changes
        and isinstance(settings.environment, UnknownSandboxSettings)
        and "kind" not in changes["environment"]
    ):
        # This release cannot tell which of the newer kind's settings the patch would change.
        raise ValueError(
            f"the agent's environment has kind {settings.environment.kind!r}, which this release does not know: "
            "the patch must give its kind"
        )
    return AgentSettings.model_validate(_merge(settings.model_dump(mode="json"), changes))


def unknown_kinds(settings: AgentSettings | AgentSettingsPatch | SessionAgentSettingsPatch) -> list[str]:
    """Each entry of ``settings`` of a kind that this release does not know, as ``path (kind)``.

    The settings read such an entry, so that a reader that only stores or forwards them keeps it. What would run
    the settings refuses them while this list is not empty. Every open union's entries are found, wherever they are.
    """

    found: list[str] = []

    def walk(value: object, path: str) -> None:
        match value:
            case _UnknownKindSettings():
                found.append(f"{path} ({value.kind!r})")
            case BaseModel():
                for name in type(value).model_fields:
                    if (child := getattr(value, name)) is not None:
                        walk(child, f"{path}.{name}" if path else name)
            case tuple() | list():
                for index, item in enumerate(value):
                    walk(item, f"{path}[{index}]")

    walk(settings, "")
    return found


def settings_refusal_reasons(error: ValueError) -> str:
    """Why ``apply_patch`` refused the settings, without their values: a validation error quotes its input, which
    holds the agent's own settings, such as its instructions."""

    if not isinstance(error, ValidationError):
        return str(error)
    return "; ".join(
        f"{'.'.join(str(part) for part in issue['loc']) or 'settings'}: {issue['msg']}"
        for issue in error.errors(include_url=False, include_input=False, include_context=False)
    )


def merge_patches[PatchT: SessionAgentSettingsPatch](first: PatchT, then: PatchT) -> PatchT:
    """One patch that applies ``first``, then ``then``, with the rules of ``apply_patch``.

    ``then``'s values win. An ``environment`` that names another kind than ``first``'s, or a kind that ``first``
    leaves out, replaces ``first``'s ``environment`` whole: its settings may not belong to that kind.
    """

    merged = _merge(first.model_dump(mode="json", exclude_unset=True), then.model_dump(mode="json", exclude_unset=True))
    return type(first).model_validate(merged)


__all__ = [
    "SESSION_INSTRUCTIONS_MAX_LENGTH",
    "SESSION_PERMISSION_POLICY_MAX_BYTES",
    "SESSION_SETUP_SCRIPT_MAX_LENGTH",
    "GATEWAY_CONNECTOR_NAMES",
    "URL_PATH_SAFE_CONNECTOR_NAME",
    "LOCAL_SKILLS_FOLDER",
    "SKILLS_MAX_COUNT",
    "SKILL_DIRECTORY",
    "ReasoningEffort",
    "AgentSettings",
    "AgentSettingsPatch",
    "AllConnectorsSettings",
    "AllRegistrySkillsSettings",
    "BashkitSandboxSettings",
    "Builtins",
    "BuiltinsSettingsPatch",
    "ConnectorEntry",
    "ConnectorSettings",
    "EgressPolicy",
    "HeaderBindingSettings",
    "LocalSkillBundleSettings",
    "MistralSandboxSettings",
    "Network",
    "NoSandboxSettings",
    "PermissionPolicy",
    "PermissionRule",
    "ProgrammaticToolCallingConfig",
    "RegistrySkillSettings",
    "RemoteMCPSettings",
    "SandboxHeaderBindingSettings",
    "SandboxSettings",
    "SandboxSettingsPatch",
    "SessionAgentSettingsPatch",
    "SessionHeaderBindingSettings",
    "UNKNOWN_KIND_TAG",
    "UnknownConnectorSettings",
    "UnknownHeaderBindingSettings",
    "UnknownSandboxSettings",
    "SessionSandboxSettingsPatch",
    "SkillEntry",
    "UnknownSkillSettings",
    "skill_key",
    "apply_patch",
    "unknown_kinds",
    "settings_refusal_reasons",
    "merge_patches",
    "CONTROL_PLANE_SESSION_SETTINGS",
    "PLATFORM_AGENT_SESSION_SETTINGS",
    "WORKER_SESSION_SETTINGS",
    "changed_settings",
    "settings_the_agent_refuses",
    "session_patch_issues",
]
