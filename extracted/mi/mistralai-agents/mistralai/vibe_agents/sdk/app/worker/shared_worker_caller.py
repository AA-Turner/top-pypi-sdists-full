"""Bind a shared-worker Session to the identity that started its Workflow execution.

Anyone can start the shared Workflows through the Workflows API, with any start input, and the
start input names the Principal that the Session's completions run as. The Workflows API records
who really started each execution, and tells the worker that owns the Workflow. The worker
therefore refuses a start input whose Principal is not that caller, before it runs anything.

The control plane always starts a Session with the identity of the Principal it puts in the start
input, so a Session it started always passes.

The completion gateway also handles each model call's data by the training-data flags of the customer
and of the user. The worker reads them from Albe for the verified caller, as Albe's own request path
combines them, so they never come from the start input either. The customer's flags and band are read
before each completion (`customer_metadata`), as on every SDK worker; the Vibe training flag, which
depends on the user, is set here, with the cautious customer flags for a customer Albe does not know.
"""

from datetime import timedelta
from uuid import UUID

import httpx
from pydantic import BaseModel, ConfigDict
from temporalio.exceptions import ApplicationError

import mistralai.workflows as workflows
from mistralai.vibe.harness.runtime.logging import get_logger
from mistralai.vibe_agents import session_workflow as wire
from mistralai.vibe_agents.sdk.app import config
from mistralai.vibe_agents.sdk.app.worker import session_caller as attested_caller
from mistralai.vibe_agents.sdk.app.worker.customer_metadata import (
    UNKNOWN_CUSTOMER,
    CustomerMetadata,
    read_user_vibe_opt_out,
)
from mistralai.workflows.core.config.config import config as workflows_config
from mistralai.workflows.core.temporal.context_handler_interceptor import retrieve_context
from mistralai.workflows.core.worker_client import get_worker_client

logger = get_logger(__name__)

_SESSION_CALLER_ACTIVITY_NAME = "agents_sdk_shared_worker_session_caller"
_EXECUTOR_IDENTITY_PATH = "/v1/workflows/workers/executor-identity"
CALLER_UNKNOWN_ERROR_TYPE = "SharedWorkerCallerUnknown"
CALLER_MISMATCH_ERROR_TYPE = "SharedWorkerCallerMismatch"
# A run with no caller, an unknown execution token, a worker the Workflows API does not let read this
# execution, or an execution that no longer runs: every attempt gets the same answer.
_PERMANENT_REFUSALS = frozenset({400, 403, 404, 409})


class ExecutionCaller(BaseModel):
    """Who started the current Workflow execution, as the Workflows API recorded it."""

    model_config = ConfigDict(frozen=True)

    customer_id: UUID
    organization_id: UUID | None
    workspace_id: UUID
    user_id: UUID | None


async def read_execution_caller() -> ExecutionCaller:
    """Read the caller of the current execution with the worker's own credentials."""

    context = retrieve_context()
    if context is None or not context.execution_token:
        raise _caller_unknown("The shared worker cannot identify who started this execution: no execution token")
    identity = await fetch_executor_identity(context.execution_token)
    return ExecutionCaller(
        customer_id=UUID(identity.customer_id),
        organization_id=UUID(identity.organization_id) if identity.organization_id else None,
        workspace_id=UUID(identity.workspace_id),
        user_id=UUID(identity.user_id) if identity.user_id else None,
    )


class ExecutorIdentity(BaseModel):
    """The caller of an execution, as the Workflows API returns it."""

    customer_id: str
    organization_id: str | None = None
    workspace_id: str
    user_id: str | None = None


async def fetch_executor_identity(execution_token: str) -> ExecutorIdentity:
    # A worker of a reserved namespace may read the caller of any execution of a Workflow it owns,
    # on behalf of the caller or not; the token route is limited to on-behalf-of executions and
    # returns a credential, not the caller. The generated worker client no longer has this route,
    # so it is called through the client's authenticated transport.
    async with get_worker_client() as client:
        response = await client.sdk_configuration.async_client.post(
            workflows_config.worker.server_url.rstrip("/") + _EXECUTOR_IDENTITY_PATH,
            json={"execution_token": execution_token},
        )
    if response.status_code in _PERMANENT_REFUSALS:
        raise _caller_unknown(
            f"The Workflows API refused to name who started this execution: HTTP {response.status_code}"
        )
    response.raise_for_status()
    return ExecutorIdentity.model_validate(response.json())


def _caller_unknown(message: str) -> ApplicationError:
    return ApplicationError(message, type=CALLER_UNKNOWN_ERROR_TYPE, non_retryable=True)


def caller_mismatches(principal: wire.Principal, caller: ExecutionCaller) -> list[str]:
    """Every field of the start input's Principal that the execution's caller does not match."""

    claimed = {
        "customer_id": principal.customer_id,
        "organization_id": principal.organization_id,
        "workspace_id": principal.workspace_id,
        "user_id": principal.user_id,
    }
    recorded = caller.model_dump()
    return [name for name, value in claimed.items() if recorded[name] != value]


