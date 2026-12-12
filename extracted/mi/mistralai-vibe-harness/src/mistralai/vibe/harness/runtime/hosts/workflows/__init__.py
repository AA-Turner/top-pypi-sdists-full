"""Mistral Workflows persistence, scheduling, activities, sandbox, and replay.

Importing this package also sets the Runtime's replay and Workflow code probes, so log calls
made while Workflow code replays its history are dropped in this process, and log calls made in
Workflow code name their error without formatting a traceback.
"""

try:
    import mistralai.workflows  # noqa: F401
    import temporalio  # noqa: F401
except ModuleNotFoundError as error:
    # The error names the extra's package, not the submodule that the import reached first.
    missing = next(
        (
            extra
            for extra in ("mistralai.workflows", "temporalio")
            if f"{error.name}.".startswith(f"{extra}.")
        ),
        None,
    )
    if missing is None:
        raise
    raise ModuleNotFoundError(
        "Workflow hosting needs the workflows extra (Python 3.14 or earlier): "
        "pip install 'mistralai-vibe-harness[workflows]'",
        name=missing,
    ) from error

import temporalio.workflow

from ...logging import _set_workflow_code_probe, set_replay_probe
from ...session.continuation import SessionContinuation
from .action_executor import WorkflowActionExecutor
from .active_turn import (
    WorkflowActiveTurnCommandBindings,
    WorkflowActiveTurnCommandSource,
)
from .callbacks import (
    WorkflowCallbackTerminalReason,
    WorkflowCapabilityCallbackEventPort,
    WorkflowCapabilityCallbackPort,
    WorkflowCapabilityCallbackSignalPort,
)
from .capabilities import (
    InProcessWorkflowActivityInvoker,
    WorkflowActivityCallableAdapter,
    WorkflowActivityInvoker,
    WorkflowActivityScheduler,
    WorkflowCapabilityActivityInvoker,
    WorkflowToolResultActivityInvoker,
)
from .catalogue import (
    CATALOGUE_ACTIVITY_NAME,
    WorkflowCatalogueActivityRequest,
    WorkflowCatalogueActivityResult,
    completion_catalogue,
    read_completion_catalogue,
)
from .completion import (
    COMPLETION_ACTIVITY_NAME,
    WorkflowCompletionActivityRequest,
    WorkflowCompletionActivityResult,
    add_workflow_activity_sink,
    model_completion,
    sharing_model_http,
)
from .completion_history import (
    CompletionHistoryMode,
    CompletionHistoryModeSource,
    CompletionHistoryPayloadTooLargeError,
    CompletionHistoryReadResult,
    CompletionHistoryStore,
    CompletionHistoryUnavailableError,
    set_completion_history_mode_source,
    set_completion_history_store,
)
from .completion_history_in_memory import InMemoryCompletionHistoryStore
from .conditions import (
    PollingWorkflowConditionWaiter,
    TemporalWorkflowConditionWaiter,
    WorkflowConditionWaiter,
)
from .content import (
    MAX_TOTAL_IMAGE_BYTES,
    VIBE_CODE_UPLOAD_ROOT,
    WorkflowAttachmentReference,
    materialize_marked_content,
    requires_workflow_attachment_resolution,
    resolve_workflow_attachment_content,
    resource_link_content,
)
from .dynamic_router import (
    DYNAMIC_CAPABILITY_ACTIVITY_NAME,
    DYNAMIC_CAPABILITY_ACTIVITY_TIMEOUT,
    DynamicCapabilityActivityCallable,
    create_dynamic_capability_activity,
    execute_dynamic_capability,
)
from .harness_definition import (
    WorkflowCapabilityDefinition,
    WorkflowConnectorDefinition,
    WorkflowHarnessDefinition,
    WorkflowHookPoint,
)
from .hosted_session import (
    ContinuationState,
    WorkflowHostedSession,
    WorkflowSessionHostBuilder,
)
from .runtime import WorkflowDeterminismSource, WorkflowSessionJournal
from .sandbox_activities import STICKY_SANDBOX_PICKUP_TIMEOUT
from .sandbox_driver_activities import WORKFLOW_SANDBOX_EXECUTION, WorkflowSandboxExecution
from .session import (
    WorkflowCatalogueLookup,
    WorkflowSessionHost,
    WorkflowTurnExecutionError,
    WorkflowTurnResult,
    workflow_is_replaying,
)
from .session_events import (
    SESSION_EVENT_LIFECYCLE_ACTIVITY_NAME,
    SESSION_EVENT_LIFECYCLES_ACTIVITY_NAME,
    WORKFLOW_SESSION_EVENT_TASK_TYPE,
    WorkflowCompletionEventTarget,
    WorkflowSessionEventPublisher,
    WorkflowTaskLifecycleEmitter,
    WorkflowTaskProjection,
    WorkflowToolResultTarget,
    emit_workflow_task_lifecycle_activity,
    emit_workflow_task_lifecycles_activity,
)
from .session_v1_events import (
    EncryptedSessionV1HarnessEventPublisher,
    SessionV1HarnessEventPublisher,
)


