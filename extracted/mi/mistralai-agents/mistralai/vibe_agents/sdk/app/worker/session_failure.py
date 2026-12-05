"""Why a Session failed, read from the error that ended it: its failure code and its final message.

A client shows its own text for each code, so each code names one cause. The code comes from the first of,
across the error's chain (each link's ``__cause__``, else the error it was raised while handling: the chain
``session_binding`` reads to decide that the Session ends): the agent's own code, then the code of a cause this
module knows, then the code of the SDK's own wrapper, then the activity that failed, then the sandbox provisioning
stage that failed.
A failure to close a Session that had already ended is the exception: it reports ``cleanup_failed``.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import assert_never

from temporalio.exceptions import ActivityError, ApplicationError

from mistralai.vibe.harness.runtime.capabilities import MistralConnectorNotFoundError
from mistralai.vibe.harness.runtime.errors import (
    HarnessCompletionFailedError,
    RuntimeCommitError,
    ToolNameCollisionError,
    UnboundCapabilityRouteError,
    exception_chain,
)
from mistralai.vibe.harness.runtime.hosts.workflows.session_events import (
    SESSION_EVENT_LIFECYCLE_ACTIVITY_NAME,
    SESSION_EVENT_LIFECYCLES_ACTIVITY_NAME,
)
from mistralai.vibe.harness.runtime.sandbox import (
    SandboxHelperError,
    SandboxProvisioningError,
    SandboxSetupScriptFailedError,
    WorkflowSandboxLostError,
    WorkflowSandboxUnavailableError,
)
from mistralai.vibe_agents.sdk.app.worker import session_caller, shared_worker_caller
from mistralai.vibe_agents.sdk.app.worker.continuation import INCOMPATIBLE_CONTINUATION_ERROR_TYPE
from mistralai.vibe_agents.sdk.assembly.skill_files import SkillProvisioningError
from mistralai.vibe_agents.sdk.authoring.errors import CodedSessionFailureError, SandboxPreparationFailedError
from mistralai.vibe_agents.sdk.sandbox import refusal
from mistralai.vibe_agents.sdk.sandbox.bootstrap import SandboxBootstrapError
from mistralai.vibe_agents.sdk.sandbox.managed import SANDBOX_BORROW_REFUSED_ERROR_TYPE
from mistralai.vibe_agents.sdk.sandbox.proxy_lifecycle import SandboxProxyInitialSetupError, SandboxProxyRenewalError
from mistralai.vibe_agents.session_workflow.outputs import (
    CapabilityFailureCode,
    SandboxCreationFailureCode,
    SandboxProxyFailureCode,
    SandboxRuntimeFailureCode,
    SessionRuntimeFailureCode,
    WorkflowFailureCode,
    WorkspaceSetupFailureCode,
)

ROOT_SANDBOX_NOT_LENDABLE_ERROR_TYPE = "RootSandboxNotLendable"
INVALID_SHARED_WORKER_AGENT_ERROR_TYPE = "InvalidSharedWorkerAgent"

# Checked in order: a subclass added here goes before its base.
_ERROR_CODES: tuple[tuple[type[BaseException], WorkflowFailureCode], ...] = (
    (SandboxProxyInitialSetupError, SandboxProxyFailureCode.SANDBOX_PROXY_SETUP_FAILED),
    (SandboxProxyRenewalError, SandboxProxyFailureCode.SANDBOX_PROXY_RENEWAL_FAILED),
    # Raised in Workflow code only by a Sandbox Proxy setup that predates the proxy lifecycle.
    (SandboxBootstrapError, SandboxProxyFailureCode.SANDBOX_PROXY_SETUP_FAILED),
    (MistralConnectorNotFoundError, CapabilityFailureCode.CONNECTOR_NOT_FOUND),
    (ToolNameCollisionError, CapabilityFailureCode.TOOL_NAME_COLLISION),
    (UnboundCapabilityRouteError, CapabilityFailureCode.CAPABILITY_ROUTE_UNBOUND),
    (RuntimeCommitError, SessionRuntimeFailureCode.JOURNAL_COMMIT_FAILED),
    (HarnessCompletionFailedError, SessionRuntimeFailureCode.TURN_FAILED),
    (SandboxHelperError, SandboxRuntimeFailureCode.SANDBOX_HELPER_FAILED),
)

# By the `type` of an `ApplicationError`: an activity's error reaches Workflow code as one, named after its class.
_APPLICATION_ERROR_CODES: Mapping[str, WorkflowFailureCode] = {
    refusal.MISTRAL_SANDBOX_ACCESS_DENIED_ERROR_TYPE: SandboxCreationFailureCode.SANDBOX_ACCESS_DENIED,
    refusal.MISTRAL_SANDBOX_QUOTA_EXCEEDED_ERROR_TYPE: SandboxCreationFailureCode.SANDBOX_QUOTA_EXCEEDED,
    refusal.KOYEB_SANDBOX_DEPLOYMENT_FAILED_ERROR_TYPE: SandboxCreationFailureCode.SANDBOX_DEPLOYMENT_FAILED,
    refusal.SANDBOX_CREATE_REFUSED_ERROR_TYPE: SandboxCreationFailureCode.SANDBOX_CREATE_REFUSED,
    SandboxSetupScriptFailedError.__name__: WorkspaceSetupFailureCode.SANDBOX_SETUP_SCRIPT_FAILED,
    SkillProvisioningError.__name__: WorkspaceSetupFailureCode.SKILL_PROVISIONING_FAILED,
    SANDBOX_BORROW_REFUSED_ERROR_TYPE: SandboxCreationFailureCode.SANDBOX_BORROW_REFUSED,
    ROOT_SANDBOX_NOT_LENDABLE_ERROR_TYPE: SandboxCreationFailureCode.SANDBOX_NOT_LENDABLE,
    session_caller.SESSION_CALLER_UNAVAILABLE_ERROR_TYPE: SessionRuntimeFailureCode.CALLER_UNAVAILABLE,
    shared_worker_caller.CALLER_UNKNOWN_ERROR_TYPE: SessionRuntimeFailureCode.CALLER_UNAVAILABLE,
    shared_worker_caller.CALLER_MISMATCH_ERROR_TYPE: SessionRuntimeFailureCode.SHARED_WORKER_CALLER_MISMATCH,
    INVALID_SHARED_WORKER_AGENT_ERROR_TYPE: SessionRuntimeFailureCode.SHARED_WORKER_AGENT_INVALID,
    INCOMPATIBLE_CONTINUATION_ERROR_TYPE: SessionRuntimeFailureCode.INCOMPATIBLE_CONTINUATION,
}

# By the activity that failed, read only after the chain: the activity's own error names its cause more precisely.
_ACTIVITY_CODES: Mapping[str, WorkflowFailureCode] = {
    session_caller.resolve_session_caller.__name__: SessionRuntimeFailureCode.CALLER_UNAVAILABLE,
    shared_worker_caller.read_session_caller.__name__: SessionRuntimeFailureCode.CALLER_UNAVAILABLE,
    SESSION_EVENT_LIFECYCLE_ACTIVITY_NAME: SessionRuntimeFailureCode.EVENT_PUBLISH_FAILED,
    SESSION_EVENT_LIFECYCLES_ACTIVITY_NAME: SessionRuntimeFailureCode.EVENT_PUBLISH_FAILED,
}


class SessionCleanupFailedError(CodedSessionFailureError):
    """Closing a Session that ended without an error failed."""

    def __init__(self, message: str) -> None:
        super().__init__(message, code=SessionRuntimeFailureCode.CLEANUP_FAILED)


@dataclass(frozen=True, slots=True)
class SessionFailure:
    """What a failed Session reports: the code a client reads, and the message it carries."""

    code: WorkflowFailureCode
    final_message: str | None


def classify_session_failure(error: BaseException) -> SessionFailure:
    """The failure of a Session that ended on `error`."""

    return SessionFailure(code=_failure_code(error), final_message=_message(error))


def _failure_code(error: BaseException) -> WorkflowFailureCode:
    # The Session had ended: what failed under the close is not why it failed.
    if isinstance(error, SessionCleanupFailedError):
        return error.code
    chain = tuple(exception_chain(error))
    # The agent knows its own failure best, so its innermost code wins over every other.
    if agent_codes := [cause.code for cause in chain if isinstance(cause, SandboxPreparationFailedError)]:
        return agent_codes[-1]
    provisioning = next((cause for cause in chain if isinstance(cause, SandboxProvisioningError)), None)
    for cause in chain:
        if (code := _cause_code(cause, provisioning)) is not None:
            return code
    # The SDK's own wrappers, and the activity that failed, say less than the causes under them.
    if sdk_codes := [cause.code for cause in chain if isinstance(cause, CodedSessionFailureError)]:
        return sdk_codes[-1]
    for cause in chain:
        if isinstance(cause, ActivityError) and (code := _ACTIVITY_CODES.get(cause.activity_type or "")):
            return code
    if provisioning is None:
        return SessionRuntimeFailureCode.INTERNAL_ERROR
    return _provisioning_code(provisioning)


def _cause_code(cause: BaseException, provisioning: SandboxProvisioningError | None) -> WorkflowFailureCode | None:
    if _is_error(cause, WorkflowSandboxLostError):
        return (
            SandboxRuntimeFailureCode.SANDBOX_LOST
            if provisioning is None
            else SandboxCreationFailureCode.SANDBOX_LOST_DURING_SETUP
        )
    if _is_error(cause, WorkflowSandboxUnavailableError):
        return (
            SandboxRuntimeFailureCode.SANDBOX_UNAVAILABLE if provisioning is None else _provisioning_code(provisioning)
        )
    if isinstance(cause, ApplicationError):
        return _APPLICATION_ERROR_CODES.get(cause.type or "")
    return next((code for error_type, code in _ERROR_CODES if isinstance(cause, error_type)), None)


def _is_error(cause: BaseException, error_type: type[BaseException]) -> bool:
    """Whether `cause` is an `error_type`, raised in Workflow code or by an activity."""

    return isinstance(cause, error_type) or (isinstance(cause, ApplicationError) and cause.type == error_type.__name__)


def _provisioning_code(provisioning: SandboxProvisioningError) -> WorkflowFailureCode:
    """The code of a sandbox provisioning that failed with no more precise cause."""

    stage = provisioning.stage
    if provisioning.replacing and stage != "timeout":
        return SandboxRuntimeFailureCode.SANDBOX_REPLACEMENT_FAILED
    match stage:
        case "create":
            return SandboxCreationFailureCode.SANDBOX_CREATE_FAILED
        case "proxy":
            return SandboxProxyFailureCode.SANDBOX_PROXY_SETUP_FAILED
        case "setup":
            return WorkspaceSetupFailureCode.SANDBOX_SETUP_FAILED
        case "hooks":
            return WorkspaceSetupFailureCode.SANDBOX_HOOK_FAILED
        case "workspace":
            return WorkspaceSetupFailureCode.SANDBOX_WORKSPACE_SETUP_FAILED
        case "skills":
            return WorkspaceSetupFailureCode.SKILL_PROVISIONING_FAILED
        case "timeout":
            return SandboxCreationFailureCode.SANDBOX_PROVISIONING_TIMED_OUT
        case _:
            assert_never(stage)


def _message(error: BaseException) -> str | None:
    if isinstance(error, HarnessCompletionFailedError):
        return error.error.message or None
    # A refused create or a failed setup script says what to fix, where Temporal would give only
    # "Activity task failed". It is read across the chain the code comes from.
    for link in exception_chain(error):
        if reason := refusal.sandbox_create_refusal(link) or refusal.sandbox_setup_failure(link):
            return reason
    return str(error) or None


__all__ = [
    "INVALID_SHARED_WORKER_AGENT_ERROR_TYPE",
    "ROOT_SANDBOX_NOT_LENDABLE_ERROR_TYPE",
    "SessionCleanupFailedError",
    "SessionFailure",
    "classify_session_failure",
]
