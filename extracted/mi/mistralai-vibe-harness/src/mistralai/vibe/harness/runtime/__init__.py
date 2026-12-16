"""Portable durable Session Runtime.

- `SessionCommandHandler` is the driving command interface.
- `SessionRuntime` commits commands and completed Actions around Harness Core.
- `RuntimeSessionState` is the complete serializable recovery aggregate.
- `capabilities` binds Provided Tools, Hooks, callbacks, MCP, and connectors.
- `completion`, `tools`, and `hosts` contain outbound ports and host
  implementations.
"""

from .completion.models import (
    CompletionError,
    CompletionFailure,
    CompletionRequest,
    CompletionUsage,
    ModelAssistantContentDelta,
    ModelCompletionFinished,
    ModelReasoningRedactedDelta,
    ModelReasoningSummaryDelta,
    ModelReasoningTextDelta,
    ModelResponseIdentified,
    ModelToolCallArgumentsDelta,
    ModelToolCallStartedDelta,
)
from .completion.policy import CompletionRequestPolicy
from .completion.provider import CallableCompletionProvider
from .errors import (
    HarnessCommandRejectedError,
    HarnessCompletionFailedError,
    HarnessInterruptedError,
    HarnessTurnFailedError,
    RuntimeCommitError,
    ToolNameCollisionError,
    UnboundCapabilityRouteError,
)
from .genai import (
    AgentOperationCompleted,
    AgentOperationFailed,
    AgentOperationFinished,
    AgentOperationInterrupted,
    AgentOperationStarted,
    HookOperationFinished,
    ModelOperationCancelled,
    ModelOperationCompleted,
    ModelOperationErrored,
    ModelOperationFailed,
    ModelOperationFinished,
    ModelOperationStarted,
    ToolOperationCancelled,
    ToolOperationCompleted,
    ToolOperationFailed,
    ToolOperationFinished,
    ToolOperationStarted,
)
from .hosts.local.action_executor import DirectActionExecutor
from .hosts.local.active_turn import InMemoryActiveTurnCommandSource
from .hosts.local.determinism import LocalDeterminismSource
from .hosts.local.events import InMemorySessionEventPublisher
from .hosts.local.journal import InMemorySessionJournal, JsonFileSessionJournal
from .hosts.local.tools import (
    MAX_FILE_BYTES,
    LocalWorkspaceTools,
)
from .observability import ObservabilityEvent, ObservabilitySink, ObservationContext
from .processes import (
    DEFAULT_BACKGROUND_PROCESS_LIMIT,
    BackgroundProcessGateway,
    BackgroundProcessOperationCancelledError,
    BackgroundProcessOperationError,
    ProcessRecord,
)
from .session.actions.executor import UnsupportedHarnessActionError
from .session.active_turn import (
    ActiveTurnCommandAdmission,
    ActiveTurnCommandCandidate,
    ActiveTurnCommandSource,
    ActiveTurnSessionCommand,
)
from .session.commands import (
    AgentMessageAccepted,
    AgentMessageCommand,
    ContextMessage,
    InterruptTurnCommand,
    NotificationCommand,
    SendMessageCommand,
    SessionCommand,
    SessionCommandAccepted,
    SessionCommandBusy,
    SessionCommandHandler,
    SessionCommandRejected,
    SessionCommandResult,
    StartTurnCommand,
    SteerTurnCommand,
)
from .session.events.state import SessionEventBatch
from .session.model_wait import ModelWaitPolicy
from .session.processes import BackgroundNotificationPolicy, ProcessWatcherPolicy
from .session.programs import ProgramExecutionPolicy
from .session.runtime import SessionRuntime
from .session.state import (
    CompletedRuntimeTurn,
    FailedRuntimeTurn,
    InterruptedRuntimeTurn,
    RuntimeSessionState,
)
from .session.turn_policy import TurnExecutionPolicy
from .session.turns import (
    NeverRequestTurnContinuation,
    TurnCompleted,
    TurnContinuationPolicy,
    TurnContinuationRequested,
    TurnFailed,
    TurnInterrupted,
    TurnRunResult,
)
from .tools.models import (
    ToolExecutionFailed,
    ToolExecutionResult,
    ToolExecutionSucceeded,
    ToolFailure,
)
from .tools.processes import (
    BUILTIN_PROCESS_TOOLS,
    BackgroundProcessToolHandler,
    build_background_process_tool_handlers,
)

