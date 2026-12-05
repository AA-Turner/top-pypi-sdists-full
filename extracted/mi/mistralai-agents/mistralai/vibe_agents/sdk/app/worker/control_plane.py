"""Activity-backed Session procedures with worker-local endpoint/auth composition."""

import asyncio
import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Final, Literal, TypeAlias, cast
from uuid import UUID

import httpx
import temporalio.activity
from pydantic import BaseModel
from temporalio.exceptions import is_cancelled_exception

import mistralai.workflows as workflows
from mistralai.vibe.harness.runtime.agents.control_plane import (
    CountActiveRequest,
    CountActiveResult,
    SendAgentMessageEncryptedRequest,
    SendAgentResultEncryptedRequest,
    SendAgentTaskEncryptedRequest,
    SendSessionCommandRequest,
    SessionControlPlaneError,
    SessionLoss,
)
from mistralai.vibe.harness.runtime.agents.models import (
    ChildSessionStartRequest,
    EncryptedStartSessionRequest,
    StartSessionRequest,
    StartSessionResult,
)
from mistralai.vibe.harness.runtime.content_encryption import open_from_codec, sealed_agent_request, sealed_child_start
from mistralai.vibe.harness.runtime.hosts.session_api import (
    HttpSessionControlPlane,
    procedure_body,
    project_start_session_request,
)
from mistralai.vibe.harness.runtime.hosts.workflows.content_encryption import (
    activity_payloads_sealed,
    sealable_activity,
)
from mistralai.vibe.harness.runtime.hosts.workflows.heartbeat import heartbeat_while_running
from mistralai.vibe.harness.runtime.http import build_ssl_context
from mistralai.vibe.harness.runtime.logging import get_logger
from mistralai.vibe.harness.runtime.session.commands import SessionCommandResult
from mistralai.vibe_agents._http import _header_api_key
from mistralai.vibe_agents._internal.caller_headers import internal_caller_headers
from mistralai.vibe_agents.sdk.app.config import ControlPlaneSettings, get_app_settings
from mistralai.vibe_agents.sdk.app.worker import model_clients
from mistralai.vibe_agents.sdk.authoring.errors import SdkError
from mistralai.vibe_agents.sdk.content_encryption import ContentKey, sealed_message, worker_content_key
from mistralai.vibe_agents.session_workflow import (
    PUT_SESSION_INBOUNDS_PROCEDURE,
    READ_SESSION_HISTORY_PROCEDURE,
    READ_USER_ORG_TIER_PROCEDURE,
    VERIFY_CHILD_SESSION_PROCEDURE,
    WAKE_SESSION_EVENTS_AT_RUN_END_PROCEDURE,
    WAKE_SESSION_EVENTS_PROCEDURE,
    Principal,
    PutSessionInboundsRequest,
    PutSessionInboundsResult,
    ReadSessionHistoryRequest,
    ReadSessionHistoryResult,
    ReadUserOrgTierRequest,
    ReadUserOrgTierResult,
    VerifyChildSessionRequest,
    VerifyChildSessionResult,
    WakeSessionEventsAtRunEndRequest,
    WakeSessionEventsRequest,
)
from mistralai.vibe_agents.session_workflow.controller_info import ControllerFeature
from mistralai.vibe_agents.sessions_client.api_models_v1 import (
    OWN_SESSION_DELETE_INSTRUCTIONS_PROCEDURE,
    OWN_SESSION_SEND_MESSAGE_PROCEDURE,
    OWN_SESSION_STEER_TURN_PROCEDURE,
    OWN_SESSION_UPSERT_INSTRUCTIONS_PROCEDURE,
    OwnSessionInstructionsDeleteRequest,
    OwnSessionInstructionsUpsertRequest,
    OwnSessionMessageSendRequest,
    OwnSessionTurnSteerRequest,
)
from mistralai.vibe_agents.user_agent import USER_AGENT
from mistralai.workflows.core.auth import get_token_provider
from mistralai.workflows.core.config.config import config as workflow_config
from mistralai.workflows.core.temporal.context_handler_interceptor import define_context, retrieve_context
from mistralai.workflows.models import WorkflowContext

logger = get_logger(__name__)

# Carries the calling Session's Workflow execution token. The worker's credential only names a
# workspace; the token lets the Agents API refuse a caller that only holds an API key.
EXECUTION_TOKEN_HEADER: Final = "X-Workflow-Execution-Token"  # noqa: S105 (a header name, not a secret)


