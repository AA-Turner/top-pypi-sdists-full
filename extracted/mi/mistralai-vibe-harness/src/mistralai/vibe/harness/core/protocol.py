"""Python models for the Harness Core Step Protocol wire contract."""

import hashlib
from typing import Annotated, Any, Literal, Self, assert_never

from pydantic import (
    AfterValidator,
    AliasChoices,
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    RootModel,
    TypeAdapter,
    field_validator,
    model_serializer,
    model_validator,
)
from pydantic.json_schema import SkipJsonSchema

from mistralai.vibe.harness.session_values import (
    INSTRUCTIONS_KEY_MAX_LENGTH,
    INSTRUCTIONS_KEY_PATTERN,
    UnknownValue,
    reject_core_instructions_key,
    require_absolute_skill_path,
)

type JsonObject = dict[str, JsonValue]
# A JSON object the Runtime passes through and never reads node by node, such as a tool's JSON
# Schema or an MCP tool's _meta. It is validated as an object and not as a JsonValue: pydantic
# checks each JsonValue node with a Python callable, which made the tool catalog most of the
# cost of reading back a carried Session state, and a Session reopens from it on every
# continue-as-new and every replay of its Workflow. The values and their JSON stay the same.
# The Session API's JsonSchema is the same type. Unlike JsonValue, it keeps references: read from
# Python data, nested objects are shared with the input, so copy a schema before changing it, as
# every transform of one here does. Every producer is JSON, so no non-JSON value reaches it.
type JsonPassthroughObject = dict[str, Any]
type JsonSchema = bool | JsonPassthroughObject

type HookPoint = Literal[
    "pre_agent_turn",
    "pre_llm_call",
    "post_llm_call",
    "post_compaction",
    "post_agent_turn",
    "pre_tool_call",
    "post_tool_call",
]


class ProtocolModel(BaseModel):
    model_config = ConfigDict(extra="forbid", serialize_by_alias=True)


class ProvidedToolDefinition(ProtocolModel):
    name: str
    description: str = ""
    input_schema: JsonSchema = Field(default_factory=dict)
    output_schema: JsonSchema | None = None
    exposure: Literal["programmatic", "direct", "direct_and_programmatic"]
    direct_name: str | None = Field(default=None, exclude_if=lambda value: value is None)


class ConnectorToolGroupMetadata(ProtocolModel):
    type: Literal["connector"] = "connector"
    connector_id: Annotated[str, Field(min_length=1)]


class SkillDefinition(ProtocolModel):
    name: str
    description: Annotated[str, Field(min_length=1)]
    path: Annotated[str, Field(pattern="(?:^|[\\\\/])SKILL\\.md$")]

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        if not _is_skill_name(value):
            raise ValueError(
                "skill name must be an Agent Skill name or a Runtime-qualified namespace:name alias"
            )
        return value

    @field_validator("description", "path")
    @classmethod
    def reject_whitespace_only(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("value must not be blank")
        return value

    @field_validator("path")
    @classmethod
    def require_absolute_path(cls, value: str) -> str:
        return require_absolute_skill_path(value)


def skill_catalog_fingerprint(skills: list[SkillDefinition]) -> str:
    digest = hashlib.sha256()
    for skill in sorted(skills, key=lambda value: value.name.encode("utf-8")):
        for value in (skill.name, skill.description, skill.path):
            encoded = value.encode("utf-8")
            digest.update(len(encoded).to_bytes(4, "big"))
            digest.update(encoded)
    return digest.hexdigest()


class ToolGroupDefinition(ProtocolModel):
    name: str
    description: str = ""
    metadata: ConnectorToolGroupMetadata | None = None
    icon_url: str | None = None
    tools: list[ProvidedToolDefinition] = Field(default_factory=list)
    # The group's skills: Core lists them with the group's connector entry in
    # `search_tool_functions` results instead of the skill catalog.
    skills: list[SkillDefinition] = Field(default_factory=list, exclude_if=lambda value: not value)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        if not is_programmatic_identifier(value):
            raise ValueError("tool group name must be a valid TypeScript identifier")
        return value

    @model_validator(mode="after")
    def validate_tools(self) -> Self:
        names: set[str] = set()
        for tool in self.tools:
            if not is_programmatic_identifier(tool.name):
                raise ValueError(
                    f"tool function {tool.name!r} must be a valid TypeScript identifier"
                )
            if tool.name in names:
                raise ValueError(f"duplicate tool function {self.name}.{tool.name}")
            names.add(tool.name)
        return self


class KnowledgeFolderDefinition(ProtocolModel):
    name: str
    description: str
    path: str
    access: Literal["read_only", "read_write"]


class AgentTypeDefinition(ProtocolModel):
    name: str
    description: str
    path: str = Field(default="", exclude_if=lambda value: not value)


class HarnessHookToolKey(ProtocolModel):
    target: Literal["self", "filesystem", "process", "provided", "skill", "subagent", "session"]
    qualified_name: Annotated[str, Field(min_length=1)]


class AlwaysHookSelector(ProtocolModel):
    type: Literal["always"] = "always"


class ToolKeysHookSelector(ProtocolModel):
    type: Literal["tool_keys"] = "tool_keys"
    tool_keys: Annotated[list[HarnessHookToolKey], Field(min_length=1)]


type HarnessHookSelector = Annotated[
    AlwaysHookSelector | ToolKeysHookSelector,
    Field(discriminator="type"),
]


class HarnessHookBinding(ProtocolModel):
    id: Annotated[str, Field(min_length=1)]
    point: HookPoint
    order: Annotated[int, Field(ge=0)]
    selector: HarnessHookSelector


class HarnessCapabilitySet(ProtocolModel):
    tool_groups: list[ToolGroupDefinition] = Field(default_factory=list)
    skills: list[SkillDefinition] = Field(default_factory=list)
    knowledge_folders: list[KnowledgeFolderDefinition] = Field(default_factory=list)
    agent_types: list[AgentTypeDefinition] = Field(default_factory=list)
    hook_bindings: list[HarnessHookBinding] = Field(default_factory=list)
    sign_in: bool = Field(default=False, exclude_if=lambda value: not value)
    """The Runtime can ask the user to sign in, so Core offers `request_sign_in`."""
    list_unauthenticated_sources: bool = Field(default=False, exclude_if=lambda value: not value)
    """With `sign_in`, Core also offers `list_unauthenticated_sources`."""


class PluginContextDefinition(ProtocolModel):
    name: str
    description: str
    path: str
    capabilities: HarnessCapabilitySet = Field(default_factory=HarnessCapabilitySet)


def catalog_skills(
    skills: list[SkillDefinition], plugins: list[PluginContextDefinition]
) -> list[SkillDefinition]:
    """Every skill Core gets and the fingerprint covers: the agent's, then each plugin's."""
    return [*skills, *(skill for plugin in plugins for skill in plugin.capabilities.skills)]


def catalog_hook_bindings(
    hook_bindings: list[HarnessHookBinding], plugins: list[PluginContextDefinition]
) -> list[HarnessHookBinding]:
    """Every Hook binding Core dispatches: the agent's, then each plugin context's.

    `HookBindingIndex::from_config` reads the bindings of every capability set Core is given,
    plugin contexts included (`core/capabilities.rs:104`, `:140`), so a reader that takes the
    agent's set alone selects fewer Hooks than Core does. Order is not decided here: Core orders
    every binding by `order`, which it refuses to let two bindings share.
    """
    return [
        *hook_bindings,
        *(binding for plugin in plugins for binding in plugin.capabilities.hook_bindings),
    ]


class DisabledRuntimeToolFeature(ProtocolModel):
    mode: Literal["disabled"] = "disabled"


class EnabledRuntimeToolFeature(ProtocolModel):
    mode: Literal["enabled"] = "enabled"


class EnabledAgentTools(EnabledRuntimeToolFeature):
    conversation_forking: bool = False
    operations: list[Literal["list_configs", "list", "spawn", "send_message", "interrupt"]] = Field(
        default_factory=lambda: ["list_configs", "list", "spawn", "send_message", "interrupt"]
    )
    # The tree policy's setting. Core leaves the continue hint out of unfinished results when
    # a message does not start a turn in an idle child.
    idle_message_starts: Literal["direct_children", "none"] = Field(
        default="direct_children", exclude_if=lambda value: value == "direct_children"
    )
    # The tree policy's setting. When a child's result starts a turn in this idle agent, Core
    # tells the model it may end its turn while children work.
    children_wake_idle_parent: bool = Field(default=False, exclude_if=lambda value: not value)
    # The tree policy's setting: maximum concurrent active non-root subagent turns in the tree.
    concurrent_child_turn_limit: Annotated[int, Field(gt=0)] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    # The tree policy's setting: maximum subagent nesting depth below '/root'.
    max_depth: Annotated[int, Field(gt=0)] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    # This agent's depth below '/root' (0 for '/root'); Core uses it with `max_depth` for guidance.
    current_depth: Annotated[int, Field(ge=0)] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )


AgentToolFeature = Annotated[
    DisabledRuntimeToolFeature | EnabledAgentTools,
    Field(discriminator="mode"),
]


RuntimeToolFeature = Annotated[
    DisabledRuntimeToolFeature | EnabledRuntimeToolFeature,
    Field(discriminator="mode"),
]


class EnabledBackgroundProcesses(EnabledRuntimeToolFeature):
    # The tree policy's setting. When a process's end starts a turn in this idle agent, Core
    # tells the model it may end its turn while processes run.
    ends_wake_idle_agent: bool = Field(default=False, exclude_if=lambda value: not value)


BackgroundProcessFeature = Annotated[
    DisabledRuntimeToolFeature | EnabledBackgroundProcesses,
    Field(discriminator="mode"),
]


type ReadFileDocuments = Literal["unsupported", "extracted_text"]
type ReadFileImages = Literal["unsupported", "extracted_text", "native"]


class ReadFileSupport(ProtocolModel):
    documents: ReadFileDocuments = Field(
        default="unsupported", exclude_if=lambda value: value == "unsupported"
    )
    images: ReadFileImages = Field(
        default="unsupported", exclude_if=lambda value: value == "unsupported"
    )


class EnabledFileSystem(EnabledRuntimeToolFeature):
    read_file: ReadFileSupport = Field(
        default_factory=ReadFileSupport,
        exclude_if=lambda value: value == ReadFileSupport(),
    )


FileSystemFeature = Annotated[
    DisabledRuntimeToolFeature | EnabledFileSystem,
    Field(discriminator="mode"),
]


class WhenConfiguredSkills(ProtocolModel):
    mode: Literal["when_configured"] = "when_configured"


SkillsFeature = Annotated[
    DisabledRuntimeToolFeature | WhenConfiguredSkills | EnabledRuntimeToolFeature,
    Field(discriminator="mode"),
]


class EnabledModelWait(EnabledRuntimeToolFeature):
    external_input: bool = Field(default=False, exclude_if=lambda value: not value)


ModelWaitFeature = Annotated[
    DisabledRuntimeToolFeature | EnabledModelWait,
    Field(discriminator="mode"),
]


class DisabledLargeOutputPolicy(ProtocolModel):
    mode: Literal["disabled"] = "disabled"


class FilesystemLargeOutputPolicy(ProtocolModel):
    mode: Literal["filesystem"] = "filesystem"
    max_output_tokens: Annotated[int, Field(gt=0)] | SkipJsonSchema[None] = Field(
        default_factory=lambda: None,
        exclude_if=lambda value: value is None,
    )
    model_visible_output_tokens: Annotated[int, Field(gt=0)] | SkipJsonSchema[None] = Field(
        default_factory=lambda: None,
        exclude_if=lambda value: value is None,
    )

    @field_validator("max_output_tokens", "model_visible_output_tokens", mode="before")
    @classmethod
    def reject_explicit_null_limits(cls, value: object) -> object:
        if value is None:
            raise ValueError("large-output limits must be omitted or positive integers")
        return value

    @model_validator(mode="after")
    def validate_limits(self) -> Self:
        if (
            self.max_output_tokens is not None
            and self.model_visible_output_tokens is not None
            and self.model_visible_output_tokens > self.max_output_tokens
        ):
            raise ValueError(
                "model_visible_output_tokens must be less than or equal to max_output_tokens"
            )
        return self


LargeOutputPolicy = Annotated[
    DisabledLargeOutputPolicy | FilesystemLargeOutputPolicy,
    Field(discriminator="mode"),
]


class BashSettings(ProtocolModel):
    """How the bash tool is offered beyond its command environment."""

    descriptions: RuntimeToolFeature = Field(default_factory=DisabledRuntimeToolFeature)
    """`enabled` offers the model an optional `description` on the bash and
    `process.start` inputs, a short line a Host may show the user in place of the
    command."""