__all__ = [
    "AgentMessageAccepted",
    "AgentMessageCommand",
    "ProgramExecutionPolicy",
    "TurnExecutionPolicy",
    "BackgroundNotificationPolicy",
    "ProcessWatcherPolicy",
    "CompletionRequestPolicy",
    "ModelWaitPolicy",
    "ActiveTurnCommandAdmission",
    "ActiveTurnCommandCandidate",
    "ActiveTurnCommandSource",
    "ActiveTurnSessionCommand",
    "CallableCompletionProvider",
    "BUILTIN_PROCESS_TOOLS",
    "BackgroundProcessOperationCancelledError",
    "BackgroundProcessOperationError",
    "BackgroundProcessGateway",
    "BackgroundProcessToolHandler",
    "CompletedRuntimeTurn",
    "CompletionError",
    "CompletionFailure",
    "CompletionRequest",
    "CompletionUsage",
    "ContextMessage",
    "DirectActionExecutor",
    "DEFAULT_BACKGROUND_PROCESS_LIMIT",
    "FailedRuntimeTurn",
    "HarnessCommandRejectedError",
    "HarnessCompletionFailedError",
    "HarnessInterruptedError",
    "HarnessTurnFailedError",
    "InMemoryActiveTurnCommandSource",
    "InMemorySessionEventPublisher",
    "InMemorySessionJournal",
    "InterruptTurnCommand",
    "InterruptedRuntimeTurn",
    "JsonFileSessionJournal",
    "LocalDeterminismSource",
    "LocalWorkspaceTools",
    "MAX_FILE_BYTES",
    "AgentOperationCompleted",
    "AgentOperationFailed",
    "AgentOperationFinished",
    "AgentOperationInterrupted",
    "AgentOperationStarted",
    "ModelOperationCancelled",
    "ModelOperationCompleted",
    "ModelOperationErrored",
    "ModelOperationFailed",
    "ModelOperationFinished",
    "ModelOperationStarted",
    "ModelAssistantContentDelta",
    "ModelCompletionFinished",
    "ModelReasoningRedactedDelta",
    "ModelReasoningSummaryDelta",
    "ModelReasoningTextDelta",
    "ModelResponseIdentified",
    "ModelToolCallArgumentsDelta",
    "ModelToolCallStartedDelta",
    "NotificationCommand",
    "ProcessRecord",
    "RuntimeCommitError",
    "ToolNameCollisionError",
    "UnboundCapabilityRouteError",
    "RuntimeSessionState",
    "SendMessageCommand",
    "SessionCommand",
    "SessionCommandAccepted",
    "SessionCommandBusy",
    "SessionCommandHandler",
    "SessionCommandRejected",
    "SessionCommandResult",
    "SessionEventBatch",
    "SessionRuntime",
    "StartTurnCommand",
    "SteerTurnCommand",
    "ToolExecutionResult",
    "ToolExecutionFailed",
    "ToolExecutionSucceeded",
    "ToolFailure",
    "ToolOperationCancelled",
    "ToolOperationCompleted",
    "ToolOperationFailed",
    "ToolOperationFinished",
    "HookOperationFinished",
    "ToolOperationStarted",
    "TurnCompleted",
    "TurnContinuationPolicy",
    "TurnContinuationRequested",
    "TurnFailed",
    "TurnInterrupted",
    "TurnRunResult",
    "NeverRequestTurnContinuation",
    "ObservabilityEvent",
    "ObservabilitySink",
    "ObservationContext",
    "UnsupportedHarnessActionError",
    "build_background_process_tool_handlers",
]
