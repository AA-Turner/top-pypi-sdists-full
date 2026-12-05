import importlib
import warnings
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from mistralai.agents import pattern, redaction
    from mistralai.vibe_agents.sdk import agents
    from mistralai.vibe_agents.sdk.agents import (
        Agent,
        AgentsError,
        AgentSettings,
        AgentSettingsPatch,
        AllConnectors,
        AllConnectorsSettings,
        AllowApproval,
        AllRegistrySkills,
        AllRegistrySkillsSettings,
        AlreadySettled,
        Answered,
        APIConnectionError,
        APIStatusError,
        APITimeoutError,
        ApprovalCallbackContext,
        ApprovalHandler,
        ApprovalRequest,
        ApprovalTool,
        AudioContentBlock,
        AuthenticationError,
        BashkitSandbox,
        BashkitSandboxSettings,
        BashTimeout,
        Blocked,
        Builtins,
        BuiltinsSettingsPatch,
        Busy,
        CallbackContext,
        CallbackOpened,
        CallbackResolved,
        CallbackSession,
        CancelledTermination,
        Client,
        ClientTool,
        ClientToolAnswer,
        ClientToolAnswerError,
        ClientToolAnswers,
        ClientToolCall,
        Completed,
        CompletedTermination,
        Connector,
        ConnectorSettings,
        ContentAnnotations,
        ContextMessage,
        DangerousLocalSandbox,
        DenyApproval,
        Depends,
        EgressPolicy,
        EmbeddedResourceContentBlock,
        EntryAdded,
        EntryCompleted,
        Event,
        ExperimentalWarning,
        Failed,
        FailedTermination,
        GitHubBinding,
        HeaderBinding,
        HeaderBindingSettings,
        HistoryImportEntry,
        HistoryImportMessage,
        HistoryImportReasoning,
        HistoryImportSnapshot,
        HistoryImportToolCall,
        HistoryImportToolResult,
        Hook,
        HookCallbackContext,
        HookDecision,
        ImageContentBlock,
        InternalServerError,
        Interrupted,
        InvalidCursorError,
        InvalidOutput,
        KeepCallbackOpen,
        LegacySessionError,
        LocalDockerSandbox,
        LocalRuntime,
        LocalSkillBundle,
        LocalSkillBundleSettings,
        LocalSkillFile,
        MessageEntry,
        MistralApiBinding,
        MistralConnectorNotFoundError,
        MistralSandbox,
        MistralSandboxSettings,
        MistralSecret,
        Network,
        NoSandbox,
        NoSandboxSettings,
        NotFound,
        Notice,
        ObservationLost,
        OpenApproval,
        OpenCallback,
        OpenClientToolCall,
        OpenSignIn,
        OutcomeUnknownError,
        PermissionDeniedError,
        PermissionMode,
        PermissionPolicy,
        PermissionRule,
        ProgrammaticToolCallingConfig,
        ProtocolError,
        PythonTool,
        RateLimitError,
        RegistrySkill,
        RegistrySkillSettings,
        RemoteAgentDeploymentNotFoundError,
        RemoteMCP,
        RemoteMCPSettings,
        ResourceLinkContentBlock,
        Running,
        Sandbox,
        SandboxCallbackContext,
        SandboxExecutionResult,
        SandboxHeaderBindingSettings,
        SandboxHook,
        SandboxSettings,
        SandboxSettingsPatch,
        SandboxWorkspaceSkills,
        SdkError,
        Session,
        SessionAgentCustomization,
        SessionAgentSettingsPatch,
        SessionBusyError,
        SessionConfigMismatchError,
        SessionGitProviderIntegration,
        SessionGitResource,
        SessionHeaderBindingSettings,
        SessionIdempotencyConflictError,
        SessionInfo,
        SessionInput,
        SessionInstructionsRejectedError,
        SessionInUseError,
        SessionMessageRejectedError,
        SessionMistralApiBinding,
        SessionNotFoundError,
        SessionSandboxSettingsPatch,
        SessionStartupTimeoutError,
        SessionTerminatedError,
        SessionUpdated,
        SessionWorkspaceHeaderBindings,
        SignInAnswer,
        SignInRequest,
        State,
        Subagent,
        SubagentPolicy,
        Termination,
        TextContentBlock,
        TextDelta,
        TokenUsage,
        ToolAnnotations,
        ToolCall,
        ToolCallArgumentsDelta,
        ToolCallbackContext,
        ToolCallEntry,
        ToolDefinition,
        ToolError,
        ToolModelAccess,
        ToolResult,
        ToolResultEntry,
        Turn,
        TurnConflict,
        TurnEnded,
        TurnNotFoundError,
        TurnStarted,
        TurnState,
        TurnUpdated,
        UnknownConnectorSettings,
        UnknownContentBlock,
        UnknownEntry,
        UnknownEvent,
        UnknownHeaderBindingSettings,
        UnknownOpenCallback,
        UnknownOutcome,
        UnknownSandboxSettings,
        UnknownSkillSettings,
        UnknownTermination,
        UnknownValue,
        UnsupportedAgentFeatureError,
        UnsupportedSessionProcedureError,
        WorkspaceHeaderBindings,
        all_connectors,
        all_registry_skills,
        client_tool,
        connector,
        hook,
        list_sessions,
        local_runtime,
        now,
        random,
        reject,
        retry,
        skip,
        sleep,
        testing,
        tool,
        uuid4,
    )

    # Deprecated 1.1.0rc12 and rc14 names, not exported: see `_RENAMED`, `_HOST_ERRORS` and `__getattr__` below.
    from mistralai.vibe_agents.sdk.agents import ClientToolDefinition as ClientToolDefinition
    from mistralai.vibe_agents.sdk.agents import Context as Context
    from mistralai.vibe_agents.sdk.agents import Harness as Harness
    from mistralai.vibe_agents.sdk.agents import HookSession as HookSession
    from mistralai.vibe_agents.sdk.agents import JsonFileSessionJournal as JsonFileSessionJournal
    from mistralai.vibe_agents.sdk.agents import LocalSessionProcedureError as LocalSessionProcedureError
    from mistralai.vibe_agents.sdk.agents import ParentHarness as ParentHarness
    from mistralai.vibe_agents.sdk.agents import ParentSandbox as ParentSandbox
    from mistralai.vibe_agents.sdk.agents import RemoteSessionConflictError as RemoteSessionConflictError
    from mistralai.vibe_agents.sdk.agents import RemoteSessionNotFoundError as RemoteSessionNotFoundError
    from mistralai.vibe_agents.sdk.agents import RemoteSessionOutcomeUnknownError as RemoteSessionOutcomeUnknownError
    from mistralai.vibe_agents.sdk.agents import RemoteSessionStartupTimeoutError as RemoteSessionStartupTimeoutError
    from mistralai.vibe_agents.sdk.agents import RemoteSessionStreamLostError as RemoteSessionStreamLostError
    from mistralai.vibe_agents.sdk.agents import SandboxHookContext as SandboxHookContext
    from mistralai.vibe_agents.sdk.agents import Tool as Tool
    from mistralai.vibe_agents.sdk.agents import VibeHarness as VibeHarness