class BashTimeoutSettings(ProtocolModel):
    """How long a bash command may run, in seconds, as the Host's Runtime runs it.

    Core has no values of its own: it puts these in the bash schema and gives a call
    without `timeout_seconds` the default. Core takes both as JSON safe
    integers, at most 2**53 - 1, so a larger value is refused before a session
    starts.
    """

    default_seconds: Annotated[int, Field(gt=0, le=9007199254740991)]
    max_seconds: Annotated[int, Field(gt=0, le=9007199254740991)]

    @model_validator(mode="after")
    def validate_timeouts(self) -> Self:
        if self.default_seconds > self.max_seconds:
            raise ValueError("default_seconds must be less than or equal to max_seconds")
        return self


class UnixCommandEnvironment(ProtocolModel):
    mode: Literal["unix"] = "unix"


class GitBashCommandEnvironment(ProtocolModel):
    mode: Literal["git_bash"] = "git_bash"


class PowerShellCommandEnvironment(ProtocolModel):
    mode: Literal["powershell"] = "powershell"


InMemoryBashUnavailableCapability = Literal[
    "network",
    "archives",
    "timing",
    "binary_documents",
]


class InMemoryBashCommandEnvironment(ProtocolModel):
    mode: Literal["in_memory_bash"] = "in_memory_bash"
    unavailable_capabilities: list[InMemoryBashUnavailableCapability] = Field(
        default_factory=list,
        exclude_if=lambda value: not value,
        json_schema_extra={"uniqueItems": True},
    )

    @field_validator("unavailable_capabilities")
    @classmethod
    def reject_duplicate_capabilities(
        cls,
        value: list[InMemoryBashUnavailableCapability],
    ) -> list[InMemoryBashUnavailableCapability]:
        _reject_duplicates("unavailable capability", list(value))
        return value


class DisabledCommandEnvironment(ProtocolModel):
    mode: Literal["disabled"] = "disabled"


CommandEnvironment = Annotated[
    DisabledCommandEnvironment
    | UnixCommandEnvironment
    | GitBashCommandEnvironment
    | PowerShellCommandEnvironment
    | InMemoryBashCommandEnvironment,
    Field(discriminator="mode"),
]


class DisabledCompactionPolicy(ProtocolModel):
    mode: Literal["disabled"] = "disabled"


class AutomaticCompactionPolicy(ProtocolModel):
    """Compacts when model input reaches `ModelFacts.compaction_threshold`."""

    mode: Literal["automatic"] = "automatic"


CompactionPolicy = Annotated[
    DisabledCompactionPolicy | AutomaticCompactionPolicy,
    Field(discriminator="mode"),
]


class DisabledOutputLimitRecovery(ProtocolModel):
    mode: Literal["disabled"] = "disabled"


class RetryOutputLimitRecovery(ProtocolModel):
    mode: Literal["retry"] = "retry"
    max_retries: Annotated[int, Field(gt=0)]


OutputLimitRecovery = Annotated[
    DisabledOutputLimitRecovery | RetryOutputLimitRecovery,
    Field(discriminator="mode"),
]


class TurnSettings(ProtocolModel):
    post_compaction_context_percent: int = Field(
        default=25, strict=True, ge=0, le=100, exclude_if=lambda value: value == 25
    )
    max_iterations: Annotated[int, Field(gt=0)] | None = None
    # Omitted when unset, so settings without the limit serialize unchanged.
    max_identical_tool_failures: Annotated[int, Field(gt=0)] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    # Omitted when disabled, so settings without recovery serialize unchanged.
    output_limit_recovery: OutputLimitRecovery = Field(
        default_factory=DisabledOutputLimitRecovery,
        exclude_if=lambda value: isinstance(value, DisabledOutputLimitRecovery),
    )


class NotificationSettings(ProtocolModel):
    pending_count: int = Field(default=1000, gt=0)
    pending_bytes: int = Field(default=1024 * 1024, gt=0)
    recent_ids: int = Field(default=1000, gt=0)


class FixedImageCostRule(ProtocolModel):
    """Every delivered native image counts as the same number of tokens."""

    kind: Literal["fixed"] = "fixed"
    tokens: Annotated[int, Field(gt=0)]


ImageCostRule = Annotated[FixedImageCostRule, Field(discriminator="kind")]


type InputModality = Literal["text", "image"]


class ModelFacts(ProtocolModel):
    """What the Runtime knows about the model; Core has no defaults for it."""

    context_window: Annotated[int, Field(gt=0)]
    compaction_threshold: Annotated[int, Field(gt=0)]
    compaction_threshold_max: Annotated[int, Field(gt=0)]
    # The kinds of input the model reads: text always, at most once each.
    input_modalities: list[InputModality]
    image_cost: ImageCostRule
    # The most images one request holds; Core sends the newest and a note for each older one.
    # Omitted means no limit.
    max_images: Annotated[int | None, Field(gt=0)] = Field(
        default=None, exclude_if=lambda value: value is None
    )

    def accepts_images(self) -> bool:
        """Whether the model reads images."""
        return "image" in self.input_modalities

    @model_validator(mode="after")
    def validate_threshold(self) -> Self:
        if not (self.compaction_threshold <= self.compaction_threshold_max < self.context_window):
            raise ValueError(
                "compaction_threshold <= compaction_threshold_max < context_window must hold"
            )
        if "text" not in self.input_modalities:
            raise ValueError("input_modalities must include text")
        if len(set(self.input_modalities)) != len(self.input_modalities):
            raise ValueError("input_modalities must not repeat a modality")
        return self


class CompactionModelWindow(ProtocolModel):
    """The window of a separate compaction model: what a summary request may hold."""

    context_window: Annotated[int, Field(gt=0)]
    # The largest threshold the window allows: the budget of a summary request.
    summary_budget: Annotated[int, Field(gt=0)]

    @model_validator(mode="after")
    def validate_budget(self) -> Self:
        if self.summary_budget >= self.context_window:
            raise ValueError("0 < summary_budget < context_window must hold")
        return self


class InstructionsSettings(ProtocolModel):
    max_tokens: int = Field(gt=0)
    max_threshold_percent: int = Field(ge=1, le=100)


class CatalogPlacement(ProtocolModel):
    """Where requests carry the Session's catalogs."""

    mode: Literal["system_prompt", "instructions"]


class ContextSettings(ProtocolModel):
    compaction: CompactionPolicy
    notifications: NotificationSettings = Field(default_factory=NotificationSettings)
    model_facts: ModelFacts
    # The input kinds of a separate compaction model, checked like
    # `model_facts.input_modalities`; omitted when compaction reads what the
    # agent model reads.
    compaction_model_input_modalities: list[InputModality] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    # The window of a separate compaction model, which sizes summary requests;
    # omitted when compaction runs on the agent model.
    compaction_model_window: CompactionModelWindow | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    # The most images one request of a separate compaction model holds; omitted means the
    # agent model's `model_facts.max_images`.
    compaction_model_max_images: Annotated[int | None, Field(gt=0)] = Field(
        default=None, exclude_if=lambda value: value is None
    )
    # The bound on the live instructions; omitted means Core's defaults.
    instructions: InstructionsSettings | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    # Omitted means the system prompt, Core's default.
    catalogs: CatalogPlacement | None = Field(
        default=None,
        exclude_if=lambda value: value is None or value.mode == "system_prompt",
    )

    @field_validator("catalogs", mode="after")
    @classmethod
    def normalize_default_catalogs(cls, value: CatalogPlacement | None) -> CatalogPlacement | None:
        if value is not None and value.mode == "system_prompt":
            return None
        return value

    @model_validator(mode="after")
    def validate_compaction_model_input_modalities(self) -> Self:
        modalities = self.compaction_model_input_modalities
        if modalities is None:
            return self
        if "text" not in modalities:
            raise ValueError("compaction_model_input_modalities must include text")
        if len(set(modalities)) != len(modalities):
            raise ValueError("compaction_model_input_modalities must not repeat a modality")
        return self


class ProgrammaticToolSettings(ProtocolModel):
    mode: Literal["enabled", "disabled"] = Field(
        default="enabled", exclude_if=lambda value: value == "enabled"
    )
    sleep: Literal["enabled", "disabled"] = Field(
        default="enabled", exclude_if=lambda value: value == "enabled"
    )
    max_effects: Annotated[int, Field(gt=0)]
    max_operations: Annotated[int, Field(gt=0)]
    max_elapsed_ms: Annotated[int, Field(gt=0)]
    max_sleep_ms: Annotated[int, Field(gt=0)]
    max_round_ms: int | None = Field(
        default=None, gt=0, le=2000, exclude_if=lambda value: value is None
    )

    @model_validator(mode="after")
    def validate_limits(self) -> Self:
        if self.max_operations < self.max_effects:
            raise ValueError("max_operations must be greater than or equal to max_effects")
        return self


PermissionDecision = Literal["allow", "deny", "ask"]


class PermissionRule(ProtocolModel):
    tools: list[str]
    decision: PermissionDecision
    allowlist: list[str]
    denylist: list[str]
    sensitive: list[str]


class PermissionPolicy(ProtocolModel):
    default: PermissionDecision
    rules: list[PermissionRule]


class ToolSettings(ProtocolModel):
    model_wait: ModelWaitFeature = Field(default_factory=DisabledRuntimeToolFeature)
    max_wait_ms: int = Field(default=3_600_000, gt=0)
    programmatic: ProgrammaticToolSettings
    subagents: AgentToolFeature
    background_processes: BackgroundProcessFeature
    file_system: FileSystemFeature = Field(
        default_factory=EnabledFileSystem,
        exclude_if=lambda value: value == EnabledFileSystem(),
    )
    command_environment: CommandEnvironment
    skills: SkillsFeature = Field(
        default_factory=WhenConfiguredSkills,
        exclude_if=lambda value: value.mode == "when_configured",
    )
    large_output: LargeOutputPolicy
    bash_timeout: BashTimeoutSettings | None = None
    bash: BashSettings = Field(
        default_factory=BashSettings,
        exclude_if=lambda value: value == BashSettings(),
    )
    permissions: PermissionPolicy | None = None
    # Experimental `tools.sessions`; omitted while disabled.
    sessions: RuntimeToolFeature = Field(
        default_factory=DisabledRuntimeToolFeature,
        exclude_if=lambda value: value.mode == "disabled",
    )


class HarnessSettings(ProtocolModel):
    # Recompiled on open and route changes. Never part of a saved document.
    route_instruction: SkipJsonSchema[str | None] = Field(default=None, exclude=True)
    turn: TurnSettings
    context: ContextSettings
    tools: ToolSettings
    # Internal and unstable. Core merges this over its default prompts.
    prompts: JsonObject | None = Field(default=None, exclude_if=lambda value: value is None)


# Letters, digits, `.`, `_`, `:` and `-`: a note shows a key in a tag attribute without
# escaping. Keys reserved for the harness are refused.
InstructionsKey = Annotated[
    str,
    Field(min_length=1, max_length=INSTRUCTIONS_KEY_MAX_LENGTH, pattern=INSTRUCTIONS_KEY_PATTERN),
    AfterValidator(reject_core_instructions_key),
]
InstructionsContent = Annotated[str, Field(pattern=r"\S")]


