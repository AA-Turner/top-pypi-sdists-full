"""Session workflow output type."""

import enum
import typing
import warnings
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, Field, TypeAdapter

from mistralai.vibe.harness.session_values import EXPERIMENTAL
from mistralai.vibe_agents.session_workflow.session_inbounds import ChannelRefusal


class TerminationReason(enum.StrEnum):
    COMPLETED = "completed"
    TIMED_OUT = "timed_out"
    STOPPED = "stopped"
    FAILED = "failed"


CANONICAL_TERMINATION_REASONS: frozenset[str] = frozenset(r.value for r in TerminationReason)


class SessionLimitCause(enum.StrEnum):
    """Which Session limit ended a stopped Session."""

    LIFETIME_LIMIT = "lifetime_limit"
    IDLE_LIMIT = "idle_limit"


class SandboxCreationFailureCode(enum.StrEnum):
    """The session's sandbox could not be created or borrowed."""

    QUOTA_UNAVAILABLE = "quota_unavailable"
    """No workspace capacity was available for the session. Only older sessions report it."""
    # TODO: fail the Turn, not the Session: only an agent that creates its sandbox at open ends its Session on this;
    # a sandbox created on first use already fails just the call, and a later attempt can succeed.
    SANDBOX_CREATE_FAILED = "sandbox_create_failed"
    """Creating the sandbox failed with no more precise cause."""
    # TODO: fail the Turn, not the Session: only an agent that creates its sandbox at open ends its Session on this;
    # a sandbox created on first use already fails just the call, and a later attempt can succeed.
    SANDBOX_DEPLOYMENT_FAILED = "sandbox_deployment_failed"
    """The sandbox provider reported that the sandbox deployment failed."""
    SANDBOX_CREATE_REFUSED = "sandbox_create_refused"
    """The sandbox provider refused to create the sandbox and said why."""
    SANDBOX_ACCESS_DENIED = "sandbox_access_denied"
    """The session's identity may not create sandboxes."""
    SANDBOX_QUOTA_EXCEEDED = "sandbox_quota_exceeded"
    """The customer's sandbox quota is used up."""
    # TODO: fail the Turn, not the Session: only an agent that creates its sandbox at open ends its Session on this;
    # a sandbox created on first use already fails just the call, and a later attempt can succeed.
    SANDBOX_PROVISIONING_TIMED_OUT = "sandbox_provisioning_timed_out"
    """Preparing the sandbox took longer than its time budget."""
    # TODO: fail the Turn, not the Session: only an agent that creates its sandbox at open ends its Session on this;
    # a sandbox created on first use already fails just the call, and a later attempt can succeed.
    SANDBOX_LOST_DURING_SETUP = "sandbox_lost_during_setup"
    """The provider lost the sandbox while it was being prepared."""
    SANDBOX_BORROW_REFUSED = "sandbox_borrow_refused"
    """A subagent's session could not borrow the sandbox of its root session."""
    SANDBOX_NOT_LENDABLE = "sandbox_not_lendable"
    """The root session cannot lend its sandbox to its subagents."""


class SandboxRuntimeFailureCode(enum.StrEnum):
    """The session's sandbox stopped serving it after the session started."""

    SANDBOX_EXPIRED = "sandbox_expired"
    """The sandbox expired and could not be resumed."""
    SANDBOX_REPLACEMENT_FAILED = "sandbox_replacement_failed"
    """Replacing an earlier sandbox of the session, lost or released while idle, failed with no more precise cause."""
    SANDBOX_LOST = "sandbox_lost"
    """The provider lost the sandbox during the session."""
    # TODO: fail the Turn, not the Session: the sandbox can serve a later Turn again; an unavailable sandbox is
    # re-raised today instead of failing the operation.
    SANDBOX_UNAVAILABLE = "sandbox_unavailable"
    """The sandbox could not run an operation during the session."""
    SANDBOX_HELPER_FAILED = "sandbox_helper_failed"
    """The helper that runs tools in the sandbox did not start, or gave no valid answer. Only older sessions report
    it."""