@dataclass(frozen=True, slots=True)
class WorkflowSessionControlPlaneBinding:
    """Operator binding, never serialized into a Workflow or AgentConfig.

    The header callable runs inside each Activity, so expiring credentials are
    reconstructed after the serialization boundary and on native Activity retry.
    """

    # The procedure root, such as ``{server_url}/v2/agents/session-control-plane``.
    base_url: str
    headers: Callable[[], Mapping[str, str]]
    # Calls as each Session's caller: ``headers`` then authenticate the worker itself, and the private
    # procedures act as the principal the caller headers name.
    acts_as_caller: bool = False

    def __post_init__(self) -> None:
        if self.acts_as_caller and not httpx.URL(self.base_url).path.rstrip("/").endswith(_PRIVATE_PROCEDURE_ROOT):
            raise SdkError(
                f"Caller authentication needs the Agents API's private procedures ({_PRIVATE_PROCEDURE_ROOT}), "
                f"not {self.base_url!r}"
            )

    @classmethod
    def from_worker_credential(cls, base_url: str | None = None) -> "WorkflowSessionControlPlaneBinding":
        """Call the Agents API as this worker, with its own credential.

        The bearer is what the Workflows SDK authenticates the worker with: a managed
        deployment's service-account token, else ``MISTRAL_API_KEY``. It is read again on
        every Activity attempt, so a rotated token is picked up. The Agents API acts as the
        principal stored on the calling Session.

        ``base_url`` is the procedure root. It defaults to ``session-control-plane`` below
        ``AGENTS_SDK_DEPLOY_CONTROL_PLANE_URL`` when that is set, else below the Agents API
        behind the worker's Workflows server URL (``SERVER_URL``), which a managed deployment
        always receives for its environment.
        """

        return cls(
            base_url=(base_url or _worker_control_plane_url()).rstrip("/"),
            headers=_worker_credential_headers,
        )


_PRIVATE_PROCEDURE_ROOT: Final = "/internal/session-control-plane"


def _worker_control_plane_url() -> str:
    return f"{worker_agents_api_url()}/session-control-plane"


def worker_agents_api_url() -> str:
    """The Agents API root for this worker, including an explicit operator override."""

    settings = ControlPlaneSettings()
    if "deploy_control_plane_url" in settings.model_fields_set and settings.deploy_control_plane_url.strip():
        agents_api = settings.deploy_control_plane_url.strip()
    else:
        agents_api = f"{workflow_config.worker.server_url.rstrip('/')}/v2/agents"
    return agents_api.rstrip("/")


def _worker_credential_headers() -> Mapping[str, str]:
    provider = get_token_provider()
    token = provider.get_token().strip() if provider is not None else ""
    if not token:
        raise SessionControlPlaneError(
            "worker_credential_missing",
            "The worker has no credential for the Agents API: set MISTRAL_API_KEY or MISTRAL_SA_TOKEN_PATH",
            settled=True,
        )
    try:
        token = _header_api_key(token, name="The worker credential")
    except SdkError as error:
        # The same credential fails every retry, so it gets its own code, not a transport failure.
        raise SessionControlPlaneError("worker_credential_invalid", str(error), settled=True) from None
    # The Agents API tags unverified Session procedure calls with the SDK version in this header.
    return {"Authorization": f"Bearer {token}", "User-Agent": USER_AGENT}


_bindings: dict[str, WorkflowSessionControlPlaneBinding] = {}


class ProcedureRejected(BaseModel):
    type: Literal["procedure_rejected"] = "procedure_rejected"
    code: str
    message: str
    retryable: bool
    settled: bool = False
    session_loss: SessionLoss | None = None

    @classmethod
    def from_error(cls, error: SessionControlPlaneError) -> "ProcedureRejected":
        return cls(
            code=error.code,
            message=str(error),
            retryable=error.retryable,
            settled=error.settled,
            session_loss=error.session_loss,
        )

    def to_error(self) -> SessionControlPlaneError:
        return SessionControlPlaneError(
            self.code, self.message, retryable=self.retryable, settled=self.settled, session_loss=self.session_loss
        )


def register_control_plane_binding(name: str, binding: WorkflowSessionControlPlaneBinding) -> None:
    _bindings[name] = binding


def acts_as_caller(binding_id: str | None) -> bool:
    """Whether the binding calls as each Session's caller, which the worker must then attest."""
    binding = _bindings.get(binding_id) if binding_id is not None else None
    return binding is not None and binding.acts_as_caller


def caller_headers(binding_id: str | None, caller: Principal | None) -> dict[str, str] | None:
    """The headers that name the Session's attested caller to a binding that calls as it, else None."""
    if caller is None or not acts_as_caller(binding_id):
        return None
    return internal_caller_headers(caller, origin_service=get_app_settings().required_albe_internal_service_name)


def _procedure_headers(
    binding: WorkflowSessionControlPlaneBinding,
    execution_token: str | None,
    caller_headers: Mapping[str, str] | None,
) -> dict[str, str]:
    headers = {"User-Agent": USER_AGENT, **binding.headers(), **(caller_headers or {})}
    if execution_token:
        headers[EXECUTION_TOKEN_HEADER] = execution_token
    return headers


def _build_client(
    binding_id: str, execution_token: str | None = None, caller_headers: Mapping[str, str] | None = None
) -> HttpSessionControlPlane:
    binding = _bindings[binding_id]
    return HttpSessionControlPlane(
        base_url=binding.base_url, headers=_procedure_headers(binding, execution_token, caller_headers)
    )


def _activity_execution_token(legacy_argument: str | None) -> str | None:
    """Return the run's execution token from the Activity's context, else ``legacy_argument``.

    Never pass the token as an Activity argument: the Workflow history stores arguments.
    ``legacy_argument`` is set only by Activities that an older worker scheduled.
    """
    context = retrieve_context()
    return context.execution_token if context is not None and context.execution_token else legacy_argument