class HarnessConfig(ProtocolModel):
    def core_json(self) -> str:
        """Layer research overrides over route defaults only at the Core boundary."""
        instruction = self.settings.route_instruction
        if instruction is None:
            return self.model_dump_json(exclude_none=True)
        prompts = dict(self.settings.prompts or {})
        compaction = prompts.get("compaction", {})
        if isinstance(compaction, dict):
            prompts["compaction"] = {"in_context": instruction, **compaction}
        settings = self.settings.model_copy(update={"prompts": prompts})
        return self.model_copy(update={"settings": settings}).model_dump_json(exclude_none=True)

    task_id: str
    # Omitted when unset, so a saved configuration keeps its shape.
    action_id_namespace: str | None = Field(default=None, exclude_if=lambda value: value is None)
    system_instructions: str = ""
    settings: HarnessSettings
    capabilities: HarnessCapabilitySet = Field(default_factory=HarnessCapabilitySet)
    skill_catalog_fingerprint: Annotated[str | None, Field(pattern=r"^[0-9a-f]{64}$")] = None
    plugins: list[PluginContextDefinition] = Field(default_factory=list)

    @field_validator("task_id")
    @classmethod
    def validate_task_id(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("task_id must not be blank")
        return value

    @model_validator(mode="after")
    def validate_capabilities(self) -> Self:
        capability_sets = [
            self.capabilities,
            *(plugin.capabilities for plugin in self.plugins),
        ]
        tool_groups = [
            group for capabilities in capability_sets for group in capabilities.tool_groups
        ]
        skills = catalog_skills(self.capabilities.skills, self.plugins)
        _reject_duplicates("tool group name", [group.name for group in tool_groups])
        direct_names = [
            tool.direct_name or tool.name
            for group in tool_groups
            for tool in group.tools
            if tool.exposure in {"direct", "direct_and_programmatic"}
        ]
        _reject_duplicates("direct tool name", direct_names)
        all_skills = [*skills, *(skill for group in tool_groups for skill in group.skills)]
        _reject_duplicates("skill name", [skill.name for skill in all_skills])
        _reject_duplicates("skill path", [skill.path for skill in all_skills])
        if self.skill_catalog_fingerprint is not None and (
            self.skill_catalog_fingerprint != skill_catalog_fingerprint(skills)
        ):
            raise ValueError("skill catalog fingerprint does not match capabilities")
        return self


class HarnessConfigUpdate(ProtocolModel):
    system_instructions: str | None = None
    settings: HarnessSettings | None = None
    capabilities: HarnessCapabilitySet | None = None
    skill_catalog_fingerprint: Annotated[str | None, Field(pattern=r"^[0-9a-f]{64}$")] = None
    plugins: list[PluginContextDefinition] | None = None


class ToolCall(ProtocolModel):
    id: str
    name: str
    arguments: JsonObject = Field(default_factory=dict)
    argument_error: str | None = None


class ContentAnnotations(ProtocolModel):
    audience: list[Literal["user", "assistant"]] = Field(default_factory=list)
    priority: Annotated[float | None, Field(ge=0, le=1)] = None
    last_modified: str | None = Field(
        default=None,
        validation_alias=AliasChoices("last_modified", "lastModified"),
        serialization_alias="lastModified",
    )


class ContentIcon(ProtocolModel):
    src: str
    mime_type: str | None = Field(
        default=None,
        validation_alias=AliasChoices("mime_type", "mimeType"),
        serialization_alias="mimeType",
    )
    sizes: list[str] = Field(default_factory=list)
    theme: Literal["light", "dark"] | None = None


class ContentBlockMetadata(ProtocolModel):
    annotations: ContentAnnotations | None = None
    meta: JsonObject | None = Field(default=None, alias="_meta")


class TextContentBlock(ContentBlockMetadata):
    type: Literal["text"] = "text"
    text: str


class ImageContentBlock(ContentBlockMetadata):
    type: Literal["image"] = "image"
    data: str
    mime_type: str = Field(
        validation_alias=AliasChoices("mime_type", "mimeType"),
        serialization_alias="mimeType",
    )


class AudioContentBlock(ContentBlockMetadata):
    type: Literal["audio"] = "audio"
    data: str
    mime_type: str = Field(
        validation_alias=AliasChoices("mime_type", "mimeType"),
        serialization_alias="mimeType",
    )


class ResourceLinkContentBlock(ContentBlockMetadata):
    type: Literal["resource_link"] = "resource_link"
    uri: str
    name: str
    title: str | None = None
    description: str | None = None
    mime_type: str | None = Field(
        default=None,
        validation_alias=AliasChoices("mime_type", "mimeType"),
        serialization_alias="mimeType",
    )
    size: Annotated[int | None, Field(ge=0)] = None
    icons: list[ContentIcon] = Field(default_factory=list)


class TextResourceContents(ProtocolModel):
    uri: str
    mime_type: str | None = Field(
        default=None,
        validation_alias=AliasChoices("mime_type", "mimeType"),
        serialization_alias="mimeType",
    )
    text: str
    meta: JsonObject | None = Field(default=None, alias="_meta")


class BlobResourceContents(ProtocolModel):
    uri: str
    mime_type: str | None = Field(
        default=None,
        validation_alias=AliasChoices("mime_type", "mimeType"),
        serialization_alias="mimeType",
    )
    blob: str
    meta: JsonObject | None = Field(default=None, alias="_meta")


ResourceContents = TextResourceContents | BlobResourceContents


class EmbeddedResourceContentBlock(ContentBlockMetadata):
    type: Literal["resource"] = "resource"
    resource: ResourceContents


ContentBlock = Annotated[
    TextContentBlock
    | ImageContentBlock
    | AudioContentBlock
    | ResourceLinkContentBlock
    | EmbeddedResourceContentBlock,
    Field(discriminator="type"),
]
ContentBlocksAdapter: TypeAdapter[list[ContentBlock]] = TypeAdapter(list[ContentBlock])


class JsonToolArguments(ProtocolModel):
    type: Literal["json"] = "json"
    raw: str
    value: JsonValue


class InvalidJsonToolArguments(ProtocolModel):
    type: Literal["invalid_json"] = "invalid_json"
    raw: str
    error: str


ToolArguments = Annotated[
    JsonToolArguments | InvalidJsonToolArguments,
    Field(discriminator="type"),
]

EMPTY_TOOL_ARGUMENTS = "{}"


def tool_call_wire_arguments(arguments: ToolArguments) -> str:
    """Never send ``raw`` to a provider directly. A rejected tool call strands the session
    for good, because the assistant message is replayed from committed history every turn.
    """
    if isinstance(arguments, JsonToolArguments):
        return arguments.raw if isinstance(arguments.value, dict) else EMPTY_TOOL_ARGUMENTS
    if isinstance(arguments, InvalidJsonToolArguments):
        return EMPTY_TOOL_ARGUMENTS
    assert_never(arguments)


class ReasoningTextContent(ProtocolModel):
    type: Literal["text"] = "text"
    text: str


class ReasoningSummaryContent(ProtocolModel):
    type: Literal["summary"] = "summary"
    text: str


class ReasoningRedactedContent(ProtocolModel):
    type: Literal["redacted"] = "redacted"
    data: str


ReasoningContent = Annotated[
    ReasoningTextContent | ReasoningSummaryContent | ReasoningRedactedContent,
    Field(discriminator="type"),
]


class ReasoningPart(ProtocolModel):
    type: Literal["reasoning"] = "reasoning"
    content: Annotated[list[ReasoningContent], Field(min_length=1)]
    meta: JsonObject | None = Field(default=None, alias="_meta")


class ModelToolCallPart(ProtocolModel):
    type: Literal["tool_call"] = "tool_call"
    id: str
    name: str
    arguments: ToolArguments
    meta: JsonObject | None = Field(default=None, alias="_meta")


AssistantPart = Annotated[
    TextContentBlock
    | ImageContentBlock
    | AudioContentBlock
    | ResourceLinkContentBlock
    | EmbeddedResourceContentBlock
    | ReasoningPart
    | ModelToolCallPart,
    Field(discriminator="type"),
]


class SystemMessage(ProtocolModel):
    role: Literal["system"] = "system"
    content: Annotated[list[TextContentBlock], Field(min_length=1)]


class UserMessage(ProtocolModel):
    role: Literal["user"] = "user"
    content: Annotated[list[ContentBlock], Field(min_length=1)]
    # A context message the Core injected; the completion request shows it to the model.
    context: bool = Field(default=False, exclude_if=lambda value: not value)


class AssistantMessage(ProtocolModel):
    role: Literal["assistant"] = "assistant"
    content: Annotated[list[AssistantPart], Field(min_length=1)]


class ToolMessage(ProtocolModel):
    role: Literal["tool"] = "tool"
    tool_call_id: str
    name: str
    outcome: Literal["success", "failure"]
    content: list[ContentBlock] = Field(default_factory=list)
    meta: JsonObject | None = Field(default=None, alias="_meta")


Message = Annotated[
    SystemMessage | UserMessage | AssistantMessage | ToolMessage,
    Field(discriminator="role"),
]

HarnessConfig.model_rebuild()


class InstructionsUpsertNote(ProtocolModel):
    """The note carries the live text for `key`, which held none."""

    kind: Literal["upsert"] = "upsert"
    key: InstructionsKey


class InstructionsOverwriteNote(ProtocolModel):
    """The note carries the live text for `key` and says it replaces the text the key held.
    `carried` is the text of the plain note for the same content, which a compaction keeps."""

    kind: Literal["overwrite"] = "overwrite"
    key: InstructionsKey
    carried: str


class InstructionsDeleteNote(ProtocolModel):
    """The note says the instructions for `key` no longer apply."""

    kind: Literal["delete"] = "delete"
    key: InstructionsKey


InstructionsNote = Annotated[
    InstructionsUpsertNote | InstructionsOverwriteNote | InstructionsDeleteNote,
    Field(discriminator="kind"),
]


class ConversationMessage(ProtocolModel):
    message: Message
    turn_index: Annotated[int, Field(ge=0)] | None = None
    # Left out while unset, so a seed without labels stays readable by a build without them.
    turn_id: str | None = Field(default=None, exclude_if=lambda value: value is None)
    source: Literal["history", "injection"]
    # What an instructions note does to its key, so the importing Session holds the same keys.
    # Left out while unset, so a seed without notes stays readable by a build without it.
    instructions: InstructionsNote | None = Field(
        default=None, exclude_if=lambda value: value is None
    )


class ConversationSeed(ProtocolModel):
    """Available conversational messages and Turn groups, without execution state."""

    messages: list[ConversationMessage] = Field(default_factory=list)


type CompletionFinishReason = Literal["stop", "tool_call", "length", "content_filter", "other"]


class ProtocolError(ProtocolModel):
    code: str
    message: str
    retryable: bool
    details: JsonValue = None


class UnsetStructuredContentOmitted(BaseModel):
    """Serialize without ``structured_content`` when it was never set.

    Readers tell "no structured content" from an explicit ``None`` by whether the field is set, so
    the field must stay unset across a JSON round trip, such as a Workflow activity result.
    """

    @model_serializer(mode="wrap")
    def serialize_model(self, handler: Any) -> Any:
        serialized = handler(self)
        if "structured_content" not in self.model_fields_set:
            serialized.pop("structured_content", None)
        return serialized


class ToolSuccessResult(UnsetStructuredContentOmitted, ProtocolModel):
    type: Literal["success"] = "success"
    content: list[ContentBlock] = Field(default_factory=list)
    structured_content: JsonValue = None
    meta: JsonObject | None = Field(default=None, alias="_meta")


class ToolFailureResult(UnsetStructuredContentOmitted, ProtocolModel):
    type: Literal["failure"] = "failure"
    content: list[ContentBlock] = Field(default_factory=list)
    structured_content: JsonValue = None
    meta: JsonObject | None = Field(default=None, alias="_meta")
    error: ProtocolError


ToolResult = Annotated[
    ToolSuccessResult | ToolFailureResult,
    Field(discriminator="type"),
]
ToolResultAdapter: TypeAdapter[ToolResult] = TypeAdapter(ToolResult)


class TokenUsage(ProtocolModel):
    """The tokens one model call used, as the provider reports them.

    `total_tokens` is `input_tokens` plus `output_tokens`. `cached_input_tokens` counts the input
    tokens read from the provider's cache, and is part of `input_tokens`.
    """

    input_tokens: Annotated[int, Field(ge=0)]
    """The tokens the model read, cached ones included."""
    output_tokens: Annotated[int, Field(ge=0)]
    """The tokens the model wrote."""
    total_tokens: Annotated[int, Field(ge=0)]
    """``input_tokens`` plus ``output_tokens``."""
    cached_input_tokens: Annotated[int, Field(ge=0)] = 0
    """The input tokens read from the provider's cache, part of ``input_tokens``."""
    cache_write_tokens: Annotated[int, Field(ge=0)] = 0
    """The input tokens the provider wrote to its cache, as it reports them."""
    reasoning_tokens: Annotated[int, Field(ge=0)] = 0
    """The output tokens the model spent reasoning, as the provider reports them."""

    @model_validator(mode="after")
    def validate_total(self) -> Self:
        if self.total_tokens != self.input_tokens + self.output_tokens:
            raise ValueError("total_tokens must equal input_tokens + output_tokens")
        if self.cached_input_tokens > self.input_tokens:
            raise ValueError("cached_input_tokens must not exceed input_tokens")
        return self


class CompletionResultToolCallPart(ProtocolModel):
    type: Literal["tool_call"] = "tool_call"
    id: str
    name: str
    arguments_json: str
    meta: JsonObject | None = Field(default=None, alias="_meta")


CompletionResultPart = Annotated[
    TextContentBlock
    | ImageContentBlock
    | AudioContentBlock
    | ResourceLinkContentBlock
    | EmbeddedResourceContentBlock
    | ReasoningPart
    | CompletionResultToolCallPart,
    Field(discriminator="type"),
]


class CompletionResult(ProtocolModel):
    parts: Annotated[list[CompletionResultPart], Field(min_length=1)]
    finish_reason: CompletionFinishReason
    # Required: a provider reply without usage is a Provider failure.
    usage: TokenUsage


class CandidateMessage(AssistantMessage):
    pass


class CompletionCandidate(ProtocolModel):
    message: CandidateMessage
    finish_reason: CompletionFinishReason
    usage: TokenUsage | None


class AcceptCandidate(ProtocolModel):
    type: Literal["candidate"] = "candidate"


class ReplaceAssistantContent(ProtocolModel):
    type: Literal["replace_assistant_content"] = "replace_assistant_content"
    content: Annotated[list[ContentBlock], Field(min_length=1)]


AgentCompletionAcceptance = Annotated[
    AcceptCandidate | ReplaceAssistantContent,
    Field(discriminator="type"),
]


class ToolDefinition(ProtocolModel):
    name: str
    description: str
    parameters: JsonSchema


class ModelMessageAppend(ProtocolModel):
    type: Literal["append"] = "append"
    base_revision: Annotated[int, Field(ge=0)] = 0
    revision: Annotated[int, Field(ge=0)] = 0
    messages: Annotated[list[Message], Field(min_length=1)]

    @model_validator(mode="after")
    def validate_revision(self) -> Self:
        if self.revision < self.base_revision:
            raise ValueError("append message revision cannot precede its base revision")
        return self


class ModelMessageReplace(ProtocolModel):
    type: Literal["replace"] = "replace"
    revision: Annotated[int, Field(ge=0)] = 0
    messages: list[Message]


ModelMessageUpdate = Annotated[
    ModelMessageAppend | ModelMessageReplace,
    Field(discriminator="type"),
]


class ModelToolCatalogKeep(ProtocolModel):
    type: Literal["keep"] = "keep"
    revision: Annotated[int, Field(ge=0)] = 0


class ModelToolCatalogReplace(ProtocolModel):
    type: Literal["replace"] = "replace"
    revision: Annotated[int, Field(ge=0)] = 0
    tools: list[ToolDefinition]


ModelToolCatalogUpdate = Annotated[
    ModelToolCatalogKeep | ModelToolCatalogReplace,
    Field(discriminator="type"),
]


class ModelInputUpdate(ProtocolModel):
    messages: ModelMessageUpdate
    tool_catalog: ModelToolCatalogUpdate


RuntimeBuiltinToolName = Literal[
    "self.wait",
    "self.sleep",
    "file_system.read_file",
    "file_system.write_file",
    "file_system.edit",
    "file_system.bash",
    "skill.read",
    "process.start",
    "process.output",
    "process.write",
    "process.list",
    "process.stop",
    "agents.list",
    "agents.list_configs",
    "agents.spawn",
    "subagent.wait",
    "agents.send_message",
    "agents.interrupt",
    "subagent.stop",
    "subagent.list",
    "subagent.spawn",
    "subagent.send_message",
    "subagent.interrupt",
    "file_system.search_replace",
    "builtin.auth.request_sign_in",
    "builtin.auth.list_unauthenticated_sources",
    "sessions.list",
    "sessions.read",
]

FILE_SYSTEM_BASH_TOOL_NAME: RuntimeBuiltinToolName = "file_system.bash"
SELF_WAIT_TOOL_NAME: RuntimeBuiltinToolName = "self.wait"
SKILL_READ_TOOL_NAME: RuntimeBuiltinToolName = "skill.read"

RUNTIME_BUILTIN_TOOL_NAMES: tuple[RuntimeBuiltinToolName, ...] = (
    SELF_WAIT_TOOL_NAME,
    "self.sleep",
    "file_system.read_file",
    "file_system.write_file",
    "file_system.edit",
    FILE_SYSTEM_BASH_TOOL_NAME,
    SKILL_READ_TOOL_NAME,
    "process.start",
    "process.output",
    "process.write",
    "process.list",
    "process.stop",
    "agents.list",
    "agents.list_configs",
    "agents.spawn",
    "subagent.wait",
    "agents.send_message",
    "agents.interrupt",
    "subagent.stop",
    "subagent.list",
    "subagent.spawn",
    "subagent.send_message",
    "subagent.interrupt",
    "file_system.search_replace",
    "builtin.auth.request_sign_in",
    "builtin.auth.list_unauthenticated_sources",
    "sessions.list",
    "sessions.read",
)

# Built-ins excluded from ALWAYS_RESERVED_RUNTIME_BUILTIN_TOOL_NAMES so static
# permission and hook-matcher checks leave the `sessions` namespace open, while
# Runtime hook binding resolves them from Core's catalog when enabled.
_CONDITIONALLY_RESERVED_RUNTIME_BUILTIN_TOOL_NAMES: frozenset[RuntimeBuiltinToolName] = frozenset(
    {
        "sessions.list",
        "sessions.read",
    }
)

ALWAYS_RESERVED_RUNTIME_BUILTIN_TOOL_NAMES: tuple[RuntimeBuiltinToolName, ...] = tuple(
    name
    for name in RUNTIME_BUILTIN_TOOL_NAMES
    if name not in _CONDITIONALLY_RESERVED_RUNTIME_BUILTIN_TOOL_NAMES
)

# Namespaces that Core always reserves for built-in tools; callers can never own them.
ALWAYS_RESERVED_TOOL_NAMESPACES: frozenset[str] = frozenset(
    {
        "self",
        "builtin",
        "file_system",
        "skill",
        "process",
        "agents",
    }
)

# Deprecated: persisted Action identities only, never aliases for the current
# tools. Use the `agents.*` names; `subagent.wait` became standalone `wait`,
# `subagent.stop` has no replacement, and `file_system.search_replace` became
# `file_system.edit`.
DEPRECATED_RUNTIME_BUILTIN_TOOL_NAMES: frozenset[RuntimeBuiltinToolName] = frozenset(
    {
        "subagent.list",
        "subagent.spawn",
        "subagent.send_message",
        "subagent.interrupt",
        "subagent.wait",
        "subagent.stop",
        "file_system.search_replace",
    }
)


class RuntimeBuiltinToolCall(ProtocolModel):
    type: Literal["runtime_builtin"] = "runtime_builtin"
    name: RuntimeBuiltinToolName
    arguments: JsonObject = Field(default_factory=dict)


class ProvidedToolCall(ProtocolModel):
    type: Literal["provided"] = "provided"
    group_name: Annotated[str, Field(min_length=1)]
    tool_name: Annotated[str, Field(min_length=1)]
    arguments: JsonObject = Field(default_factory=dict)


ExternalToolCall = Annotated[
    RuntimeBuiltinToolCall | ProvidedToolCall,
    Field(discriminator="type"),
]


class OutputType(ProtocolModel):
    """The JSON Schema one Turn's answer must match: an ask on that Turn."""

    model_config = ConfigDict(
        extra="forbid", serialize_by_alias=True, validate_by_alias=True, validate_by_name=True
    )

    name: Annotated[str, Field(min_length=1)]
    # Named `schema` on the wire. Set as validation and serialization aliases, not `alias`, so
    # Python code builds the model with the attribute name.
    json_schema: JsonObject = Field(validation_alias="schema", serialization_alias="schema")


class LLMCallAction(ProtocolModel):
    type: Literal["llm_call"] = "llm_call"
    action_id: str
    turn_id: str | None
    purpose: Literal["agent", "compaction"] = "agent"
    compaction_id: str | None = None
    attempt: Annotated[int, Field(gt=0)] | None = None
    trigger: Literal["automatic", "manual"] | None = None
    # How a compaction request is shaped: ``standalone`` goes without tools or
    # reasoning. Core leaves the in-context request unnamed, so ``None`` is in-context.
    request: Literal["in_context", "standalone"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    iteration: Annotated[int, Field(ge=0)]
    max_iterations: Annotated[int, Field(gt=0)] | None
    model_input: ModelInputUpdate
    # The Turn's output type, on its agent calls only. Omitted when unset, so actions recorded
    # before the field existed keep their digests.
    output_type: OutputType | None = Field(default=None, exclude_if=lambda value: value is None)

    @model_validator(mode="after")
    def validate_purpose(self) -> Self:
        if self.purpose == "agent":
            if self.turn_id is None:
                raise ValueError("agent LLM calls require a turn ID")
            if (
                self.trigger is not None
                or self.compaction_id is not None
                or self.attempt is not None
                or self.request is not None
            ):
                raise ValueError("agent LLM calls cannot have compaction fields")
            return self
        if self.output_type is not None:
            raise ValueError("compaction LLM calls have no output type")
        if self.compaction_id is None or self.attempt is None:
            raise ValueError("compaction LLM calls require compaction identity and attempt")
        if self.trigger == "automatic" and self.turn_id is not None:
            return self
        if self.trigger == "manual" and self.turn_id is None:
            return self
        raise ValueError("compaction LLM call trigger and turn ID do not match")


class AgentLLMCallAction(LLMCallAction):
    # Pydantic variants narrow mutable model fields; Pyright treats them as invariant.
    turn_id: str  # pyright: ignore[reportIncompatibleVariableOverride]
    purpose: Literal["agent"] = "agent"  # pyright: ignore[reportIncompatibleVariableOverride]
    compaction_id: None = None  # pyright: ignore[reportIncompatibleVariableOverride]
    attempt: None = None  # pyright: ignore[reportIncompatibleVariableOverride]
    trigger: None = None  # pyright: ignore[reportIncompatibleVariableOverride]
    request: None = None  # pyright: ignore[reportIncompatibleVariableOverride]


class AutomaticCompactionLLMCallAction(LLMCallAction):
    turn_id: str  # pyright: ignore[reportIncompatibleVariableOverride]
    purpose: Literal["compaction"] = "compaction"  # pyright: ignore[reportIncompatibleVariableOverride]
    compaction_id: str = Field()  # pyright: ignore[reportIncompatibleVariableOverride, reportGeneralTypeIssues]
    attempt: Annotated[int, Field(gt=0)] = Field()  # pyright: ignore[reportIncompatibleVariableOverride, reportGeneralTypeIssues]
    trigger: Literal["automatic"] = "automatic"  # pyright: ignore[reportIncompatibleVariableOverride]


class ManualCompactionLLMCallAction(LLMCallAction):
    turn_id: None  # pyright: ignore[reportIncompatibleVariableOverride]
    purpose: Literal["compaction"] = "compaction"  # pyright: ignore[reportIncompatibleVariableOverride]
    compaction_id: str = Field()  # pyright: ignore[reportIncompatibleVariableOverride, reportGeneralTypeIssues]
    attempt: Annotated[int, Field(gt=0)] = Field()  # pyright: ignore[reportIncompatibleVariableOverride, reportGeneralTypeIssues]
    trigger: Literal["manual"] = "manual"  # pyright: ignore[reportIncompatibleVariableOverride]


CompactionLLMCallAction = Annotated[
    AutomaticCompactionLLMCallAction | ManualCompactionLLMCallAction,
    Field(discriminator="trigger"),
]
LLMCallActionVariant = Annotated[
    AgentLLMCallAction | CompactionLLMCallAction,
    Field(discriminator="purpose"),
]


class ApprovalAction(ProtocolModel):
    type: Literal["approval"] = "approval"
    action_id: str
    turn_id: str
    call_id: str
    grant_key: str
    tool_id: str
    display_name: str
    input: JsonObject


class RuntimeBuiltinToolCallAction(ProtocolModel):
    type: Literal["runtime_builtin_tool_call"] = "runtime_builtin_tool_call"
    action_id: str
    turn_id: str
    call_id: str
    call: RuntimeBuiltinToolCall
    # The `run_typescript` call whose program made this call; None for a direct call.
    parent_call_id: str | None = Field(default=None, exclude_if=lambda value: value is None)


class ProvidedToolCallAction(ProtocolModel):
    type: Literal["provided_tool_call"] = "provided_tool_call"
    action_id: str
    turn_id: str
    call_id: str
    call: ProvidedToolCall
    # The `run_typescript` call whose program made this call; None for a direct call.
    parent_call_id: str | None = Field(default=None, exclude_if=lambda value: value is None)


class FilesystemWriteOperation(ProtocolModel):
    type: Literal["write"] = "write"
    workspace_path: Annotated[str, Field(min_length=1)]
    content: str


FilesystemOperation = FilesystemWriteOperation


class FilesystemAction(ProtocolModel):
    type: Literal["filesystem"] = "filesystem"
    action_id: str
    turn_id: str
    operation: FilesystemOperation


ToolCallAction = Annotated[
    RuntimeBuiltinToolCallAction | ProvidedToolCallAction,
    Field(discriminator="type"),
]


class HookToolCall(ProtocolModel):
    action_id: str
    call_id: str
    call: ExternalToolCall


# What a Turn's input is: a user's message, or context a `context_input` command sent.
type TurnInputKind = Literal["user", "context"]


class HookContextMessage(ProtocolModel):
    content: list[ContentBlock]


class PreAgentTurnHookInput(ProtocolModel):
    # The user's message; empty for a Turn that starts on context.
    user_content: list[ContentBlock]
    # Omitted for a user's message.
    input_kind: TurnInputKind = Field(default="user", exclude_if=lambda value: value == "user")
    # Read-only: the context that reaches the model at the Turn's start, before its input,
    # then a context Turn's own context. Omitted when empty.
    context_messages: list[HookContextMessage] = Field(
        default_factory=list, exclude_if=lambda value: not value
    )


# What fills the model's context, in the order Core lists it. The Core this package carries
# names no other.
type HookContextCategoryId = Literal[
    "system", "tools", "skills", "tool_results", "compaction_summary", "conversation"
]


class HookContextCategory(ProtocolModel):
    """One part of what fills the model's context, and its share of ``HookContextUsage.tokens``."""

    # A hook invocation crosses to a worker that may predate the Core that measured it, so a
    # category a newer Core adds reads as an ``UnknownValue`` and the invocation is still read.
    id: HookContextCategoryId | UnknownValue
    tokens: Annotated[int, Field(ge=0)]


class HookContextUsage(ProtocolModel):
    """How full the agent model's context is after a model call, from the usage its reply reports.

    ``tokens`` is the reply's total tokens, as ``SessionState.context_tokens`` counts them, and
    ``None`` when the reply has no usage or reports no input tokens.
    """

    tokens: Annotated[int, Field(ge=0)] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    # Core requires a window and a threshold of at least one token, so a share of either is
    # always defined.
    context_window: Annotated[int, Field(ge=1)]
    # None when automatic compaction is off.
    compaction_threshold: Annotated[int, Field(ge=1)] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    # What fills ``tokens``, by category; their tokens sum to it. Empty without ``tokens``.
    categories: list[HookContextCategory] = Field(
        default_factory=list, exclude_if=lambda value: not value
    )


class CompletionHookInput(ProtocolModel):
    candidate: CompletionCandidate
    # Core always sets it; a pending action in Session state saved by an earlier release has none.
    context: HookContextUsage | None = Field(default=None, exclude_if=lambda value: value is None)


class PreToolCallHookInput(ProtocolModel):
    tool_call: HookToolCall


class PostToolCallHookInput(ProtocolModel):
    tool_call: HookToolCall
    tool_result: ToolResult
    # Session state saved by earlier releases holds pending post-tool hook
    # actions without a duration; those report 0.
    duration_ms: Annotated[int, Field(ge=0)] = 0


class HookCallActionBase(ProtocolModel):
    type: Literal["hook_call"] = "hook_call"
    action_id: str
    turn_id: str
    hook_binding_ids: Annotated[list[str], Field(min_length=1)]


class PreAgentTurnHookAction(HookCallActionBase):
    hook: Literal["pre_agent_turn"] = "pre_agent_turn"
    input: PreAgentTurnHookInput


class PreLlmCallHookAction(HookCallActionBase):
    hook: Literal["pre_llm_call"] = "pre_llm_call"


class PostCompactionHookInput(ProtocolModel):
    compaction_threshold: int | None
    compaction_id: str
    trigger: Literal["automatic", "manual"]
    attempt: Annotated[int, Field(gt=0)]
    summary: str
    tokens_before: Annotated[int, Field(ge=0)]
    tokens_after: Annotated[int, Field(ge=0)]


class PostCompactionHookAction(HookCallActionBase):
    turn_id: str = Field(default="", exclude_if=lambda value: not value)
    hook: Literal["post_compaction"] = "post_compaction"
    input: PostCompactionHookInput


class PostLlmCallHookAction(HookCallActionBase):
    hook: Literal["post_llm_call"] = "post_llm_call"
    input: CompletionHookInput


class PostAgentTurnHookAction(HookCallActionBase):
    hook: Literal["post_agent_turn"] = "post_agent_turn"
    input: CompletionHookInput


class PreToolCallHookAction(HookCallActionBase):
    hook: Literal["pre_tool_call"] = "pre_tool_call"
    input: PreToolCallHookInput


class PostToolCallHookAction(HookCallActionBase):
    hook: Literal["post_tool_call"] = "post_tool_call"
    input: PostToolCallHookInput


HookCallAction = Annotated[
    PreAgentTurnHookAction
    | PreLlmCallHookAction
    | PostCompactionHookAction
    | PostLlmCallHookAction
    | PostAgentTurnHookAction
    | PreToolCallHookAction
    | PostToolCallHookAction,
    Field(discriminator="hook"),
]

Action = (
    LLMCallActionVariant
    | ApprovalAction
    | RuntimeBuiltinToolCallAction
    | ProvidedToolCallAction
    | HookCallAction
    | FilesystemAction
)


class ToolResultCommittedObservation(ProtocolModel):
    type: Literal["tool_result_committed"] = "tool_result_committed"
    turn_id: str
    action_id: str
    call_id: str
    call: ExternalToolCall
    result: ToolResult
    # Absent when no tool ran, or when its send time is unknown.
    duration_ms: Annotated[int, Field(ge=0)] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )


class BackgroundProcessNotificationSource(ProtocolModel):
    type: Literal["background_process"] = "background_process"
    process_id: Annotated[str, Field(min_length=1)]
    status: Literal["completed", "failed", "stopped", "orphaned"]
    exit_code: int | None = None


class SubagentNotificationSource(ProtocolModel):
    type: Literal["subagent"] = "subagent"
    agent_name: Annotated[str, Field(min_length=1)]
    status: Literal["completed", "failed", "interrupted"]


class AsyncToolNotificationSource(ProtocolModel):
    type: Literal["async_tool"] = "async_tool"
    call_id: Annotated[str, Field(min_length=1)]
    status: Literal["completed", "failed"]


class AgentResultError(ProtocolModel):
    message: str
    code: str | None = None
    details: JsonValue = None


type TurnStopReason = Literal[
    "iteration_limit", "skipped", "rejected", "output_limit", "repeated_tool_failure"
]


class CompletedAgentResult(ProtocolModel):
    outcome: Literal["completed"] = "completed"
    output: JsonValue = None
    stop_reason: TurnStopReason | None = Field(default=None, exclude_if=lambda value: value is None)


class FailedAgentResult(ProtocolModel):
    outcome: Literal["failed"] = "failed"
    error: AgentResultError


class CancelledAgentResult(ProtocolModel):
    outcome: Literal["cancelled"] = "cancelled"
    reason: str | None = None
    output: JsonValue = Field(default=None, exclude_if=lambda value: value is None)


type AgentResultTermination = Annotated[
    CompletedAgentResult | FailedAgentResult | CancelledAgentResult,
    Field(discriminator="outcome"),
]

AgentResultTerminationAdapter: TypeAdapter[AgentResultTermination] = TypeAdapter(
    AgentResultTermination
)


class AgentResultNotificationSource(ProtocolModel):
    type: Literal["agent_result"] = "agent_result"
    sender_agent_path: str = Field(min_length=1)
    termination: AgentResultTermination


class AgentMessageNotificationSource(ProtocolModel):
    """A message from another agent that arrived while this agent had no Turn to receive it."""

    type: Literal["agent_message"] = "agent_message"
    sender_agent_path: Annotated[str, Field(min_length=1)]


NotificationSource = Annotated[
    BackgroundProcessNotificationSource
    | SubagentNotificationSource
    | AsyncToolNotificationSource
    | AgentMessageNotificationSource
    | AgentResultNotificationSource,
    Field(discriminator="type"),
]


class HarnessNotification(ProtocolModel):
    id: Annotated[str, Field(min_length=1)]
    source: NotificationSource
    level: Literal["info", "warning", "error"]
    message: Annotated[str, Field(min_length=1)]
    content: list[ContentBlock] = Field(default_factory=list)


class NotificationReceivedObservation(ProtocolModel):
    type: Literal["notification_received"] = "notification_received"
    turn_id: str | None = None
    notification: HarnessNotification


class ActionAbandonedObservation(ProtocolModel):
    type: Literal["action_abandoned"] = "action_abandoned"
    turn_id: str
    action_id: str
    cause: Literal["steer", "interrupt", "runtime_failure"]


class TurnStartedObservation(ProtocolModel):
    type: Literal["turn_started"] = "turn_started"
    turn_id: str
    # The user's message, or the context that started the Turn: empty when notifications are
    # its only input.
    content: list[ContentBlock]
    # Omitted for a user's message.
    input_kind: TurnInputKind = Field(default="user", exclude_if=lambda value: value == "user")


class TurnInputCommitted(ProtocolModel):
    """The Turn's pre_agent_turn hook passed its input on, as received or rewritten: Core keeps
    it, and the steering taken while the hook held it, from now on."""

    type: Literal["committed"] = "committed"


class TurnInputDiscarded(ProtocolModel):
    """The Turn ended while its pre_agent_turn hook held its input, so no model call read it:
    the hook skipped the Turn, failed, or the Turn was interrupted or failed."""

    type: Literal["discarded"] = "discarded"
    cause: Literal["skipped", "failure", "interrupt"]


TurnInputOutcome = Annotated[TurnInputCommitted | TurnInputDiscarded, Field(discriminator="type")]


class TurnInputSettledObservation(ProtocolModel):
    """How the input a Turn's pre_agent_turn hook held ends, said once: Core keeps it, or the
    Turn ends without any model call reading it. A discarded input is settled right before the
    Turn's end. A Turn whose input no hook held has none."""

    type: Literal["turn_input_settled"] = "turn_input_settled"
    turn_id: str
    outcome: TurnInputOutcome
    # The Turn's message as the hook received it: empty for a Turn started by context.
    content: list[ContentBlock]
    # Each steer the hook held with the message, in the order Core took them. Omitted when
    # empty.
    steering: list[list[ContentBlock]] = Field(
        default_factory=list, exclude_if=lambda steering: not steering
    )


class TurnSteeringReceivedObservation(ProtocolModel):
    type: Literal["turn_steering_received"] = "turn_steering_received"
    turn_id: str
    content: Annotated[list[ContentBlock], Field(min_length=1)]


class TurnSteeredObservation(ProtocolModel):
    type: Literal["turn_steered"] = "turn_steered"
    turn_id: str
    content: Annotated[list[ContentBlock], Field(min_length=1)]


class NotificationDeliveredObservation(ProtocolModel):
    type: Literal["notification_delivered"] = "notification_delivered"
    turn_id: str
    notification: HarnessNotification


class CompletionFailureDiscardCause(ProtocolModel):
    type: Literal["failure"] = "failure"
    error: ProtocolError


class CompletionSkippedDiscardCause(ProtocolModel):
    type: Literal["skipped"] = "skipped"


class CompletionRetryDiscardCause(ProtocolModel):
    type: Literal["retry"] = "retry"


class CompletionRejectedDiscardCause(ProtocolModel):
    type: Literal["rejected"] = "rejected"


class CompletionSteerDiscardCause(ProtocolModel):
    type: Literal["steer"] = "steer"


class CompletionInterruptDiscardCause(ProtocolModel):
    type: Literal["interrupt"] = "interrupt"


CompletionDiscardCause = Annotated[
    CompletionFailureDiscardCause
    | CompletionSkippedDiscardCause
    | CompletionRetryDiscardCause
    | CompletionRejectedDiscardCause
    | CompletionSteerDiscardCause
    | CompletionInterruptDiscardCause,
    Field(discriminator="type"),
]


class AgentCompletionCandidateDiscardedObservation(ProtocolModel):
    type: Literal["agent_completion_candidate_discarded"] = "agent_completion_candidate_discarded"
    turn_id: str
    action_id: str
    cause: CompletionDiscardCause


class AssistantMessageCommittedObservation(ProtocolModel):
    type: Literal["assistant_message_committed"] = "assistant_message_committed"
    turn_id: str
    action_id: str
    candidate: CompletionCandidate


class ToolExecutionStartedObservation(ProtocolModel):
    type: Literal["tool_execution_started"] = "tool_execution_started"
    turn_id: str
    call_id: str
    # Core runs this tool itself: no tool call Action reaches the Runtime for it.
    executed_by_core: bool = Field(default=False, exclude_if=lambda value: not value)


class ToolExecutionFinishedObservation(ProtocolModel):
    type: Literal["tool_execution_finished"] = "tool_execution_finished"
    turn_id: str
    call_id: str
    result: ToolResult


class ToolDiscoverySummary(ProtocolModel):
    kind: Literal["best_match", "details", "all_connector_capabilities"]
    tool_count: Annotated[int, Field(ge=0)]
    connector_notice_count: Annotated[int, Field(ge=0)]
    group_namespaces: list[str]


class ToolDiscoveryFinishedObservation(ProtocolModel):
    type: Literal["tool_discovery_finished"] = "tool_discovery_finished"
    turn_id: str
    call_id: str
    summary: ToolDiscoverySummary


class LargeOutputSerializedObservation(ProtocolModel):
    type: Literal["large_output_serialized"] = "large_output_serialized"
    turn_id: str
    call_id: str
    tool_name: str
    serialized_char_count: Annotated[int, Field(ge=0)]


class ContextCompactedObservation(ProtocolModel):
    type: Literal["context_compacted"] = "context_compacted"
    turn_id: str | None
    action_id: str
    compaction_id: str
    attempt: Annotated[int, Field(gt=0)]
    trigger: Literal["automatic", "manual"]
    summary: Annotated[str, Field(min_length=1)]
    usage: TokenUsage | None

    @model_validator(mode="after")
    def validate_trigger(self) -> Self:
        if self.trigger == "automatic" and self.turn_id is not None:
            return self
        if self.trigger == "manual" and self.turn_id is None:
            return self
        raise ValueError("context compaction trigger must match its turn_id")


class AutomaticContextCompactedObservation(ContextCompactedObservation):
    turn_id: str  # pyright: ignore[reportIncompatibleVariableOverride]
    trigger: Literal["automatic"] = "automatic"  # pyright: ignore[reportIncompatibleVariableOverride]


class ManualContextCompactedObservation(ContextCompactedObservation):
    turn_id: None  # pyright: ignore[reportIncompatibleVariableOverride]
    trigger: Literal["manual"] = "manual"  # pyright: ignore[reportIncompatibleVariableOverride]


ContextCompactedObservationVariant = Annotated[
    AutomaticContextCompactedObservation | ManualContextCompactedObservation,
    Field(discriminator="trigger"),
]


class ContextCompactionFailedObservation(ProtocolModel):
    type: Literal["context_compaction_failed"] = "context_compaction_failed"
    turn_id: str | None
    action_id: str
    compaction_id: str
    attempt: Annotated[int, Field(gt=0)]
    trigger: Literal["automatic", "manual"]
    error: ProtocolError

    @model_validator(mode="after")
    def validate_trigger(self) -> Self:
        if self.trigger == "automatic" and self.turn_id is not None:
            return self
        if self.trigger == "manual" and self.turn_id is None:
            return self
        raise ValueError("context compaction trigger must match its turn_id")


class AutomaticContextCompactionFailedObservation(ContextCompactionFailedObservation):
    turn_id: str  # pyright: ignore[reportIncompatibleVariableOverride]
    trigger: Literal["automatic"] = "automatic"  # pyright: ignore[reportIncompatibleVariableOverride]


class ManualContextCompactionFailedObservation(ContextCompactionFailedObservation):
    turn_id: None  # pyright: ignore[reportIncompatibleVariableOverride]
    trigger: Literal["manual"] = "manual"  # pyright: ignore[reportIncompatibleVariableOverride]


ContextCompactionFailedObservationVariant = Annotated[
    AutomaticContextCompactionFailedObservation | ManualContextCompactionFailedObservation,
    Field(discriminator="trigger"),
]


type WarningCode = Literal[
    "request_too_long",
    "compaction_summary_cut_off",
    "compaction_inputs_reduced",
    "post_tool_call_result_inconsistent",
    "post_compaction_context_skipped",
    "post_compaction_hook_failed",
    "pre_tool_call_arguments_invalid",
]


class WarningObservation(ProtocolModel):
    """A degraded but handled situation. The session continues."""

    type: Literal["warning"] = "warning"
    turn_id: str | None
    code: WarningCode
    message: str
    details: JsonValue


class TurnFailedObservation(ProtocolModel):
    type: Literal["turn_failed"] = "turn_failed"
    turn_id: str
    error: ProtocolError


class TurnCompletedObservation(ProtocolModel):
    type: Literal["turn_completed"] = "turn_completed"
    turn_id: str
    output: list[ContentBlock]
    stop_reason: TurnStopReason | None = None


class TurnInterruptedObservation(ProtocolModel):
    type: Literal["turn_interrupted"] = "turn_interrupted"
    turn_id: str
    reason: str | None = None
    output: list[ContentBlock] = Field(default_factory=list, exclude_if=lambda value: not value)


Observation = Annotated[
    TurnStartedObservation
    | TurnInputSettledObservation
    | TurnSteeringReceivedObservation
    | TurnSteeredObservation
    | NotificationReceivedObservation
    | NotificationDeliveredObservation
    | ToolExecutionStartedObservation
    | ToolExecutionFinishedObservation
    | ToolResultCommittedObservation
    | ToolDiscoveryFinishedObservation
    | LargeOutputSerializedObservation
    | ActionAbandonedObservation
    | AgentCompletionCandidateDiscardedObservation
    | AssistantMessageCommittedObservation
    | ContextCompactedObservationVariant
    | ContextCompactionFailedObservationVariant
    | WarningObservation
    | TurnCompletedObservation
    | TurnInterruptedObservation
    | TurnFailedObservation,
    Field(discriminator="type"),
]


class IdleTurn(ProtocolModel):
    status: Literal["idle"] = "idle"


class CompactingTurn(ProtocolModel):
    status: Literal["compacting"] = "compacting"
    trigger: Literal["automatic", "manual"]


class RunningTurn(ProtocolModel):
    status: Literal["running"] = "running"
    turn_id: str


class CompletedTurn(ProtocolModel):
    status: Literal["completed"] = "completed"
    turn_id: str
    output: list[ContentBlock]


class InterruptedTurn(ProtocolModel):
    status: Literal["interrupted"] = "interrupted"
    turn_id: str
    reason: str | None = None


class FailedTurn(ProtocolModel):
    status: Literal["failed"] = "failed"
    turn_id: str
    error: ProtocolError


Turn = Annotated[
    IdleTurn | CompactingTurn | RunningTurn | CompletedTurn | InterruptedTurn | FailedTurn,
    Field(discriminator="status"),
]


class NoNextAction(ProtocolModel):
    type: Literal["none"] = "none"


class KeepActionDirective(ProtocolModel):
    type: Literal["keep"] = "keep"
    action_id: str


class DispatchActionDirective(ProtocolModel):
    type: Literal["dispatch"] = "dispatch"
    action: Action


class RefreshActionDirective(ProtocolModel):
    type: Literal["refresh"] = "refresh"
    action: LLMCallActionVariant


ActionDirective = Annotated[
    KeepActionDirective | DispatchActionDirective | RefreshActionDirective,
    Field(discriminator="type"),
]


class ActionsNextAction(ProtocolModel):
    type: Literal["actions"] = "actions"
    directives: Annotated[list[ActionDirective], Field(min_length=1)]


NextAction = Annotated[
    NoNextAction | ActionsNextAction,
    Field(discriminator="type"),
]


class Transition(ProtocolModel):
    next: NextAction
    observations: list[Observation] = Field(default_factory=list)
    turn: Turn

    @model_validator(mode="after")
    def validate_next_for_turn(self) -> Self:
        if isinstance(self.turn, RunningTurn):
            if isinstance(self.next, NoNextAction):
                raise ValueError(  # noqa: TRY004
                    "running transitions require a pending next action"
                )
            for action in self.actions:
                if action.turn_id != self.turn.turn_id:
                    raise ValueError("dispatched action turn_id must match the running turn")
            return self
        if isinstance(self.turn, CompactingTurn):
            if isinstance(self.next, NoNextAction):
                raise ValueError("compacting transitions require a pending next action")  # noqa: TRY004
            if any(action.turn_id is not None for action in self.actions):
                raise ValueError("manual compaction actions cannot have a turn_id")
            return self
        if not isinstance(self.next, NoNextAction):
            raise ValueError("terminal transitions require next none")  # noqa: TRY004
        return self

    @property
    def actions(self) -> list[Action]:
        if not isinstance(self.next, ActionsNextAction):
            return []
        return [
            directive.action
            for directive in self.next.directives
            if isinstance(
                directive,
                DispatchActionDirective | RefreshActionDirective,
            )
        ]


class UserMessageEvent(ProtocolModel):
    type: Literal["user_message"] = "user_message"
    turn_id: Annotated[str, Field(min_length=1)]
    content: Annotated[list[ContentBlock], Field(min_length=1)]
    mode: Literal["queue", "steer"]
    # The Turn's output type: a queued message's Turn asks every agent call for it; a steer may
    # only repeat the active Turn's. Omitted when unset.
    output_type: OutputType | None = Field(default=None, exclude_if=lambda value: value is None)


class CurrentAgentTaskContext(ProtocolModel):
    type: Literal["current"] = "current"
    recipient_agent_path: Annotated[str, Field(min_length=1)]


class InheritedAgentTaskContext(ProtocolModel):
    type: Literal["inherited"] = "inherited"
    recipient_agent_path: Annotated[str, Field(min_length=1)]
    source_agent_path: Annotated[str, Field(min_length=1)]


type AgentTaskContext = Annotated[
    CurrentAgentTaskContext | InheritedAgentTaskContext,
    Field(discriminator="type"),
]


class AgentTaskMessageContext(ProtocolModel):
    sender_agent_path: Annotated[str, Field(min_length=1)]
    kind: Literal["task"] = "task"
    context: AgentTaskContext
    content: Annotated[list[ContentBlock], Field(min_length=1)]


class AgentMessageContext(ProtocolModel):
    sender_agent_path: Annotated[str, Field(min_length=1)]
    kind: Literal["message"] = "message"
    content: Annotated[list[ContentBlock], Field(min_length=1)]


class AgentResultContext(ProtocolModel):
    sender_agent_path: str = Field(min_length=1)
    kind: Literal["result"] = "result"
    termination: AgentResultTermination


class AgentMessageEvent(ProtocolModel):
    type: Literal["agent_message"] = "agent_message"
    turn_id: Annotated[str, Field(min_length=1)]
    message: Annotated[
        AgentTaskMessageContext | AgentMessageContext | AgentResultContext,
        Field(discriminator="kind"),
    ]
    mode: Literal["queue", "steer"]
    # A steer that carries it while the Turn's pre-agent Hook decides is held as a
    # notification with this id.
    message_id: str | None = Field(default=None, exclude_if=lambda value: value is None)


class ContextMessageEvent(ProtocolModel):
    type: Literal["context_message"] = "context_message"
    content: Annotated[list[ContentBlock], Field(min_length=1)]


class ContextInputEvent(ProtocolModel):
    """Context that is a Turn's input. Queued while idle it starts a Turn (pre-agent hooks
    run, with `input_kind` `context`); steered it extends the running Turn, with no
    `turn_steered`. Empty content: the input is what waits for the Turn, the notifications
    and context sent before it (queue), or steering and notifications already waiting
    (steer); with none, Core rejects it as `invalid_command`."""

    type: Literal["context_input"] = "context_input"
    turn_id: Annotated[str, Field(min_length=1)]
    mode: Literal["queue", "steer"]
    content: list[ContentBlock] = Field(default_factory=list, exclude_if=lambda value: not value)


class InstructionsUpsertEvent(ProtocolModel):
    type: Literal["instructions_upsert"] = "instructions_upsert"
    key: InstructionsKey
    content: InstructionsContent


class InstructionsDeleteEvent(ProtocolModel):
    type: Literal["instructions_delete"] = "instructions_delete"
    key: InstructionsKey


class CompactEvent(ProtocolModel):
    type: Literal["compact"] = "compact"
    extra_instructions: str = ""


class SystemInstructionsChange(ProtocolModel):
    type: Literal["system_instructions"] = "system_instructions"
    value: str


class SettingsChange(ProtocolModel):
    type: Literal["settings"] = "settings"
    value: HarnessSettings


class CapabilitiesChange(ProtocolModel):
    type: Literal["capabilities"] = "capabilities"
    value: HarnessCapabilitySet


class SkillCatalogFingerprintChange(ProtocolModel):
    type: Literal["skill_catalog_fingerprint"] = "skill_catalog_fingerprint"
    value: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class PluginsChange(ProtocolModel):
    type: Literal["plugins"] = "plugins"
    value: list[PluginContextDefinition]


HarnessConfigurationChange = Annotated[
    SystemInstructionsChange
    | SettingsChange
    | CapabilitiesChange
    | SkillCatalogFingerprintChange
    | PluginsChange,
    Field(discriminator="type"),
]


class ReconfigureEvent(ProtocolModel):
    type: Literal["reconfigure"] = "reconfigure"
    changes: Annotated[list[HarnessConfigurationChange], Field(min_length=1)]


class NotificationEvent(ProtocolModel):
    type: Literal["notification"] = "notification"
    notification: HarnessNotification


class CompletionModelInputResyncRequestedEvent(ProtocolModel):
    type: Literal["completion_model_input_resync_requested"] = (
        "completion_model_input_resync_requested"
    )
    action_id: str


class CompletionSucceededEvent(ProtocolModel):
    type: Literal["completion_succeeded"] = "completion_succeeded"
    action_id: str
    result: CompletionResult


class CompletionFailedEvent(ProtocolModel):
    type: Literal["completion_failed"] = "completion_failed"
    action_id: str
    error: ProtocolError


type ApprovalOutcome = Literal["approve", "reject"]


class ApprovalCompletedEvent(ProtocolModel):
    type: Literal["approval_completed"] = "approval_completed"
    action_id: str
    outcome: ApprovalOutcome
    reason: str | None = Field(default=None, exclude_if=lambda value: value is None)
    """For a rejection: the text the model sees as the call's result and error message.
    Core ignores a blank one."""


type ApprovalFailureReason = Literal["timeout"]


class ApprovalFailedEvent(ProtocolModel):
    type: Literal["approval_failed"] = "approval_failed"
    action_id: str
    reason: ApprovalFailureReason


class PreAgentTurnContinue(ProtocolModel):
    type: Literal["continue"] = "continue"
    # Non-empty for a user Turn; for a context Turn it stays context, and empty means none:
    # the Turn runs on what waits for it, or Core skips it when nothing does.
    user_content: list[ContentBlock]


class HookSkip(ProtocolModel):
    type: Literal["skip"] = "skip"
    reason: list[ContentBlock] = Field(default_factory=list)


class HookContinue(ProtocolModel):
    type: Literal["continue"] = "continue"


class CompletionHookAccept(ProtocolModel):
    type: Literal["accept"] = "accept"
    acceptance: AgentCompletionAcceptance


class CompletionHookRetry(ProtocolModel):
    type: Literal["retry"] = "retry"
    feedback: Annotated[list[ContentBlock], Field(min_length=1)]


class CompletionHookReject(ProtocolModel):
    type: Literal["reject"] = "reject"
    reason: Annotated[list[ContentBlock], Field(min_length=1)]


CompletionHookOutput = Annotated[
    CompletionHookAccept | CompletionHookRetry | CompletionHookReject,
    Field(discriminator="type"),
]


class PreToolCallContinue(ProtocolModel):
    type: Literal["continue"] = "continue"
    effective_arguments: JsonObject = Field(default_factory=dict)


class PreAgentTurnHookResult(ProtocolModel):
    hook: Literal["pre_agent_turn"] = "pre_agent_turn"
    output: Annotated[PreAgentTurnContinue | HookSkip, Field(discriminator="type")]


class PreLlmCallHookResult(ProtocolModel):
    hook: Literal["pre_llm_call"] = "pre_llm_call"
    output: Annotated[HookContinue | HookSkip, Field(discriminator="type")]


class PostCompactionContinue(ProtocolModel):
    type: Literal["continue"] = "continue"
    additions: list[str | None]


class PostCompactionHookResult(ProtocolModel):
    hook: Literal["post_compaction"] = "post_compaction"
    output: PostCompactionContinue


class PostLlmCallHookResult(ProtocolModel):
    hook: Literal["post_llm_call"] = "post_llm_call"
    output: CompletionHookOutput


class PostAgentTurnHookResult(ProtocolModel):
    hook: Literal["post_agent_turn"] = "post_agent_turn"
    output: CompletionHookOutput


class PreToolCallHookResult(ProtocolModel):
    hook: Literal["pre_tool_call"] = "pre_tool_call"
    output: Annotated[PreToolCallContinue | HookSkip, Field(discriminator="type")]


class PostToolCallOutput(ProtocolModel):
    tool_result: ToolResult


class PostToolCallHookResult(ProtocolModel):
    hook: Literal["post_tool_call"] = "post_tool_call"
    output: PostToolCallOutput


HookResult = Annotated[
    PreAgentTurnHookResult
    | PreLlmCallHookResult
    | PostCompactionHookResult
    | PostLlmCallHookResult
    | PostAgentTurnHookResult
    | PreToolCallHookResult
    | PostToolCallHookResult,
    Field(discriminator="hook"),
]


class HookCompletedEvent(ProtocolModel):
    type: Literal["hook_completed"] = "hook_completed"
    action_id: str
    result: HookResult


class HookFailedEvent(ProtocolModel):
    type: Literal["hook_failed"] = "hook_failed"
    action_id: str
    error: ProtocolError


class ToolResultEvent(ProtocolModel):
    type: Literal["tool_result"] = "tool_result"
    action_id: str
    output: JsonValue = None
    content: list[ContentBlock] = Field(
        default_factory=list,
        exclude_if=lambda value: not value,
    )
    error: str | None = None
    result: ToolResult | None = None
    effective_arguments: JsonObject | None = None


class ToolSucceededEvent(ProtocolModel):
    type: Literal["tool_succeeded"] = "tool_succeeded"
    action_id: str
    call_id: str
    result: ToolSuccessResult
    # How long the tool ran, measured where it ran. When absent, Core uses its own step time.
    # Core reads it as a u64.
    duration_ms: Annotated[int, Field(ge=0, le=2**64 - 1)] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )


class ToolFailedEvent(ProtocolModel):
    type: Literal["tool_failed"] = "tool_failed"
    action_id: str
    call_id: str
    result: ToolFailureResult
    # How long the tool ran, measured where it ran. When absent, Core uses its own step time.
    # Core reads it as a u64.
    duration_ms: Annotated[int, Field(ge=0, le=2**64 - 1)] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )


class FilesystemWriteResult(ProtocolModel):
    type: Literal["write"] = "write"
    model_path: Annotated[str, Field(min_length=1)]


FilesystemResult = FilesystemWriteResult


class FilesystemSucceededEvent(ProtocolModel):
    type: Literal["filesystem_succeeded"] = "filesystem_succeeded"
    action_id: str
    result: FilesystemResult


class FilesystemFailedEvent(ProtocolModel):
    type: Literal["filesystem_failed"] = "filesystem_failed"
    action_id: str
    error: ProtocolError


class FailTurnEvent(ProtocolModel):
    type: Literal["fail_turn"] = "fail_turn"
    expected_turn_id: Annotated[str, Field(min_length=1)]
    action_id: str
    error: ProtocolError


class InterruptEvent(ProtocolModel):
    type: Literal["interrupt"] = "interrupt"
    expected_turn_id: Annotated[str, Field(min_length=1)]
    reason: str | None = None