class WorkspaceSetupFailureCode(enum.StrEnum):
    """A step that prepares a new sandbox for the agent failed."""

    SANDBOX_SETUP_FAILED = "sandbox_setup_failed"
    """Preparing the sandbox failed with no more precise cause."""
    SANDBOX_SETUP_SCRIPT_FAILED = "sandbox_setup_script_failed"
    """The sandbox's setup script exited with an error on every new sandbox."""
    SANDBOX_HOOK_FAILED = "sandbox_hook_failed"
    """A sandbox hook's `on_create` raised an error that gives no failure code."""
    # TODO: fail the Turn, not the Session: only an agent that creates its sandbox at open ends its Session on this;
    # a sandbox created on first use already fails just the call, and a later attempt can succeed.
    SANDBOX_WORKSPACE_SETUP_FAILED = "sandbox_workspace_setup_failed"
    """Preparing the sandbox's workspace failed with no more precise cause."""
    SKILL_PROVISIONING_FAILED = "skill_provisioning_failed"
    """The session's skills could not be written to its sandbox."""


class SandboxProxyFailureCode(enum.StrEnum):
    """The proxy that gives the sandbox its credentials failed."""

    # TODO: fail the Turn, not the Session: only an agent that creates its sandbox at open ends its Session on this;
    # a sandbox created on first use already fails just the call, and a later attempt can succeed.
    SANDBOX_PROXY_SETUP_FAILED = "sandbox_proxy_setup_failed"
    """Setting up the proxy in a new sandbox failed."""
    SANDBOX_PROXY_RENEWAL_FAILED = "sandbox_proxy_renewal_failed"
    """Renewing the proxy's credentials before a command failed. Only older sessions report it."""


class GitProviderFailureCode(enum.StrEnum):
    """The user's git provider could not give the sandbox access to a repository."""

    GITHUB_AUTHORIZATION_TIMED_OUT = "github_authorization_timed_out"
    """The user did not authorize GitHub in time. Only older sessions report it."""
    GITHUB_APP_INSTALLATION_MISSING = "github_app_installation_missing"
    """The GitHub App is not installed on the repository's account."""
    VCS_GIT_SETUP_FAILED = "vcs_git_setup_failed"
    """Configuring git in the sandbox failed."""
    VCS_GIT_PROXY_SETUP_FAILED = "vcs_git_proxy_setup_failed"
    """Giving the sandbox its git credentials failed."""
    VCS_CLONE_FAILED = "vcs_clone_failed"
    """Cloning the session's repository failed."""
    VCS_NOT_CONNECTED = "vcs_not_connected"
    """The user has not connected the git provider."""
    VCS_RECONNECT_REQUIRED = "vcs_reconnect_required"
    """The user's git provider connection expired or was revoked."""
    VCS_GIT_IDENTITY_SETUP_FAILED = "vcs_git_identity_setup_failed"
    """Setting the git author identity in the sandbox failed."""


class WorkspacePersistenceFailureCode(enum.StrEnum):
    """The workspace could not be saved or restored."""

    # Terminal and observable by design: the sandbox is kept alive rather than silently deleting unsaved data.
    WORKSPACE_SAVE_FAILED = "workspace_save_failed"
    """The workspace could not be saved before its sandbox was suspended or deleted."""
    WORKSPACE_RESTORE_FAILED = "workspace_restore_failed"
    """The workspace could not be restored from its saved copy."""


