"""What a Session Workflow takes from its start input, and how it refuses one.

Anyone allowed to start the Workflow writes the whole start input. Reading it is one step that either
returns what the Session runs with or refuses the input. A refusal answers its caller with an error
id only; the reason stays in the worker's log under that id, and only as fixed text or structure,
never as values the caller wrote.
"""

from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import cast
from uuid import UUID, uuid4

import temporalio.workflow
from pydantic import BaseModel, ValidationError

from mistralai.vibe.harness.runtime.agents.control_plane import SessionControlPlaneError
from mistralai.vibe.harness.runtime.agents.models import ChildLineage, StartSessionRequest
from mistralai.vibe.harness.runtime.agents.policy import SubagentPolicy
from mistralai.vibe.harness.runtime.hosts.workflows import WorkflowHarnessDefinition
from mistralai.vibe.harness.runtime.logging import get_logger
from mistralai.vibe.harness.runtime.model import validate_saved_state
from mistralai.vibe_agents import session_workflow as wire
from mistralai.vibe_agents.sdk.app.worker import child_definition, continuation
from mistralai.vibe_agents.sdk.app.worker import control_plane as worker_control_plane
from mistralai.vibe_agents.sdk.assembly import assemble, sandbox_skills
from mistralai.vibe_agents.sdk.authoring import contracts
from mistralai.vibe_agents.sdk.authoring.errors import CodedSessionFailureError, UnsupportedAgentFeatureError

logger = get_logger(__name__)

# The only customization a completion can refuse is a model or reasoning effort override; its own
# reason names the worker's completion provider, so the caller reads this one instead.
_UNSUPPORTED_OVERRIDE = "This agent does not support a model or reasoning_effort override for its completion provider"


class StartInputRefusal(ValueError):
    """A start input the worker refuses, with a fixed reason that never quotes the input."""

    def __init__(self, message: str, *, code: wire.SessionStartFailureCode) -> None:
        super().__init__(message)
        self.code = code


class StartInputRejectedError(CodedSessionFailureError):
    """The answer to a refused start input: an id, whose reason is in the worker's log.

    A refusal the caller can act on adds a fixed reason, written by the worker, never quoting the input
    or naming the worker's configuration.
    """

    def __init__(self, error_id: UUID, *, code: wire.SessionStartFailureCode, reason: str | None = None) -> None:
        message = f"This Session's start input was rejected (error id {error_id})"
        super().__init__(f"{message}: {reason}" if reason else message, code=code)
        self.error_id = error_id


@dataclass(frozen=True, slots=True)
class StartInput:
    """What a Session runs with, once its start input is accepted."""

    definition: WorkflowHarnessDefinition
    child_session: StartSessionRequest | None
    subagent_policy: SubagentPolicy | None
    lineage: ChildLineage
    session_v1: bool


def read_start_input(
    params: wire.SessionWorkflowStartInput,
    definition: WorkflowHarnessDefinition,
    *,
    static_subagent_policy: SubagentPolicy | None,
    bound: bool,
    skill_files: sandbox_skills.SandboxSkillFiles | None = None,
    files_root: child_definition.FilesRoot | None,
    workspace: str | None,
) -> StartInput:
    """Accept the start input against this worker's own `definition`, or raise `StartInputRejectedError`.

    `bound` says whether the Workflow has a Session-control-plane binding, which only a Workflow that
    serves subagents has. `files_root` and `workspace` describe the sandbox a child borrows, as
    `child_definition.verified_child_definition` reads them.
    """

    try:
        return _read(
            params,
            definition,
            static_subagent_policy=static_subagent_policy,
            bound=bound,
            skill_files=skill_files,
            files_root=files_root,
            workspace=workspace,
        )
    except (ValueError, SessionControlPlaneError) as error:
        # Pydantic's ValidationError is a ValueError, and so is the UnsupportedAgentFeatureError of a
        # customization the agent's completion cannot take.
        raise reject_start_input(params, error) from error