Event = Annotated[
    UserMessageEvent
    | AgentMessageEvent
    | ContextMessageEvent
    | ContextInputEvent
    | InstructionsUpsertEvent
    | InstructionsDeleteEvent
    | CompactEvent
    | ReconfigureEvent
    | NotificationEvent
    | CompletionModelInputResyncRequestedEvent
    | CompletionSucceededEvent
    | CompletionFailedEvent
    | ApprovalCompletedEvent
    | ApprovalFailedEvent
    | HookCompletedEvent
    | HookFailedEvent
    | ToolSucceededEvent
    | ToolFailedEvent
    | FilesystemSucceededEvent
    | FilesystemFailedEvent
    | FailTurnEvent
    | InterruptEvent,
    Field(discriminator="type"),
]


class PendingCompletionAction(ProtocolModel):
    type: Literal["completion"] = "completion"
    purpose: Literal["agent", "compaction"] = "agent"
    action_id: str


class PendingApprovalAction(ProtocolModel):
    type: Literal["approval"] = "approval"
    action_id: str
    call_id: str
    grant_key: str


class PendingRuntimeBuiltinToolCallAction(ProtocolModel):
    type: Literal["runtime_builtin_tool_call"] = "runtime_builtin_tool_call"
    action_id: str
    call_id: str
    name: RuntimeBuiltinToolName