# ``execution_token`` is set only by older workers; see _activity_execution_token. Remove it once
# no worker older than this SDK version runs. Callers pass None for it: Temporal ignores the type
# hints, and decodes the request as a dict, when an Activity gets fewer arguments than it declares.
@workflows.activity(
    name="harness_session_start", retry_policy_max_attempts=3, start_to_close_timeout=timedelta(seconds=65)
)
async def start_session_activity(
    binding_id: str,
    request: ChildSessionStartRequest,
    execution_token: str | None = None,
    caller_headers: dict[str, str] | None = None,
) -> StartSessionResult | ProcedureRejected:
    try:
        return await _build_client(
            binding_id, _activity_execution_token(execution_token), caller_headers
        ).start_session(await _sealed_with_key(request))
    except SessionControlPlaneError as error:
        return ProcedureRejected.from_error(error)


@workflows.activity(
    name="harness_session_send_command", retry_policy_max_attempts=3, start_to_close_timeout=timedelta(seconds=65)
)
async def send_command_activity(
    binding_id: str,
    request: SendSessionCommandRequest,
    execution_token: str | None = None,
    caller_headers: dict[str, str] | None = None,
) -> SessionCommandResult | ProcedureRejected:
    try:
        return await _build_client(binding_id, _activity_execution_token(execution_token), caller_headers).send_command(
            await _sealed_with_key(request)
        )
    except SessionControlPlaneError as error:
        return ProcedureRejected.from_error(error)


_SEALED_REQUESTS: Final = (
    EncryptedStartSessionRequest,
    SendAgentTaskEncryptedRequest,
    SendAgentMessageEncryptedRequest,
    SendAgentResultEncryptedRequest,
)


async def _sealed_with_key[RequestT: BaseModel](request: RequestT) -> RequestT:
    """``request`` with its sealed value encrypted with the key, for the Agents API.

    Workflow code seals the value for the Workflows codec, which encrypts it in Temporal only. The
    Agents API gets it over HTTP, so this Activity encrypts it itself, once per attempt.
    """

    if not isinstance(request, _SEALED_REQUESTS):
        return request
    sealed = await _required_worker_key().seal(open_from_codec(request.encrypted))
    # The copy is the same request type, which isinstance narrowed away from RequestT.
    return cast(RequestT, request.model_copy(update={"encrypted": sealed}))


def _required_worker_key() -> ContentKey:
    key = worker_content_key()
    if key is None:
        raise SdkError("An encrypted Session's request needs the worker's encryption key")
    return key


# A timeout or a rate limit is no answer: the Activity retries it.
_RETRIED_STATUS_CODES: Final = frozenset({408, 429})

ChildVerificationOutcome = Literal["ok", "no_row", "mismatch", "unsupported", "refused"]


class ChildVerification(BaseModel):
    """The Agents API's answer to a child that asks whether it started it.

    ``unsupported``: the Agents API has no such procedure (it answers 404), so it cannot say yes.
    ``refused``: it refused the call itself, such as an execution token it does not accept.
    """

    outcome: ChildVerificationOutcome
    status_code: int = 200


# Retried with backoff, nine attempts of up to 65 s each: a short outage must not fail a child, and
# no failure to ask is ever read as a yes. A server that accepts connections and never answers can
# hold a child for about thirteen minutes before it is refused.
@workflows.activity(
    name="harness_session_verify_child", retry_policy_max_attempts=9, start_to_close_timeout=timedelta(seconds=65)
)
async def verify_child_session_activity(
    binding_id: str,
    request: VerifyChildSessionRequest,
    execution_token: str | None = None,
    caller_headers: dict[str, str] | None = None,
) -> ChildVerification:
    return await ask_agents_api_about_child(
        binding_id, request, _activity_execution_token(execution_token), caller_headers
    )


async def ask_agents_api_about_child(
    binding_id: str,
    request: VerifyChildSessionRequest,
    execution_token: str | None = None,
    caller_headers: Mapping[str, str] | None = None,
) -> ChildVerification:
    """One call to the Agents API; a server or transport error raises, so the Activity retries."""

    binding = _bindings[binding_id]
    headers = _procedure_headers(binding, execution_token, caller_headers)
    async with httpx.AsyncClient(
        base_url=binding.base_url.rstrip("/"), headers=headers, timeout=60, verify=build_ssl_context()
    ) as client:
        response = await client.post(f"/{VERIFY_CHILD_SESSION_PROCEDURE}", json=procedure_body(request))
    if response.status_code == 404:
        return ChildVerification(outcome="unsupported", status_code=404)
    if response.status_code in _RETRIED_STATUS_CODES:
        response.raise_for_status()
    if 400 <= response.status_code < 500:
        return ChildVerification(outcome="refused", status_code=response.status_code)
    response.raise_for_status()
    return ChildVerification(outcome=VerifyChildSessionResult.model_validate(response.json()).verdict)


# Best effort: the run goes on whatever the answer, and only its readers wait for the next command. A
# few retries ride out a short outage. A refusal, such as an Agents API without the procedure (404),
# is not asked again: the call is checked when used, not at deploy (see controller_features.py).
@workflows.activity(
    name="harness_session_wake_events", retry_policy_max_attempts=3, start_to_close_timeout=timedelta(seconds=65)
)
async def wake_session_events_activity(
    binding_id: str,
    request: WakeSessionEventsRequest,
    caller_headers: dict[str, str] | None = None,
) -> None:
    await ask_agents_api_to_read_events(binding_id, request, _activity_execution_token(None), caller_headers)