class SessionStartFailureCode(enum.StrEnum):
    """The session's start request or first message cannot run."""

    INITIAL_MESSAGE_TOO_LARGE = "initial_message_too_large"
    """The first message alone is larger than the session accepts."""
    INITIAL_MESSAGE_REJECTED = "initial_message_rejected"
    """The session refused to run its first message."""
    INITIAL_TURN_UNSUPPORTED = "initial_turn_unsupported"
    """The start request gave a first turn to a session whose protocol cannot run it."""
    SESSION_INPUTS_UNRESOLVED = "session_inputs_unresolved"
    """The agent declares a session input that the start request does not give."""
    START_INPUT_INVALID = "start_input_invalid"
    """The start request is not valid, or asks for something this agent cannot run."""
    MODEL_OVERRIDE_UNSUPPORTED = "model_override_unsupported"
    """The start request overrides the model or reasoning effort of an agent that does not accept it."""
    ENVIRONMENT_UNSUPPORTED = "environment_unsupported"
    """The start request sets an environment that this agent's sandbox cannot use."""
    ENVIRONMENT_HOST_BLOCKED = "environment_host_blocked"
    """The start request's environment names a host that the sandbox's network blocks."""
    CHILD_SESSION_UNVERIFIED = "child_session_unverified"
    """The platform did not confirm that it started this subagent's session."""
    CHANNEL_REFUSED = "channel_refused"
    """The controller or the session refused an inbound the start request gave: see ``start_refusal``."""


class CapabilityFailureCode(enum.StrEnum):
    """The agent's tools or connectors cannot be installed."""

    CONNECTOR_NOT_FOUND = "connector_not_found"
    """No connector that the user can see has the configured name."""
    TOOL_NAME_COLLISION = "tool_name_collision"
    """Two tool sources give the model tools with the same name."""
    CAPABILITY_ROUTE_UNBOUND = "capability_route_unbound"
    """A tool has nothing bound to run it."""


class SessionRuntimeFailureCode(enum.StrEnum):
    """The session itself could not go on."""

    TURN_FAILED = "turn_failed"
    """The only turn of a single-turn session failed."""
    JOURNAL_COMMIT_FAILED = "journal_commit_failed"
    """The session could not save its state after a step."""
    SESSION_LIMIT_STOP_FAILED = "session_limit_stop_failed"
    """Stopping the session at its lifetime or idle limit failed."""
    INCOMPATIBLE_CONTINUATION = "incompatible_continuation"
    """The session's saved state is one this version of the agent cannot restore."""
    CALLER_UNAVAILABLE = "caller_unavailable"
    """The platform could not confirm who started the session."""
    EVENT_PUBLISH_FAILED = "event_publish_failed"
    """An event the session needs to start, or to refuse its first message, could not be published."""
    CLEANUP_FAILED = "cleanup_failed"
    """Closing the session's sandbox and state failed after the session ended."""
    SHARED_WORKER_AGENT_INVALID = "shared_worker_agent_invalid"
    """The agent definition in the start request cannot run on the platform's shared workers."""
    SHARED_WORKER_CALLER_MISMATCH = "shared_worker_caller_mismatch"
    """The start request names a caller other than the one who started the session."""
    INTERNAL_ERROR = "internal_error"
    """An internal error that no other code describes."""


# Clients map each code to their own copy: a client that does not know a code yet shows the session's raw reason.
type WorkflowFailureCode = (
    SandboxCreationFailureCode
    | SandboxRuntimeFailureCode
    | WorkspaceSetupFailureCode
    | SandboxProxyFailureCode
    | GitProviderFailureCode
    | WorkspacePersistenceFailureCode
    | SessionStartFailureCode
    | CapabilityFailureCode
    | SessionRuntimeFailureCode
)
"""Why a session failed. Each kind is an enum of its own, and no two members share a wire value."""

type AgentFailureCode = WorkspaceSetupFailureCode | GitProviderFailureCode | WorkspacePersistenceFailureCode
"""The failure codes an agent can name itself. The SDK reports the other kinds from what failed."""


# Retired wire values that stored Temporal completion events may still carry,
# mapped to the closest current code so they keep deserializing: the github_*
# prefixes written before 1.1.0 map to their vcs_* codes, and the removed
# teleported diff apply codes map to sandbox_setup_failed.
_LEGACY_FAILURE_CODE_WIRE_MAP: dict[str, str] = {
    "github_clone_failed": "vcs_clone_failed",
    "github_git_setup_failed": "vcs_git_setup_failed",
    "github_git_proxy_setup_failed": "vcs_git_proxy_setup_failed",
    "github_diff_apply_failed": "sandbox_setup_failed",
    "vcs_diff_apply_failed": "sandbox_setup_failed",
    # The App installation is now verified once (no poll loop), so the former
    # *_TIMED_OUT wire value is remapped to the missing-installation code so stored
    # Temporal payloads continue to deserialize to the closest current semantics.
    "github_app_installation_timed_out": "github_app_installation_missing",
}