class PendingProvidedToolCallAction(ProtocolModel):
    type: Literal["provided_tool_call"] = "provided_tool_call"
    action_id: str
    call_id: str
    group_name: str
    tool_name: str


class PendingHookCallAction(ProtocolModel):
    type: Literal["hook_call"] = "hook_call"
    action_id: str
    hook: HookPoint
    hook_binding_ids: Annotated[list[str], Field(min_length=1)]


class PendingFilesystemWriteOperation(ProtocolModel):
    type: Literal["write"] = "write"
    workspace_path: Annotated[str, Field(min_length=1)]


PendingFilesystemOperation = PendingFilesystemWriteOperation


class PendingFilesystemAction(ProtocolModel):
    type: Literal["filesystem"] = "filesystem"
    action_id: str
    operation: PendingFilesystemOperation


PendingAction = Annotated[
    PendingCompletionAction
    | PendingApprovalAction
    | PendingRuntimeBuiltinToolCallAction
    | PendingProvidedToolCallAction
    | PendingHookCallAction
    | PendingFilesystemAction,
    Field(discriminator="type"),
]


class CommittedTokenUsage(ProtocolModel):
    """Committed reply and compaction tokens, summed over a Session (``token_usage``) or one
    Turn (``turn_token_usage``).
    """

    input_tokens: Annotated[int, Field(ge=0)]
    output_tokens: Annotated[int, Field(ge=0)]
    cached_input_tokens: Annotated[int, Field(ge=0)]
    """Input tokens read from the provider's cache; part of ``input_tokens``."""