# As above, for a child's run that ended at its idle or lifetime limit.
@workflows.activity(
    name="harness_session_wake_events_at_run_end",
    retry_policy_max_attempts=3,
    start_to_close_timeout=timedelta(seconds=65),
)
async def wake_session_events_at_run_end_activity(
    binding_id: str,
    request: WakeSessionEventsAtRunEndRequest,
    caller_headers: dict[str, str] | None = None,
) -> None:
    await ask_agents_api_to_read_run_end(binding_id, request, _activity_execution_token(None), caller_headers)


async def ask_agents_api_to_read_events(
    binding_id: str,
    request: WakeSessionEventsRequest,
    execution_token: str | None = None,
    caller_headers: Mapping[str, str] | None = None,
) -> None:
    """One call to the Agents API; a server or transport error raises, so the Activity retries.

    A refusal ends the call. On an Agents API without the procedure, it logs that the controller is too old.
    """

    await _ask_agents_api_to_wake(
        binding_id,
        WAKE_SESSION_EVENTS_PROCEDURE,
        request,
        execution_token,
        caller_headers,
        too_old=(
            f"it does not support {ControllerFeature.WAKE_SESSION_EVENTS}, so a turn a background process end "
            "starts shows to clients only at the Session's next input"
        ),
        turn_id=request.turn_id,
    )


async def ask_agents_api_to_read_run_end(
    binding_id: str,
    request: WakeSessionEventsAtRunEndRequest,
    execution_token: str | None = None,
    caller_headers: Mapping[str, str] | None = None,
) -> None:
    """As ``ask_agents_api_to_read_events``, for a child's run that ended at its idle or lifetime limit."""

    await _ask_agents_api_to_wake(
        binding_id,
        WAKE_SESSION_EVENTS_AT_RUN_END_PROCEDURE,
        request,
        execution_token,
        caller_headers,
        too_old=(
            f"it does not serve {WAKE_SESSION_EVENTS_AT_RUN_END_PROCEDURE}, so a subagent's parent "
            "learns late that it stopped at its limit"
        ),
    )


async def _ask_agents_api_to_wake(
    binding_id: str,
    procedure: str,
    request: WakeSessionEventsRequest | WakeSessionEventsAtRunEndRequest,
    execution_token: str | None,
    caller_headers: Mapping[str, str] | None,
    *,
    too_old: str,
    **log_fields: str,
) -> None:
    binding = _bindings[binding_id]
    headers = _procedure_headers(binding, execution_token, caller_headers)
    async with httpx.AsyncClient(
        base_url=binding.base_url.rstrip("/"), headers=headers, timeout=60, verify=build_ssl_context()
    ) as client:
        response = await client.post(f"/{procedure}", json=procedure_body(request))
    # A controller older than the procedure answers its route with a bare 404; every refusal of the
    # procedure itself, an unknown Session included, carries a code.
    if response.status_code == 404 and _refusal_detail(response)[0] is None:
        logger.warning(
            f"The Agents API is too old: {too_old}. Upgrade the Agents API.",
            session_id=str(request.session_id),
            **log_fields,
        )
        return
    if 400 <= response.status_code < 500 and response.status_code not in _RETRIED_STATUS_CODES:
        code, message = _refusal_detail(response)
        logger.warning(
            "session_events_wake_refused",
            procedure=procedure,
            session_id=str(request.session_id),
            status_code=response.status_code,
            code=code,
            message=message,
            **log_fields,
        )
        return
    response.raise_for_status()


class SessionHistoryRead(BaseModel):
    """The Agents API's answer to a revived run that asks for its Session's history.

    ``history`` is None when the Agents API refused the call, such as a Session it does not revive.
    """

    history: ReadSessionHistoryResult | None = None
    status_code: int = 200


# The revived run waits on this before it opens: a few retries ride out a short outage or a Workflow id
# the Workflows API does not report yet (503), then the run opens without its history.
@sealable_activity(
    name="harness_session_read_history", retry_policy_max_attempts=5, start_to_close_timeout=timedelta(seconds=65)
)
async def read_session_history_activity(
    binding_id: str,
    request: ReadSessionHistoryRequest,
    caller_headers: dict[str, str] | None = None,
) -> SessionHistoryRead:
    return await ask_agents_api_for_history(binding_id, request, _activity_execution_token(None), caller_headers)


async def ask_agents_api_for_history(
    binding_id: str,
    request: ReadSessionHistoryRequest,
    execution_token: str | None = None,
    caller_headers: Mapping[str, str] | None = None,
) -> SessionHistoryRead:
    """One call to the Agents API; a server or transport error raises, so the Activity retries."""

    binding = _bindings[binding_id]
    headers = _procedure_headers(binding, execution_token, caller_headers)
    async with httpx.AsyncClient(
        base_url=binding.base_url.rstrip("/"), headers=headers, timeout=60, verify=build_ssl_context()
    ) as client:
        response = await client.post(f"/{READ_SESSION_HISTORY_PROCEDURE}", json=procedure_body(request))
    if response.status_code in _RETRIED_STATUS_CODES:
        response.raise_for_status()
    if 400 <= response.status_code < 500:
        return SessionHistoryRead(status_code=response.status_code)
    response.raise_for_status()
    return SessionHistoryRead(history=ReadSessionHistoryResult.model_validate(response.json()))