def _read(
    params: wire.SessionWorkflowStartInput,
    definition: WorkflowHarnessDefinition,
    *,
    static_subagent_policy: SubagentPolicy | None,
    bound: bool,
    skill_files: sandbox_skills.SandboxSkillFiles | None = None,
    files_root: child_definition.FilesRoot | None,
    workspace: str | None,
) -> StartInput:
    sealed = (params.encrypted_session_inputs, params.encrypted_additional_instructions)
    if any(value is not None for value in sealed):
        # `open_start_input` opens them for an encrypted Session: anywhere else they would run unread.
        raise StartInputRefusal(
            "Sealed start values need an encrypted Session", code=wire.SessionStartFailureCode.START_INPUT_INVALID
        )
    child_session = read_child_session(params.child_session) if params.child_session is not None else None
    subagent_policy = session_subagent_policy(params, static_subagent_policy, bound=bound)
    if child_session is not None:
        if subagent_policy is None or not bound:
            raise StartInputRefusal(
                "Child Session requires the configured Session-control-plane binding",
                code=wire.SessionStartFailureCode.START_INPUT_INVALID,
            )
        definition = child_definition.verified_child_definition(
            definition, child_session, skill_files, files_root=files_root, workspace=workspace
        )
    lineage = (
        # Set: the check above refuses a child request without a lineage.
        cast(ChildLineage, child_session.lineage)
        if child_session is not None
        else ChildLineage(root_customization=params.agent.model_dump(mode="json") if params.agent is not None else None)
    )
    session_v1 = is_session_v1(params)
    if not session_v1 and (subagent_policy is not None or child_session is not None):
        # Legacy Task Protocol history has no shape for agent context messages.
        raise StartInputRefusal(
            "Subagents run only on Session v1; a legacy-protocol Session cannot run them",
            code=wire.SessionStartFailureCode.START_INPUT_INVALID,
        )

    customization = params.agent

    if child_session is not None and customization is not None and customization.environment is not None:
        # Environment comes from the root lineage, before child restrictions are applied.
        customization = wire.SessionAgentCustomization.model_validate(customization.model_dump(exclude={"environment"}))

    return StartInput(
        definition=with_session_agent_customization(definition, customization),
        child_session=child_session,
        subagent_policy=subagent_policy,
        lineage=lineage,
        session_v1=session_v1,
    )


def reject_start_input(
    params: wire.SessionWorkflowStartInput, error: ValueError | SessionControlPlaneError
) -> StartInputRejectedError:
    """The answer to a start input refused with `error`, logged under a new id without the input's values."""

    error_id = temporalio.workflow.uuid4() if temporalio.workflow.in_workflow() else uuid4()
    # A start input can hold Session inputs, and an error message, even a validation message, can
    # quote what its caller wrote.
    detail: dict[str, object] = {}
    if isinstance(error, StartInputRefusal | child_definition.ChildDefinitionRefusal):
        detail["error_message"] = str(error)
    elif isinstance(error, ValidationError):
        detail["errors"] = [{"loc": entry["loc"], "type": entry["type"]} for entry in error.errors()]
    elif isinstance(error, SessionControlPlaneError):
        detail["error_code"] = error.code
    elif isinstance(error, UnsupportedAgentFeatureError):
        detail["error_feature"] = error.feature
    logger.warning(
        "session_start_input_rejected",
        session_id=str(params.session_id),
        error_id=str(error_id),
        error_type=type(error).__name__,
        **detail,
    )
    if isinstance(error, UnsupportedAgentFeatureError):
        return StartInputRejectedError(
            error_id, code=wire.SessionStartFailureCode.MODEL_OVERRIDE_UNSUPPORTED, reason=_UNSUPPORTED_OVERRIDE
        )
    code = error.code if isinstance(error, StartInputRefusal) else wire.SessionStartFailureCode.START_INPUT_INVALID
    return StartInputRejectedError(error_id, code=code)


_UNANSWERED = "The Agents API could not be asked whether it started this child Session"
_CHILD_REFUSALS: Mapping[worker_control_plane.ChildVerificationOutcome, str] = {
    "no_row": "Child Session was not started by the Agents API",
    "mismatch": "Child Session start input does not match the Session the Agents API started",
    "unsupported": "The Agents API cannot verify child Sessions: deploy it before workers on this SDK run subagents",
    "refused": "The Agents API refused to verify this child Session",
}


async def verify_child_session(
    params: wire.SessionWorkflowStartInput,
    child: StartSessionRequest,
    control_plane: worker_control_plane.ActivitySessionControlPlane,
) -> None:
    """Run a child only once the Agents API says it started it, at the place its start input claims.

    The start input, which anyone allowed to start the Workflow writes, names the child's root, parent
    and path; the sandbox it borrows is bound to that root. The Agents API recorded every child it
    started, keyed by its Workflow id, which the caller of a direct start cannot borrow from a running
    Session. Any answer but yes refuses the child, and an Agents API that cannot answer is no yes.
    """

    workflow_id = (
        temporalio.workflow.info().workflow_id if temporalio.workflow.in_workflow() else str(params.session_id)
    )
    if workflow_id != str(params.session_id) or workflow_id != str(child.session_id):
        reason = "Child Session does not run under its own Session id"
    else:
        try:
            verification = await control_plane.verify_child_session(
                wire.VerifyChildSessionRequest(
                    session_id=child.session_id,
                    root_session_id=child.root_session_id,
                    parent_session_id=child.parent_session_id,
                    agent_path=child.agent_path,
                )
            )
        except Exception as error:
            # The Activity has already retried; a cancellation still stops the Session.
            if temporalio.exceptions.is_cancelled_exception(error):
                raise
            raise reject_start_input(
                params, StartInputRefusal(_UNANSWERED, code=wire.SessionStartFailureCode.CHILD_SESSION_UNVERIFIED)
            ) from error
        if verification.outcome == "ok":
            return
        reason = _CHILD_REFUSALS[verification.outcome]
    raise reject_start_input(
        params, StartInputRefusal(reason, code=wire.SessionStartFailureCode.CHILD_SESSION_UNVERIFIED)
    )