class InactiveSessionInspection(ProtocolModel):
    has_pending_model_input: bool
    protocol_version: Literal[1]
    status: Literal["idle", "completed", "failed"]
    active_turn_id: None
    last_turn_id: str | None
    pending_actions: Annotated[list[PendingAction], Field(max_length=0)]
    message_count: Annotated[int, Field(ge=0)]
    context_revision: Annotated[int, Field(ge=0)]
    tool_catalog_revision: Annotated[int, Field(ge=0)]
    last_input_id: Annotated[int, Field(ge=0)]
    token_usage: CommittedTokenUsage | None = None
    context_tokens: Annotated[int, Field(ge=0)] | None = None
    turn_token_usage: CommittedTokenUsage | None = None
    instruction_keys: list[str] = Field(default_factory=list, exclude_if=lambda keys: not keys)
    """The keys of the live instructions the Runtime set, sorted."""


class RunningSessionInspection(ProtocolModel):
    has_pending_model_input: bool
    protocol_version: Literal[1]
    status: Literal["running"] = "running"
    active_turn_id: str
    last_turn_id: str | None
    pending_actions: Annotated[list[PendingAction], Field(min_length=1)]
    message_count: Annotated[int, Field(ge=0)]
    context_revision: Annotated[int, Field(ge=0)]
    tool_catalog_revision: Annotated[int, Field(ge=0)]
    last_input_id: Annotated[int, Field(ge=0)]
    token_usage: CommittedTokenUsage | None = None
    context_tokens: Annotated[int, Field(ge=0)] | None = None
    turn_token_usage: CommittedTokenUsage | None = None
    instruction_keys: list[str] = Field(default_factory=list, exclude_if=lambda keys: not keys)
    """The keys of the live instructions the Runtime set, sorted."""


class CompactingSessionInspection(ProtocolModel):
    has_pending_model_input: bool
    protocol_version: Literal[1]
    status: Literal["compacting"] = "compacting"
    active_turn_id: None
    last_turn_id: str | None
    pending_actions: Annotated[list[PendingAction], Field(min_length=1)]
    message_count: Annotated[int, Field(ge=0)]
    context_revision: Annotated[int, Field(ge=0)]
    tool_catalog_revision: Annotated[int, Field(ge=0)]
    last_input_id: Annotated[int, Field(ge=0)]
    token_usage: CommittedTokenUsage | None = None
    context_tokens: Annotated[int, Field(ge=0)] | None = None
    turn_token_usage: CommittedTokenUsage | None = None
    instruction_keys: list[str] = Field(default_factory=list, exclude_if=lambda keys: not keys)
    """The keys of the live instructions the Runtime set, sorted."""


SessionInspectionVariant = Annotated[
    InactiveSessionInspection | RunningSessionInspection | CompactingSessionInspection,
    Field(discriminator="status"),
]


class SessionInspection(RootModel[SessionInspectionVariant]):
    """Validated lifecycle-specific view returned by native Core inspection."""

    @property
    def has_pending_model_input(self) -> bool:
        return self.root.has_pending_model_input

    @property
    def protocol_version(self) -> Literal[1]:
        return self.root.protocol_version

    @property
    def status(self) -> Literal["idle", "running", "compacting", "completed", "failed"]:
        return self.root.status

    @property
    def active_turn_id(self) -> str | None:
        return self.root.active_turn_id

    @property
    def last_turn_id(self) -> str | None:
        return self.root.last_turn_id

    @property
    def pending_actions(self) -> list[PendingAction]:
        return self.root.pending_actions

    @property
    def message_count(self) -> int:
        return self.root.message_count

    @property
    def context_revision(self) -> int:
        return self.root.context_revision

    @property
    def tool_catalog_revision(self) -> int:
        return self.root.tool_catalog_revision

    @property
    def last_input_id(self) -> int:
        return self.root.last_input_id

    @property
    def token_usage(self) -> CommittedTokenUsage | None:
        return self.root.token_usage

    @property
    def context_tokens(self) -> int | None:
        return self.root.context_tokens

    @property
    def turn_token_usage(self) -> CommittedTokenUsage | None:
        return self.root.turn_token_usage

    @property
    def instruction_keys(self) -> list[str]:
        return self.root.instruction_keys


class DeterminismContext(ProtocolModel):
    time_unix_ms: Annotated[int, Field(ge=0, le=9007199254740991)]
    random_seed: Annotated[int, Field(ge=0, le=4294967295)]


class HarnessInput(ProtocolModel):
    protocol_version: Literal[1] = 1
    input_id: Annotated[int, Field(ge=1)]
    determinism: DeterminismContext
    command: Event


class SessionTransition(Transition):
    protocol_version: Literal[1]
    input_id: Annotated[int, Field(ge=1)]


class StaleInputRejection(ProtocolModel):
    code: Literal["stale_input"] = "stale_input"
    received_input_id: Annotated[int, Field(ge=1)]
    last_accepted_input_id: Annotated[int, Field(ge=0)]


class OutOfOrderInputRejection(ProtocolModel):
    code: Literal["out_of_order_input"] = "out_of_order_input"
    received_input_id: Annotated[int, Field(ge=1)]
    expected_input_id: Annotated[int, Field(ge=1)]


class InputConflictRejection(ProtocolModel):
    code: Literal["input_conflict"] = "input_conflict"
    input_id: Annotated[int, Field(ge=1)]


class InvalidStateRejection(ProtocolModel):
    code: Literal["invalid_state"] = "invalid_state"
    command_type: str
    state: Literal["idle", "running", "compacting"]