# Asked once per run, while a root Session opens, and its first model call waits for the answer. One short attempt:
# without an answer, the Session sends the customer's band rather than hold that call.
@workflows.activity(
    name="harness_session_read_user_org_tier", retry_policy_max_attempts=1, start_to_close_timeout=timedelta(seconds=10)
)
async def read_user_org_tier_activity(
    binding_id: str,
    request: ReadUserOrgTierRequest,
    caller_headers: dict[str, str] | None = None,
) -> ReadUserOrgTierResult:
    return await ask_agents_api_for_user_org_tier(binding_id, request, _activity_execution_token(None), caller_headers)


async def ask_agents_api_for_user_org_tier(
    binding_id: str,
    request: ReadUserOrgTierRequest,
    execution_token: str | None = None,
    caller_headers: Mapping[str, str] | None = None,
) -> ReadUserOrgTierResult:
    """One call to the Agents API; a 404 answers no band, and any other error raises."""

    binding = _bindings[binding_id]
    headers = _procedure_headers(binding, execution_token, caller_headers)
    async with httpx.AsyncClient(
        base_url=binding.base_url.rstrip("/"), headers=headers, timeout=8, verify=build_ssl_context()
    ) as client:
        response = await client.post(f"/{READ_USER_ORG_TIER_PROCEDURE}", json=procedure_body(request))
    # An Agents API without the procedure, or a Session it does not resolve a user band for. Any other status raises,
    # and the Workflow logs it as no band.
    if response.status_code == 404:
        return ReadUserOrgTierResult()
    response.raise_for_status()
    return ReadUserOrgTierResult.model_validate(response.json())


class PutAnswered(BaseModel):
    """The controller's answer to the put: accepted, stale or refused."""

    kind: Literal["answered"] = "answered"
    result: PutSessionInboundsResult


class PutUnsupported(BaseModel):
    """The controller has no such procedure (it answers 404 with no code of its own): it predates Session inbounds."""

    kind: Literal["unsupported"] = "unsupported"


class PutAnsweredError(BaseModel):
    """The controller answered an error no retry changes (such as a 403), so it did not store the set."""

    kind: Literal["answered_error"] = "answered_error"
    status_code: int
    failure: str


class PutNoAnswer(BaseModel):
    """No answer before the deadline, or one that cannot be read: the controller may have stored the set.

    ``failure`` is for the log only.
    """

    kind: Literal["no_answer"] = "no_answer"
    failure: str


# What came of one ``put_session_inbounds``. Each case has its own ``kind``: the result is recorded in the Session's
# history, so a case is never read from which fields happen to be set.
SessionInboundsPut: TypeAlias = PutAnswered | PutUnsupported | PutAnsweredError | PutNoAnswer


# Each attempt of a put is cut at 20 s, and attempts go on until the Workflow's budget for the change runs out,
# each with the same version and set: the controller answers a put of the version and set it stored as accepted,
# and the same version with another set as stale.
_PUT_SESSION_INBOUNDS_ATTEMPT_SECONDS: Final = 20.0
_PUT_SESSION_INBOUNDS_RETRY_DELAYS: Final = (0.5, 1.0, 2.0, 4.0, 8.0)
# Above the longest budget the Workflow gives a put (``session_inbounds.CHANGE_BUDGET``).
_PUT_SESSION_INBOUNDS_ACTIVITY_TIMEOUT: Final = timedelta(seconds=50)
_PUT_SESSION_INBOUNDS_HEARTBEAT_TIMEOUT: Final = timedelta(seconds=15)


# A few Activity attempts, for a worker that dies or does not have the Activity yet (one of an older build, in a
# rolling deploy). Every attempt ends at the budget counted from the first one's schedule, so retries never stretch it.
@workflows.activity(
    name="harness_session_put_inbounds",
    retry_policy_max_attempts=3,
    start_to_close_timeout=_PUT_SESSION_INBOUNDS_ACTIVITY_TIMEOUT,
    # A lost worker is noticed in seconds, so the next attempt, and the restore after, still fit the change's budget.
    heartbeat_timeout=_PUT_SESSION_INBOUNDS_HEARTBEAT_TIMEOUT,
)
async def put_session_inbounds_activity(
    binding_id: str,
    request: PutSessionInboundsRequest,
    budget_seconds: float,
    caller_headers: dict[str, str] | None = None,
) -> SessionInboundsPut:
    """Send the Session's whole set of inbounds to the controller, again while it cannot answer, for
    ``budget_seconds`` at most. Never raises for the controller's answer: the Workflow decides what each means."""

    loop = asyncio.get_running_loop()
    scheduled = temporalio.activity.info().scheduled_time
    budget_left = budget_seconds - (datetime.now(timezone.utc) - scheduled).total_seconds()
    deadline = loop.time() + min(budget_left, _activity_time_left() - 5.0)
    binding = _bindings[binding_id]
    body = procedure_body(request)
    failure = "no answer before the deadline"
    try:
        async with heartbeat_while_running(), _put_session_inbounds_client(binding) as client:
            for delay in (*_PUT_SESSION_INBOUNDS_RETRY_DELAYS, *([8.0] * 10), math.inf):
                remaining = deadline - loop.time()
                if remaining <= 0:
                    break
                try:
                    async with asyncio.timeout(min(_PUT_SESSION_INBOUNDS_ATTEMPT_SECONDS, remaining)):
                        # Read again on each attempt, as an Activity attempt does: a rotated credential is picked up.
                        headers = _procedure_headers(binding, _activity_execution_token(None), caller_headers)
                        response = await client.post(f"/{PUT_SESSION_INBOUNDS_PROCEDURE}", json=body, headers=headers)
                except (httpx.TransportError, TimeoutError) as error:
                    failure = f"the controller did not answer: {str(error) or type(error).__name__}"
                else:
                    if response.is_success:
                        return PutAnswered(result=PutSessionInboundsResult.model_validate(response.json()))
                    code, message = _refusal_detail(response)
                    if response.status_code == 404 and code is None:
                        # No route: a controller older than the procedure. A coded 404 is the controller's own.
                        return PutUnsupported()
                    failure = f"HTTP {response.status_code}: {message}"
                    if not _own_session_retried(response.status_code):
                        return PutAnsweredError(status_code=response.status_code, failure=failure)
                if loop.time() + delay >= deadline:
                    break
                await asyncio.sleep(delay)
    except SessionControlPlaneError as error:
        # The worker's credential, which no attempt can fix.
        failure = f"{error.code}: {error}"
    except (httpx.HTTPError, ValueError) as error:
        # An answer that cannot be read, such as one that is not JSON: sending it again would not change it.
        failure = f"the controller's answer could not be read: {error}"
    return PutNoAnswer(failure=failure)