# `from mistralai import agents` reaches the SDK's public names directly;
# `from mistralai.agents import agents` keeps returning the module that holds them.
__all__ = [
    "agents",
    "pattern",
    "redaction",
    "Agent",
    "AgentsError",
    "AllConnectors",
    "AllRegistrySkills",
    "APIConnectionError",
    "APIStatusError",
    "APITimeoutError",
    "AuthenticationError",
    "AudioContentBlock",
    "AllowApproval",
    "AlreadySettled",
    "Answered",
    "ApprovalCallbackContext",
    "ApprovalHandler",
    "ApprovalRequest",
    "ApprovalTool",
    "BashTimeout",
    "BashkitSandbox",
    "Blocked",
    "Builtins",
    "Busy",
    "CallbackContext",
    "CallbackOpened",
    "CallbackResolved",
    "CallbackSession",
    "Client",
    "ClientTool",
    "ClientToolAnswer",
    "ClientToolAnswerError",
    "ClientToolAnswers",
    "ClientToolCall",
    "Completed",
    "Connector",
    "ContentAnnotations",
    "ContextMessage",
    "DangerousLocalSandbox",
    "DenyApproval",
    "Depends",
    "EgressPolicy",
    "EmbeddedResourceContentBlock",
    "EntryAdded",
    "EntryCompleted",
    "Event",
    "ExperimentalWarning",
    "Failed",
    "GitHubBinding",
    "HeaderBinding",
    "HistoryImportEntry",
    "HistoryImportMessage",
    "HistoryImportReasoning",
    "HistoryImportSnapshot",
    "HistoryImportToolCall",
    "HistoryImportToolResult",
    "Hook",
    "HookCallbackContext",
    "HookDecision",
    "InternalServerError",
    "ImageContentBlock",
    "Interrupted",
    "InvalidCursorError",
    "InvalidOutput",
    "KeepCallbackOpen",
    "LegacySessionError",
    "LocalDockerSandbox",
    "LocalRuntime",
    "LocalSkillBundle",
    "LocalSkillFile",
    "MistralApiBinding",
    "MistralConnectorNotFoundError",
    "MistralSandbox",
    "MistralSecret",
    "Network",
    "NoSandbox",
    "NotFound",
    "MessageEntry",
    "Notice",
    "ObservationLost",
    "OpenApproval",
    "OpenCallback",
    "OpenClientToolCall",
    "OpenSignIn",
    "OutcomeUnknownError",
    "PermissionDeniedError",
    "PermissionMode",
    "PermissionPolicy",
    "PermissionRule",
    "ProgrammaticToolCallingConfig",
    "ProtocolError",
    "PythonTool",
    "RateLimitError",
    "RegistrySkill",
    "RemoteAgentDeploymentNotFoundError",
    "RemoteMCP",
    "ResourceLinkContentBlock",
    "Running",
    "Sandbox",
    "SandboxCallbackContext",
    "SandboxExecutionResult",
    "SandboxHook",
    "SandboxWorkspaceSkills",
    "SdkError",
    "Session",
    "SessionAgentCustomization",
    "SessionAgentSettingsPatch",
    "SessionSandboxSettingsPatch",
    "AgentSettings",
    "AgentSettingsPatch",
    "AllConnectorsSettings",
    "AllRegistrySkillsSettings",
    "BashkitSandboxSettings",
    "BuiltinsSettingsPatch",
    "ConnectorSettings",
    "LocalSkillBundleSettings",
    "MistralSandboxSettings",
    "NoSandboxSettings",
    "RegistrySkillSettings",
    "RemoteMCPSettings",
    "SandboxHeaderBindingSettings",
    "HeaderBindingSettings",
    "SessionHeaderBindingSettings",
    "SandboxSettings",
    "SandboxSettingsPatch",
    "SessionGitProviderIntegration",
    "SessionGitResource",
    "SessionMistralApiBinding",
    "SessionWorkspaceHeaderBindings",
    "SessionBusyError",
    "SessionConfigMismatchError",
    "SessionIdempotencyConflictError",
    "SessionInUseError",
    "SessionInfo",
    "SessionInput",
    "SessionInstructionsRejectedError",
    "SessionMessageRejectedError",
    "SessionNotFoundError",
    "SessionStartupTimeoutError",
    "SessionTerminatedError",
    "SessionUpdated",
    "SignInAnswer",
    "SignInRequest",
    "State",
    "Subagent",
    "SubagentPolicy",
    "Termination",
    "CompletedTermination",
    "CancelledTermination",
    "FailedTermination",
    "UnknownOutcome",
    "UnknownConnectorSettings",
    "UnknownHeaderBindingSettings",
    "UnknownSandboxSettings",
    "UnknownSkillSettings",
    "UnknownTermination",
    "UnknownValue",
    "TextContentBlock",
    "TextDelta",
    "TokenUsage",
    "ToolAnnotations",
    "ToolCall",
    "ToolCallArgumentsDelta",
    "ToolCallEntry",
    "ToolCallbackContext",
    "ToolDefinition",
    "ToolError",
    "ToolModelAccess",
    "ToolResult",
    "ToolResultEntry",
    "Turn",
    "TurnConflict",
    "TurnEnded",
    "TurnNotFoundError",
    "TurnStarted",
    "TurnState",
    "TurnUpdated",
    "UnknownContentBlock",
    "UnknownEntry",
    "UnknownEvent",
    "UnknownOpenCallback",
    "UnsupportedAgentFeatureError",
    "UnsupportedSessionProcedureError",
    "WorkspaceHeaderBindings",
    "all_connectors",
    "all_registry_skills",
    "client_tool",
    "connector",
    "hook",
    "list_sessions",
    "local_runtime",
    "now",
    "random",
    "reject",
    "retry",
    "skip",
    "sleep",
    "testing",
    "tool",
    "uuid4",
]