class InvalidCorrelationRejection(ProtocolModel):
    code: Literal["invalid_correlation"] = "invalid_correlation"
    received_action_id: str
    pending_action_ids: list[str] = Field(default_factory=list)


class QueueFullRejection(ProtocolModel):
    code: Literal["queue_full"] = "queue_full"


class InvalidCommandRejection(ProtocolModel):
    code: Literal["invalid_command"] = "invalid_command"
    error: ProtocolError


CommandRejection = Annotated[
    StaleInputRejection
    | OutOfOrderInputRejection
    | InputConflictRejection
    | InvalidStateRejection
    | InvalidCorrelationRejection
    | InvalidCommandRejection
    | QueueFullRejection,
    Field(discriminator="code"),
]


class AcceptedApplyResult(ProtocolModel):
    type: Literal["accepted"] = "accepted"
    transition: SessionTransition


class RejectedApplyResult(ProtocolModel):
    type: Literal["rejected"] = "rejected"
    rejection: CommandRejection


ApplyResult = Annotated[
    AcceptedApplyResult | RejectedApplyResult,
    Field(discriminator="type"),
]

_APPLY_RESULT_ADAPTER: TypeAdapter[ApplyResult] = TypeAdapter(ApplyResult)


def parse_apply_result(value: str) -> ApplyResult:
    return _APPLY_RESULT_ADAPTER.validate_json(value)


def is_programmatic_identifier(value: str) -> bool:
    """Whether `value` can name a tool group or a tool, as in `tools.<group>.<name>(...)`."""
    if not value:
        return False
    first, *rest = value
    return (first in "_$" or first.isascii() and first.isalpha()) and all(
        character in "_$" or character.isascii() and character.isalnum() for character in rest
    )


def _is_skill_name(value: str) -> bool:
    qualifier, separator, skill_name = value.partition(":")
    if not separator:
        return _is_unqualified_skill_name(value)
    return (
        ":" not in skill_name
        and _is_skill_qualifier(qualifier)
        and _is_unqualified_skill_name(skill_name)
    )


def _is_skill_qualifier(value: str) -> bool:
    # Usually the name of the plugin that provides the skill, such as
    # `acme-tools`; a programmatic identifier such as a tool namespace is
    # accepted too.
    return bool(value) and all(
        character.isascii() and (character.isalnum() or character in "-._$") for character in value
    )


def _is_unqualified_skill_name(value: str) -> bool:
    return bool(value) and all(
        segment and all(character.isascii() and character.isalnum() for character in segment)
        for segment in value.split("-")
    )


def _reject_duplicates(description: str, values: list[str]) -> None:
    seen: set[str] = set()
    for value in values:
        if value in seen:
            raise ValueError(f"duplicate {description} {value!r}")
        seen.add(value)


def json_schema_object(schema: JsonSchema) -> JsonObject:
    if isinstance(schema, dict):
        return schema
    return {} if schema else {"not": {}}


__all__ = [
    "FILE_SYSTEM_BASH_TOOL_NAME",
    "SELF_WAIT_TOOL_NAME",
    "SKILL_READ_TOOL_NAME",
    "AgentResultContext",
    "AgentResultError",
    "AgentResultNotificationSource",
    "AgentResultTermination",
    "AgentResultTerminationAdapter",
    "CancelledAgentResult",
    "CompletedAgentResult",
    "FailedAgentResult",
    "JsonObject",
    "JsonSchema",
    "RUNTIME_BUILTIN_TOOL_NAMES",
    "ALWAYS_RESERVED_RUNTIME_BUILTIN_TOOL_NAMES",
    "ALWAYS_RESERVED_TOOL_NAMESPACES",
    "AcceptCandidate",
    "AcceptedApplyResult",
    "Action",
    "ActionAbandonedObservation",
    "ActionDirective",
    "ActionsNextAction",
    "AlwaysHookSelector",
    "AgentLLMCallAction",
    "AgentCompletionAcceptance",
    "AgentCompletionCandidateDiscardedObservation",
    "AgentTypeDefinition",
    "AgentToolFeature",
    "BackgroundProcessFeature",
    "ApplyResult",
    "ApprovalAction",
    "ApprovalCompletedEvent",
    "ApprovalFailedEvent",
    "ApprovalFailureReason",
    "ApprovalOutcome",
    "AssistantMessage",
    "AssistantMessageCommittedObservation",
    "AssistantPart",
    "AsyncToolNotificationSource",
    "AudioContentBlock",
    "AutomaticCompactionPolicy",
    "AutomaticCompactionLLMCallAction",
    "AutomaticContextCompactedObservation",
    "AutomaticContextCompactionFailedObservation",
    "BackgroundProcessNotificationSource",
    "BashSettings",
    "BashTimeoutSettings",
    "BlobResourceContents",
    "CandidateMessage",
    "CapabilitiesChange",
    "CommandEnvironment",
    "CommandRejection",
    "CommittedTokenUsage",
    "CompactEvent",
    "CompactingTurn",
    "CompletedTurn",
    "CompletionCandidate",
    "CompletionModelInputResyncRequestedEvent",
    "CompletionFailedEvent",
    "CompletionFinishReason",
    "CompletionHookAccept",
    "CompletionHookReject",
    "CompletionHookRetry",
    "CompletionResult",
    "CompletionResultPart",
    "CompletionResultToolCallPart",
    "CompletionSucceededEvent",
    "ConnectorToolGroupMetadata",
    "ContentAnnotations",
    "ContentBlock",
    "ContentBlocksAdapter",
    "ContentBlockMetadata",
    "ContentIcon",
    "ContextSettings",
    "EnabledAgentTools",
    "EnabledBackgroundProcesses",
    "EnabledFileSystem",
    "EnabledModelWait",
    "NotificationSettings",
    "QueueFullRejection",
    "ContextCompactedObservation",
    "ContextCompactedObservationVariant",
    "ContextCompactionFailedObservation",
    "ContextCompactionFailedObservationVariant",
    "ContextMessageEvent",
    "ContextInputEvent",
    "DeterminismContext",
    "DisabledCommandEnvironment",
    "DisabledCompactionPolicy",
    "DisabledLargeOutputPolicy",
    "DisabledRuntimeToolFeature",
    "DispatchActionDirective",
    "EmbeddedResourceContentBlock",
    "Event",
    "FailTurnEvent",
    "FailedTurn",
    "FileSystemFeature",
    "FilesystemLargeOutputPolicy",
    "FilesystemAction",
    "FilesystemFailedEvent",
    "FilesystemOperation",
    "FilesystemResult",
    "FilesystemSucceededEvent",
    "FilesystemWriteOperation",
    "FilesystemWriteResult",
    "ExternalToolCall",
    "HarnessCapabilitySet",
    "HarnessConfig",
    "HarnessConfigUpdate",
    "HarnessConfigurationChange",
    "HarnessSettings",
    "HarnessInput",
    "HarnessNotification",
    "HarnessHookBinding",
    "HarnessHookSelector",
    "HarnessHookToolKey",
    "HookCallAction",
    "HookContextCategory",
    "HookContextCategoryId",
    "HookContextUsage",
    "HookCompletedEvent",
    "HookContinue",
    "HookFailedEvent",
    "HookPoint",
    "HookResult",
    "HookSkip",
    "HookToolCall",
    "IdleTurn",
    "FixedImageCostRule",
    "ImageContentBlock",
    "ImageCostRule",
    "InMemoryBashCommandEnvironment",
    "InMemoryBashUnavailableCapability",
    "InputConflictRejection",
    "InterruptEvent",
    "InterruptedTurn",
    "InvalidCommandRejection",
    "InvalidCorrelationRejection",
    "InvalidJsonToolArguments",
    "InvalidStateRejection",
    "JsonToolArguments",
    "GitBashCommandEnvironment",
    "KeepActionDirective",
    "InstructionsDeleteEvent",
    "CatalogPlacement",
    "InstructionsSettings",
    "InstructionsUpsertEvent",
    "KnowledgeFolderDefinition",
    "LargeOutputPolicy",
    "LargeOutputSerializedObservation",
    "LLMCallAction",
    "LLMCallActionVariant",
    "ModelFacts",
    "ModelInputUpdate",
    "ModelMessageAppend",
    "ModelMessageReplace",
    "ModelMessageUpdate",
    "ModelToolCatalogKeep",
    "ModelToolCatalogReplace",
    "ModelToolCatalogUpdate",
    "ModelWaitFeature",
    "ManualCompactionLLMCallAction",
    "ManualContextCompactedObservation",
    "ManualContextCompactionFailedObservation",
    "Message",
    "ModelToolCallPart",
    "NextAction",
    "NoNextAction",
    "NotificationEvent",
    "NotificationDeliveredObservation",
    "NotificationReceivedObservation",
    "NotificationSource",
    "Observation",
    "OutOfOrderInputRejection",
    "OutputType",
    "PendingAction",
    "PendingApprovalAction",
    "PendingCompletionAction",
    "PendingFilesystemAction",
    "PendingFilesystemOperation",
    "PendingFilesystemWriteOperation",
    "PendingHookCallAction",
    "PendingProvidedToolCallAction",
    "PendingRuntimeBuiltinToolCallAction",
    "PermissionDecision",
    "PermissionPolicy",
    "PermissionRule",
    "PluginContextDefinition",
    "PluginsChange",
    "PostAgentTurnHookAction",
    "PostAgentTurnHookResult",
    "PostCompactionHookAction",
    "PostLlmCallHookAction",
    "PostCompactionContinue",
    "PostCompactionHookResult",
    "PostLlmCallHookResult",
    "PostToolCallHookAction",
    "PostToolCallHookResult",
    "PostToolCallOutput",
    "PowerShellCommandEnvironment",
    "PreAgentTurnContinue",
    "PreAgentTurnHookAction",
    "PreAgentTurnHookResult",
    "PreLlmCallHookAction",
    "PreLlmCallHookResult",
    "PreToolCallContinue",
    "PreToolCallHookAction",
    "PreToolCallHookResult",
    "ProtocolError",
    "ProtocolModel",
    "ProgrammaticToolSettings",
    "ProvidedToolCall",
    "ProvidedToolCallAction",
    "ProvidedToolDefinition",
    "ReadFileDocuments",
    "ReadFileImages",
    "ReadFileSupport",
    "ReasoningContent",
    "ReasoningPart",
    "ReasoningRedactedContent",
    "ReasoningSummaryContent",
    "ReasoningTextContent",
    "ReconfigureEvent",
    "RefreshActionDirective",
    "RejectedApplyResult",
    "ReplaceAssistantContent",
    "ResourceContents",
    "ResourceLinkContentBlock",
    "RunningTurn",
    "SessionInspection",
    "SessionTransition",
    "SettingsChange",
    "SkillDefinition",
    "SkillCatalogFingerprintChange",
    "skill_catalog_fingerprint",
    "StaleInputRejection",
    "SubagentNotificationSource",
    "SystemInstructionsChange",
    "SystemMessage",
    "TextContentBlock",
    "TextResourceContents",
    "TokenUsage",
    "ToolArguments",
    "ToolCall",
    "ToolCallAction",
    "ToolDefinition",
    "ToolDiscoveryFinishedObservation",
    "ToolDiscoverySummary",
    "ToolExecutionFinishedObservation",
    "ToolExecutionStartedObservation",
    "ToolFailedEvent",
    "ToolFailureResult",
    "ToolGroupDefinition",
    "ToolSettings",
    "ToolKeysHookSelector",
    "ToolMessage",
    "ToolResult",
    "ToolResultAdapter",
    "ToolResultCommittedObservation",
    "ToolResultEvent",
    "RuntimeBuiltinToolCall",
    "RuntimeBuiltinToolCallAction",
    "RuntimeBuiltinToolName",
    "RuntimeToolFeature",
    "ToolSucceededEvent",
    "ToolSuccessResult",
    "UnsetStructuredContentOmitted",
    "Transition",
    "Turn",
    "TurnSettings",
    "DisabledOutputLimitRecovery",
    "OutputLimitRecovery",
    "RetryOutputLimitRecovery",
    "TurnCompletedObservation",
    "TurnStopReason",
    "TurnInputKind",
    "TurnFailedObservation",
    "WarningCode",
    "WarningObservation",
    "TurnInterruptedObservation",
    "TurnStartedObservation",
    "TurnInputCommitted",
    "TurnInputDiscarded",
    "TurnInputOutcome",
    "TurnInputSettledObservation",
    "TurnSteeringReceivedObservation",
    "UnixCommandEnvironment",
    "TurnSteeredObservation",
    "UserMessage",
    "UserMessageEvent",
    "CompactionModelWindow",
    "CompactionPolicy",
    "EnabledRuntimeToolFeature",
    "SkillsFeature",
    "WhenConfiguredSkills",
    "is_programmatic_identifier",
    "json_schema_object",
    "parse_apply_result",
    "tool_call_wire_arguments",
]