_FAILURE_CODE: TypeAdapter[WorkflowFailureCode] = TypeAdapter(WorkflowFailureCode)


def parse_session_workflow_failure_code(value: str) -> WorkflowFailureCode:
    """The failure code a wire value names, a retired value included. Raises `ValidationError` for another value."""

    return _FAILURE_CODE.validate_python(_LEGACY_FAILURE_CODE_WIRE_MAP.get(value, value))


def _parse_wire_failure_code(value: object) -> object:
    # A member, from Python, is already a code; a wire string goes through the one legacy migration.
    return parse_session_workflow_failure_code(value) if isinstance(value, str) else value


class SessionWorkflowOutput(BaseModel):
    final_message: str | None = None
    public_final_message: str | None = None
    failure_code: Annotated[WorkflowFailureCode, BeforeValidator(_parse_wire_failure_code)] | None = None
    actions_summary: str | None = None
    termination_reason: TerminationReason | None = None
    # Set on a stopped Session that a Session limit ended, rather than a stop command. A plain
    # string, so a control plane reads a cause that a newer worker adds.
    end_cause: str | None = None
    # Set on a Session whose start failed with ``channel_refused``: which inbound of the start request was
    # refused, and why. Left out when None, so every other output keeps its payload.
    start_refusal: ChannelRefusal | None = Field(
        default=None, exclude_if=lambda value: value is None, json_schema_extra=EXPERIMENTAL
    )


class _DeprecatedFailureCode(enum.StrEnum):
    @classmethod
    def _missing_(cls, value: object) -> "_DeprecatedFailureCode | None":
        # A retired wire value, such as `github_clone_failed`, still names its current member.
        current = _LEGACY_FAILURE_CODE_WIRE_MAP.get(value) if isinstance(value, str) else None
        return None if current is None else cls(current)


# The flat enum that `failure_code` used to be, derived from the kinds so that a new kind joins it.
# mypy reads this functional-API call as a member lookup, and cannot type members built at runtime anyway.
_SESSION_WORKFLOW_FAILURE_CODE = _DeprecatedFailureCode(  # type: ignore[call-arg]
    "SessionWorkflowFailureCode",
    {
        **{code.name: code.value for kind in typing.get_args(WorkflowFailureCode.__value__) for code in kind},
        "GITHUB_GIT_SETUP_FAILED": GitProviderFailureCode.VCS_GIT_SETUP_FAILED.value,
        "GITHUB_GIT_PROXY_SETUP_FAILED": GitProviderFailureCode.VCS_GIT_PROXY_SETUP_FAILED.value,
        "GITHUB_CLONE_FAILED": GitProviderFailureCode.VCS_CLONE_FAILED.value,
    },
    module=__name__,
)


_SESSION_WORKFLOW_FAILURE_CODE_DEPRECATION = (
    "SessionWorkflowFailureCode is deprecated: use WorkflowFailureCode, its kind enums and "
    "parse_session_workflow_failure_code"
)


def __getattr__(name: str) -> object:
    if name == "SessionWorkflowFailureCode":
        warnings.warn(_SESSION_WORKFLOW_FAILURE_CODE_DEPRECATION, DeprecationWarning, stacklevel=2)
        return _SESSION_WORKFLOW_FAILURE_CODE
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "CANONICAL_TERMINATION_REASONS",
    "AgentFailureCode",
    "CapabilityFailureCode",
    "GitProviderFailureCode",
    "SandboxCreationFailureCode",
    "SandboxProxyFailureCode",
    "SandboxRuntimeFailureCode",
    "SessionLimitCause",
    "SessionRuntimeFailureCode",
    "SessionStartFailureCode",
    "SessionWorkflowOutput",
    "TerminationReason",
    "WorkflowFailureCode",
    "WorkspacePersistenceFailureCode",
    "WorkspaceSetupFailureCode",
    "parse_session_workflow_failure_code",
]