async def bind_session_to_caller(
    params: wire.SessionWorkflowStartInput,
    *,
    carried: wire.Principal | None = None,
) -> tuple[wire.Principal, dict[str, str]]:
    """The Session's verified caller, and the headers its Session starts with (`SessionCaller.session_start_headers`).

    The identity is the caller the Workflows API recorded, which the start input's Principal must match:
    the execution fails, without retrying, otherwise. The Vibe training flag comes from Albe's record of that
    caller, never from the start input. The customer's flags and band come from the customer metadata every
    worker reads before each completion (`customer_metadata`).

    A continued run passes the caller its first run bound, `carried`: it is looked up and checked again, and
    kept only while the lookup cannot answer, with the cautious headers of a caller Albe cannot read.
    """
    if carried is not None and carried != params.principal:
        raise ApplicationError(
            f"Session {params.session_id} names a Principal its first run did not bind",
            type=CALLER_MISMATCH_ERROR_TYPE,
            non_retryable=True,
        )
    try:
        session_caller = await read_session_caller()
    except Exception as error:
        if carried is None or not attested_caller.unanswered(error):
            raise
        logger.warning(
            "The caller lookup did not answer: the continued Session keeps the caller its first run bound",
            session_id=str(params.session_id),
            exc_info=True,
        )
        return carried, dict(_UNREAD_CALLER_HEADERS)
    # In Workflow code, not in the activity, so the execution fails with this error rather than an activity's.
    if mismatches := caller_mismatches(params.principal, session_caller.caller):
        raise ApplicationError(
            f"Session {params.session_id} names a Principal that did not start it: {', '.join(mismatches)} differ",
            type=CALLER_MISMATCH_ERROR_TYPE,
            non_retryable=True,
        )
    return params.principal, session_caller.session_start_headers()


# What Albe's reads give when Albe cannot answer: no-log, and opted out of training data.
_UNREAD_CALLER_HEADERS = {
    **UNKNOWN_CUSTOMER.customer_headers(),
    **UNKNOWN_CUSTOMER.vibe_training_header(user_opted_out_of_vibe=True),
}


async def read_customer_metadata(customer_id: str) -> CustomerMetadata:
    """Read the customer's metadata from Albe.

    When Albe fails or has no record, returns the cautious record. Raises only when the worker has no name.
    """

    settings = config.get_app_settings()
    url = f"{settings.albe_api_url.rstrip('/')}/internal/customer-metadata/{customer_id}"
    # Read before the `try`, so a missing name raises. The `except` would treat it as an Albe failure.
    headers = settings.albe_caller_headers
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(url, headers=headers)
        if response.status_code == httpx.codes.NOT_FOUND:
            # No record is no consent either: the caller's calls go out opted out, as when Albe is down.
            logger.warning(
                "The identity service has no record of the customer: training-data use stays off for the Session",
                customer_id=customer_id,
            )
            return UNKNOWN_CUSTOMER
        response.raise_for_status()
        return CustomerMetadata.model_validate(response.json())
    except Exception:
        logger.warning(
            "The identity service did not return the customer metadata: training-data use stays off for the Session",
            customer_id=customer_id,
            exc_info=True,
        )
        return UNKNOWN_CUSTOMER


class SessionCaller(BaseModel):
    """The verified caller of an execution, and what Albe records about its customer and user."""

    model_config = ConfigDict(frozen=True)

    caller: ExecutionCaller
    customer: CustomerMetadata
    customer_record_found: bool | None = None
    user_opted_out_of_vibe: bool

    def session_start_headers(self) -> dict[str, str]:
        """The Vibe training flag, and the cautious customer flags when Albe could not give the customer's record.

        The read before each completion sends no customer flag for a customer Albe has no record of, as Albe's
        own request path does; the shared worker keeps such a customer no-log and opted out instead.
        """
        headers = self.customer.vibe_training_header(user_opted_out_of_vibe=self.user_opted_out_of_vibe)
        found = self.customer_record_found
        if found is None:
            found = self.customer != UNKNOWN_CUSTOMER
        if not found:
            return {**UNKNOWN_CUSTOMER.customer_headers(), **headers}
        return headers


# One activity for both reads, so a run pays one Temporal round trip before its first turn: every start,
# Continue-As-New and resurrection reads its caller. Albe's read never fails, so the retries are the caller's:
# as for every SDK worker's caller (`session_caller`), 9 attempts back off for about 4 minutes, so a short
# Workflows API outage does not end a long Session.
@workflows.activity(
    name=_SESSION_CALLER_ACTIVITY_NAME,
    start_to_close_timeout=timedelta(seconds=45),
    retry_policy_max_attempts=9,
)
async def read_session_caller() -> SessionCaller:
    """The execution's caller, read with the worker's own credentials, and Albe's records of its customer and user."""

    caller = await read_execution_caller()
    customer_id = str(caller.customer_id)
    customer = await read_customer_metadata(customer_id)
    user_opted_out = await read_user_vibe_opt_out(customer_id, str(caller.user_id)) if caller.user_id else False
    return SessionCaller(
        caller=caller,
        customer=customer,
        customer_record_found=customer is not UNKNOWN_CUSTOMER,
        user_opted_out_of_vibe=user_opted_out,
    )


__all__ = [
    "CALLER_MISMATCH_ERROR_TYPE",
    "CALLER_UNKNOWN_ERROR_TYPE",
    "ExecutionCaller",
    "SessionCaller",
    "bind_session_to_caller",
    "caller_mismatches",
    "fetch_executor_identity",
    "read_customer_metadata",
    "read_execution_caller",
    "read_session_caller",
]