def _put_session_inbounds_client(binding: WorkflowSessionControlPlaneBinding) -> httpx.AsyncClient:
    # A seam for tests, which answer for the controller.
    return httpx.AsyncClient(
        base_url=binding.base_url.rstrip("/"),
        timeout=_PUT_SESSION_INBOUNDS_ATTEMPT_SECONDS,
        verify=build_ssl_context(),
    )


class SessionInboundsControlPlane:
    """Sends a Session's inbounds to the controller, through the Workflow's own binding."""

    def __init__(self, binding_id: str, *, caller: Principal | None = None) -> None:
        self._binding_id = binding_id
        self._caller_headers = caller_headers(binding_id, caller)
        # Build this in the Workflow's main task, as ActivitySessionControlPlane: the add and remove Updates call it
        # from their handlers, whose context has no execution token.
        self._workflow_context = retrieve_context()

    async def put_session_inbounds(
        self, request: PutSessionInboundsRequest, budget_seconds: float
    ) -> SessionInboundsPut:
        with define_context(self._workflow_context):
            return await put_session_inbounds_activity(self._binding_id, request, budget_seconds, self._caller_headers)


class OwnSessionSendError(RuntimeError):
    """A command this Activity sent to its own Session failed: the Agents API refused it, or never answered.

    ``refusal`` is the Agents API's last answer, None when none came; ``status_code`` is its status, and
    ``code`` its code, or the worker's own when it could not send.
    """

    def __init__(self, message: str, *, code: str | None = None, refusal: httpx.HTTPStatusError | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.refusal = refusal
        self.status_code = refusal.response.status_code if refusal is not None else None


# A command to the Activity's own Session is sent again with the same idempotency key while the
# Agents API cannot answer, such as a Session whose start it has not recorded yet (503), for about
# half a minute of waits. Each attempt has its own timeout, and every send of the Activity stops
# before the Activity's own deadline, less a margin: a timed-out Activity would run the whole Hook again.
_OWN_SESSION_RETRY_DELAYS: Final = (0.5, 1.0, 2.0, 4.0, 8.0, 15.0)
_OWN_SESSION_ATTEMPT_TIMEOUT_SECONDS: Final = 15.0
_OWN_SESSION_DEADLINE_MARGIN_SECONDS: Final = 30.0
# Where the Workflow puts its Session's caller headers in the context of a Hook's Activity: an argument
# of its own would change the Activity's argument count, which a worker of another build cannot read.
_CALLER_HEADERS_EXTENSION: Final = "vibe_agents.own_session_caller_headers"


def hook_activity_context(
    *,
    own_session_caller_headers: Mapping[str, str] | None,
    completion_identity: model_clients.SessionCompletionIdentity | None,
) -> WorkflowContext | None:
    """Workflow side: this run's context, carrying the Session's caller to the Hook Activities scheduled under it.

    ``own_session_caller_headers`` are for sends to the Activity's own Session, ``completion_identity`` for the
    Hook's own model calls (``model_clients.session_mistral_client``). None when there are neither, so the
    Activities keep the context they would get anyway.
    """
    context = retrieve_context()
    extensions: dict[str, object] = {}
    if own_session_caller_headers is not None:
        extensions[_CALLER_HEADERS_EXTENSION] = dict(own_session_caller_headers)
    if completion_identity is not None:
        extensions[model_clients.COMPLETION_IDENTITY_EXTENSION] = completion_identity.model_dump(mode="json")
    if not extensions or context is None:
        return None
    return context.model_copy(update={"trusted_extensions": {**context.trusted_extensions, **extensions}})


def _context_caller_headers() -> Mapping[str, str] | None:
    context = retrieve_context()
    return context.trusted_extensions.get(_CALLER_HEADERS_EXTENSION) if context is not None else None


async def send_own_session_message(request: OwnSessionMessageSendRequest) -> None:
    """The Session API's ``message/send`` on the Session whose Workflow runs this Activity.

    Sent through the Agents API, which records it and sends it to the Workflow as the Session's
    principal: the worker never sends a Session's messages to its Workflow itself. It names the caller the Workflow
    put in the Activity's context (``hook_activity_context``). Raises ``OwnSessionSendError`` for every failure.
    """

    # Sealed arguments mean an encrypted Session, whose message the Agents API takes only sealed.
    if activity_payloads_sealed():
        request = await sealed_message(request, _required_worker_key())
    await _own_session_procedure(OWN_SESSION_SEND_MESSAGE_PROCEDURE, request)


async def steer_own_session_turn(request: OwnSessionTurnSteerRequest) -> None:
    """The Session API's ``turn/steer`` on the Session whose Workflow runs this Activity, through the
    Agents API, as ``send_own_session_message`` does. A Hook's context goes this way, naming its Turn.

    On an Agents API without the procedure, the ``OwnSessionSendError`` says the controller is too old.
    """

    if activity_payloads_sealed():
        request = await sealed_message(request, _required_worker_key())
    try:
        await _own_session_procedure(OWN_SESSION_STEER_TURN_PROCEDURE, request)
    except OwnSessionSendError as error:
        # A controller older than the procedure answers its route with a bare 404; every refusal of the
        # procedure itself, an unknown Session included, carries a code.
        if error.status_code != 404 or error.code is not None:
            raise
        raise OwnSessionSendError(
            f"The Agents API is too old: it does not support {ControllerFeature.OWN_SESSION_STEER_TURN}, "
            "which a hook's experimental hook_session_client(ctx).send_message needs. Upgrade the Agents API.",
            refusal=error.refusal,
        ) from error


async def upsert_own_session_instructions(request: OwnSessionInstructionsUpsertRequest) -> None:
    """The Session API's ``instructions/upsert`` on the Session whose Workflow runs this Activity,
    through the Agents API, as ``send_own_session_message`` does."""

    if activity_payloads_sealed() and isinstance(request.content, str):
        request = request.model_copy(update={"content": await _required_worker_key().seal(request.content)})
    await _own_session_procedure(OWN_SESSION_UPSERT_INSTRUCTIONS_PROCEDURE, request)


async def delete_own_session_instructions(request: OwnSessionInstructionsDeleteRequest) -> None:
    """The Session API's ``instructions/delete`` on the Session whose Workflow runs this Activity,
    through the Agents API, as ``send_own_session_message`` does."""

    await _own_session_procedure(OWN_SESSION_DELETE_INSTRUCTIONS_PROCEDURE, request)


async def _own_session_procedure(procedure: str, request: BaseModel) -> httpx.Response:
    binding = _own_session_binding(temporalio.activity.info().workflow_type)
    caller_headers = _context_caller_headers()
    body = request.model_dump(mode="json", by_alias=True, exclude_none=True)
    loop = asyncio.get_running_loop()
    deadline = loop.time() + _activity_time_left() - _OWN_SESSION_DEADLINE_MARGIN_SECONDS
    if deadline <= loop.time():
        raise OwnSessionSendError("The hook's activity has no time left to send to its own Session")
    try:
        async with _own_session_client(binding) as client:
            for delay in (*_OWN_SESSION_RETRY_DELAYS, math.inf):
                try:
                    # The client's timeout bounds each network phase only; this bounds the whole attempt.
                    async with asyncio.timeout(
                        max(0.0, min(_OWN_SESSION_ATTEMPT_TIMEOUT_SECONDS, deadline - loop.time()))
                    ):
                        # Read again on each attempt, as an Activity attempt does: a rotated credential is picked up.
                        headers = _procedure_headers(binding, _activity_execution_token(None), caller_headers)
                        response = await client.post(f"/{procedure}", json=body, headers=headers)
                except (httpx.TransportError, TimeoutError) as error:
                    # The last attempt is the one whose wait after it would end past the deadline.
                    if loop.time() + delay >= deadline:
                        reason = str(error) or "no answer before the hook's activity deadline"
                        raise OwnSessionSendError(f"The Agents API did not answer: {reason}") from error
                else:
                    if loop.time() + delay >= deadline or not _own_session_retried(response.status_code):
                        break
                await asyncio.sleep(delay)
    except SessionControlPlaneError as error:
        # The worker's credential, which no attempt can fix.
        raise OwnSessionSendError(str(error), code=error.code) from error
    except httpx.HTTPError as error:
        # Such as an answer that cannot be decoded: sending it again would not change it.
        raise OwnSessionSendError(f"The Agents API's answer could not be read: {error}") from error
    if response.is_success:
        return response
    code, message = _refusal_detail(response)
    raise OwnSessionSendError(
        message, code=code, refusal=httpx.HTTPStatusError(message, request=response.request, response=response)
    )


def _activity_time_left() -> float:
    info = temporalio.activity.info()
    if info.start_to_close_timeout is None:
        return math.inf
    elapsed = (datetime.now(timezone.utc) - info.started_time).total_seconds()
    return info.start_to_close_timeout.total_seconds() - elapsed


def _own_session_binding(workflow_type: str | None) -> WorkflowSessionControlPlaneBinding:
    # Registered under the Workflow's name, which a worker's WORKFLOW_NAME_PREFIX precedes in the
    # Workflow type its Activities report.
    prefix = workflow_config.worker.workflow_name_prefix
    names = [workflow_type] if workflow_type is not None else []
    if workflow_type is not None and prefix and workflow_type.startswith(prefix):
        names.append(workflow_type.removeprefix(prefix))
    for name in names:
        if (binding := _bindings.get(name)) is not None:
            return binding
    raise OwnSessionSendError(
        f"The {workflow_type!r} Workflow has no Agents API binding, so it cannot send to its own Session"
    )


def _own_session_retried(status_code: int) -> bool:
    # 501: this Session can never take the command, so sending it again changes nothing.
    return status_code in _RETRIED_STATUS_CODES or (status_code >= 500 and status_code != 501)


def _own_session_client(binding: WorkflowSessionControlPlaneBinding) -> httpx.AsyncClient:
    # A seam for tests, which answer for the Agents API.
    return httpx.AsyncClient(
        base_url=binding.base_url.rstrip("/"), timeout=_OWN_SESSION_ATTEMPT_TIMEOUT_SECONDS, verify=build_ssl_context()
    )


def _refusal_detail(response: httpx.Response) -> tuple[str | None, str]:
    try:
        detail = response.json().get("detail")
    except (ValueError, AttributeError):  # Not JSON, or JSON that is not an object.
        detail = None
    if isinstance(detail, dict) and isinstance(detail.get("message"), str):
        code = detail.get("code")
        return (code if isinstance(code, str) else None), detail["message"]
    if isinstance(detail, str):
        return None, detail
    return None, f"HTTP {response.status_code}"


class ActivitySessionControlPlane:
    def __init__(self, binding_id: str, *, caller: Principal | None = None, content_encrypted: bool = False) -> None:
        self._binding_id = binding_id
        # An encrypted Session sends its children's starts and its agent requests sealed.
        self._content_encrypted = content_encrypted
        # Always passed, even as None: the Workflows SDK types an Activity's arguments only when their
        # count matches its parameters.
        self._caller_headers = caller_headers(binding_id, caller)
        # Build this in the Workflow's main task: only that task's context holds the execution token.
        # Each call restores this context, so Activities scheduled from a handler still carry the token.
        self._workflow_context = retrieve_context()

    async def start_session(self, request: StartSessionRequest) -> StartSessionResult:
        request = project_start_session_request(request)
        sendable: ChildSessionStartRequest = sealed_child_start(request) if self._content_encrypted else request
        try:
            with define_context(self._workflow_context):
                result = await start_session_activity(self._binding_id, sendable, None, self._caller_headers)
            if isinstance(result, ProcedureRejected):
                raise result.to_error()
            return result
        except Exception as error:
            raise _delivery_error(error) from error

    async def send_command(self, request: SendSessionCommandRequest) -> SessionCommandResult:
        if self._content_encrypted:
            request = sealed_agent_request(request)
        try:
            with define_context(self._workflow_context):
                result = await send_command_activity(self._binding_id, request, None, self._caller_headers)
            if isinstance(result, ProcedureRejected):
                raise result.to_error()
            return result
        except Exception as error:
            raise _delivery_error(error) from error

    async def verify_child_session(self, request: VerifyChildSessionRequest) -> ChildVerification:
        with define_context(self._workflow_context):
            return await verify_child_session_activity(self._binding_id, request, None, self._caller_headers)

    async def read_session_history(self, request: ReadSessionHistoryRequest) -> SessionHistoryRead:
        with define_context(self._workflow_context):
            return await read_session_history_activity(self._binding_id, request, self._caller_headers)

    async def wake_session_events(self, session_id: UUID, turn_id: str) -> None:
        """Have the Agents API read the events of a Turn the Runtime started on its own."""
        with define_context(self._workflow_context):
            await wake_session_events_activity(
                self._binding_id,
                WakeSessionEventsRequest(session_id=session_id, turn_id=turn_id),
                self._caller_headers,
            )

    async def wake_session_events_at_run_end(self, session_id: UUID) -> None:
        """Have the Agents API read the end of this child's run, which stopped at its idle or lifetime limit."""
        with define_context(self._workflow_context):
            await wake_session_events_at_run_end_activity(
                self._binding_id,
                WakeSessionEventsAtRunEndRequest(session_id=session_id),
                self._caller_headers,
            )

    async def read_user_org_tier(self, request: ReadUserOrgTierRequest) -> ReadUserOrgTierResult:
        with define_context(self._workflow_context):
            return await read_user_org_tier_activity(self._binding_id, request, self._caller_headers)

    async def count_active(self, request: CountActiveRequest) -> CountActiveResult:
        # No pre-check across the Session API: its start_session and send_command
        # enforce the tree's child Turn limit and refuse with a retryable 429. Report
        # no active child so the Runtime always asks, and that refusal decides.
        return CountActiveResult(count=0)


def _delivery_error(error: Exception) -> SessionControlPlaneError | asyncio.CancelledError:
    # Temporal wraps Activity cancellation; Runtime cleanup must retain pending
    # work instead of recording this execution handoff as permanent failure.
    if is_cancelled_exception(error):
        return asyncio.CancelledError("Session procedure Activity cancelled")
    if isinstance(error, SessionControlPlaneError):
        return error
    return SessionControlPlaneError(
        "subagent_delivery_failed", "Session procedure failed; recipient admission may be unknown", retryable=True
    )