# 1.1.0rc12 names of the callback types and of the errors this package exported: not exported, but still
# readable with a DeprecationWarning. The `agents` module holds the table of their new names and the warning text.
_RENAMED = frozenset(
    {
        "Context",
        "HookSession",
        "RemoteSessionNotFoundError",
        "RemoteSessionOutcomeUnknownError",
        "RemoteSessionStartupTimeoutError",
        "RemoteSessionStreamLostError",
        "SandboxHookContext",
    }
)

# The 1.1.0rc12 Harness names and the 1.0 `ParentSandbox`: not exported, but still readable with a
# DeprecationWarning that names the fields to set instead. The `agents` module holds the table of classes and
# the warning text.
_DEPRECATED_HARNESS = frozenset({"Harness", "VibeHarness", "ParentHarness", "ParentSandbox"})

# The 1.1.0rc14 host-specific error names this package exported (see `_HOST_ERRORS` in the `agents` module).
_HOST_ERRORS = frozenset({"LocalSessionProcedureError", "RemoteSessionConflictError"})


# Hidden from type checkers, which read the names from the imports above and so still report a
# misspelt `agents.Agnet` instead of typing every unknown attribute as `object`.
if not TYPE_CHECKING:

    def __getattr__(name: str) -> object:
        if name == "Tool":
            # The 1.1.0rc12 name of a Python tool: not exported, but still readable with a DeprecationWarning.
            # The `agents` module holds the warning text.
            agents_module = _agents_module()
            warnings.warn(agents_module._TOOL_WARNING, DeprecationWarning, stacklevel=2)
            return agents_module.PythonTool
        if name in _RENAMED:
            agents_module = _agents_module()
            # Not stored in the namespace, so that every read warns, at the caller's line.
            warnings.warn(agents_module._renamed_warning(name), DeprecationWarning, stacklevel=2)
            return agents_module._renamed_class(name)
        if name in _DEPRECATED_HARNESS:
            agents_module = _agents_module()
            warnings.warn(agents_module._harness_warning(name), DeprecationWarning, stacklevel=2)
            return agents_module._DEPRECATED_HARNESS[name]
        if name == "ClientToolDefinition":
            # The 1.1.0 pre-release name of a client tool's declaration: not exported, but still readable with
            # a DeprecationWarning. The `agents` module holds the class and the warning text.
            agents_module = _agents_module()
            warnings.warn(agents_module._CLIENT_TOOL_DEFINITION_WARNING, DeprecationWarning, stacklevel=2)
            return agents_module._ClientToolDefinition
        if name == "JsonFileSessionJournal":
            # The 1.1.0rc14 name of the experimental session journal: not exported, but still readable with a
            # DeprecationWarning. The `agents` module holds the class and the warning text.
            agents_module = _agents_module()
            warnings.warn(agents_module._JSON_FILE_SESSION_JOURNAL_WARNING, DeprecationWarning, stacklevel=2)
            return agents_module._JsonFileSessionJournal
        if name in _HOST_ERRORS:
            # The 1.1.0rc14 host-specific error names: not exported, but still readable with a DeprecationWarning.
            # The `agents` module holds the classes and the warning text.
            agents_module = _agents_module()
            warnings.warn(agents_module._host_error_warning(name), DeprecationWarning, stacklevel=2)
            return agents_module._HOST_ERRORS[name]
        if name not in __all__:
            raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

        module = _import(name)
        value = module if name in ("agents", "pattern", "redaction") else getattr(module, name)
        # Python calls a module's `__getattr__` on every lookup of a name its namespace lacks. Storing
        # the value makes later `agents.X` accesses plain lookups that skip the setup above.
        globals()[name] = value
        return value

    def _agents_module() -> Any:
        # The cached module once a first read resolved it, so later reads skip `_import`'s setup.
        return globals().get("agents") or __getattr__("agents")

    def _import(name: str) -> object:
        from mistralai.agents import _silence  # noqa: PLC0415

        # Deferred until a public SDK name is actually requested, so the `agents` CLI, which lives in this
        # package, starts without loading the SDK.
        with _silence.sdk_imports():
            if name in ("pattern", "redaction"):
                return importlib.import_module(f"mistralai.agents.{name}")
            return importlib.import_module("mistralai.vibe_agents.sdk.agents")

    # Lists the public names before `__getattr__` resolves them, for REPL completion and `help()`.
    def __dir__() -> list[str]:
        return sorted(set(globals()) | set(__all__))