def _workflow_code_runs() -> bool:
    # Reads `in_workflow` at each call, as the replay probe does, so a test that fakes it is seen.
    return temporalio.workflow.in_workflow()


# The one link between the Runtime's loggers and Temporal: once this host is imported, a log call
# made while Workflow code replays its history is dropped, and one made in Workflow code names its
# error without formatting a traceback. Other hosts keep the default probes.
set_replay_probe(workflow_is_replaying)
_set_workflow_code_probe(_workflow_code_runs)

__all__ = [
    "CATALOGUE_ACTIVITY_NAME",
    "COMPLETION_ACTIVITY_NAME",
    "CompletionHistoryMode",
    "CompletionHistoryModeSource",
    "CompletionHistoryPayloadTooLargeError",
    "CompletionHistoryReadResult",
    "CompletionHistoryStore",
    "CompletionHistoryUnavailableError",
    "InMemoryCompletionHistoryStore",
    "DYNAMIC_CAPABILITY_ACTIVITY_NAME",
    "DYNAMIC_CAPABILITY_ACTIVITY_TIMEOUT",
    "DynamicCapabilityActivityCallable",
    "MAX_TOTAL_IMAGE_BYTES",
    "STICKY_SANDBOX_PICKUP_TIMEOUT",
    "SessionContinuation",
    "WORKFLOW_SANDBOX_EXECUTION",
    "WorkflowSandboxExecution",
    "WorkflowActionExecutor",
    "WorkflowActiveTurnCommandBindings",
    "WorkflowActiveTurnCommandSource",
    "WorkflowActivityCallableAdapter",
    "WorkflowActivityInvoker",
    "WorkflowActivityScheduler",
    "WorkflowCapabilityActivityInvoker",
    "WorkflowCapabilityDefinition",
    "WorkflowConditionWaiter",
    "WorkflowCapabilityCallbackEventPort",
    "WorkflowCapabilityCallbackPort",
    "WorkflowCapabilityCallbackSignalPort",
    "WorkflowCallbackTerminalReason",
    "WorkflowCatalogueActivityRequest",
    "WorkflowCatalogueActivityResult",
    "WorkflowCatalogueLookup",
    "WorkflowCompletionActivityRequest",
    "WorkflowCompletionActivityResult",
    "WorkflowCompletionEventTarget",
    "WorkflowConnectorDefinition",
    "WorkflowDeterminismSource",
    "WorkflowHarnessDefinition",
    "WorkflowHostedSession",
    "ContinuationState",
    "WorkflowHookPoint",
    "WorkflowSessionJournal",
    "WorkflowSessionEventPublisher",
    "EncryptedSessionV1HarnessEventPublisher",
    "SessionV1HarnessEventPublisher",
    "WorkflowSessionHost",
    "WorkflowSessionHostBuilder",
    "WorkflowTurnExecutionError",
    "WorkflowTurnResult",
    "WorkflowTaskLifecycleEmitter",
    "WorkflowTaskProjection",
    "WorkflowToolResultActivityInvoker",
    "WorkflowToolResultTarget",
    "SESSION_EVENT_LIFECYCLE_ACTIVITY_NAME",
    "SESSION_EVENT_LIFECYCLES_ACTIVITY_NAME",
    "WORKFLOW_SESSION_EVENT_TASK_TYPE",
    "VIBE_CODE_UPLOAD_ROOT",
    "create_dynamic_capability_activity",
    "execute_dynamic_capability",
    "emit_workflow_task_lifecycle_activity",
    "emit_workflow_task_lifecycles_activity",
    "materialize_marked_content",
    "completion_catalogue",
    "read_completion_catalogue",
    "model_completion",
    "requires_workflow_attachment_resolution",
    "add_workflow_activity_sink",
    "sharing_model_http",
    "set_completion_history_mode_source",
    "set_completion_history_store",
    "resolve_workflow_attachment_content",
    "resource_link_content",
    "workflow_is_replaying",
    "WorkflowAttachmentReference",
    "InProcessWorkflowActivityInvoker",
    "PollingWorkflowConditionWaiter",
    "TemporalWorkflowConditionWaiter",
]