def read_root_customization(params: wire.SessionWorkflowStartInput) -> wire.SessionAgentCustomization | None:
    """The customization of the Session tree's root: this Session's own, or the one its lineage carries.

    Raises `StartInputRejectedError` for a child request or a customization that does not validate.
    """

    if params.child_session is None:
        return params.agent
    try:
        lineage = read_child_session(params.child_session).lineage
        if lineage is None or lineage.root_customization is None:
            return None
        return wire.SessionAgentCustomization.model_validate(lineage.root_customization)
    except ValidationError as error:
        raise reject_start_input(params, error) from error


def read_child_session(child_session: object) -> StartSessionRequest:
    """A child Session's start request: a caller's read strictly, a continuation's as saved state."""

    return read_child_start(StartSessionRequest, child_session)


def read_child_start[ModelT: BaseModel](model: type[ModelT], child_session: object) -> ModelT:
    """``child_session`` as ``model``: a caller's read strictly, a continuation's as saved state.

    A Continue-As-New carries the request its previous run wrote, and that run may be an older build
    (Harness ADR 0050), so a field this build no longer has is ignored there.
    """

    if continuation.is_genuine_continuation():
        return validate_saved_state(model, child_session)
    return model.model_validate(child_session)


def is_session_v1(params: wire.SessionWorkflowStartInput) -> bool:
    # Fixed at creation and carried across continue-as-new, so the shape never changes mid-session.
    return params.session_protocol == "session_v1"


def with_session_agent_customization(
    definition: WorkflowHarnessDefinition,
    customization: wire.SessionAgentCustomization | None,
) -> WorkflowHarnessDefinition:
    if customization is None:
        return definition
    return definition.model_copy(
        update={"agent_config": assemble.with_session_agent_customization(definition.agent_config, customization)}
    )


def credential_connector_names(
    root: WorkflowHarnessDefinition, sandbox: contracts.Sandbox, lineage: ChildLineage
) -> tuple[str, ...]:
    """The credential connectors this Session may sign in to, derived from this worker's own agent.

    `root` is the worker's root definition and `sandbox` its authored Sandbox; the root's
    ``agent.environment`` and each layer of `lineage` apply in turn, never the start request's definition.
    """

    customization = (
        wire.SessionAgentCustomization.model_validate(lineage.root_customization)
        if lineage.root_customization is not None
        else None
    )
    return child_definition.lineage_credential_connector_names(
        root, lineage, assemble.root_credential_connector_names(sandbox, customization)
    )


def session_subagent_policy(
    params: wire.SessionWorkflowStartInput,
    static: SubagentPolicy | None,
    *,
    bound: bool,
) -> SubagentPolicy | None:
    """The Session's subagent policy: its start input's, else the Workflow's static one.

    The Agents API writes the start input's policy for every Session of a tree that has one, so it
    governs on a deployed worker. Without a Session-control-plane binding, which only a Workflow
    that serves subagents passes, the Session runs without subagents. `hold_after_stop` is the
    start input's alone.
    """

    session = params.subagent_policy
    if session is None or not bound:
        return None if static is None else replace(static, hold_after_stop=False)
    # Operator-only limits, such as the child interrupt timeout, stay the Workflow's.
    base = static or SubagentPolicy(concurrent_child_turn_limit=session.concurrent_child_turn_limit)
    return replace(
        base,
        concurrent_child_turn_limit=session.concurrent_child_turn_limit,
        idle_message_starts=session.idle_message_starts,
        max_depth=session.max_depth,
        hold_after_stop=session.experimental_idle_starts.hold_after_stop,
    )


__all__ = [
    "StartInput",
    "StartInputRefusal",
    "StartInputRejectedError",
    "is_session_v1",
    "read_start_input",
    "reject_start_input",
    "session_subagent_policy",
    "verify_child_session",
    "with_session_agent_customization",
    "read_child_session",
    "read_child_start",
    "read_root_customization",
]
