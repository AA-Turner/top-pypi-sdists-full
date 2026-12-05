"""``ctx.session.channels.inbounds`` on a worker: a tool's or a hook's calls to the inbounds of its own Session.

Each call goes to the Session's own Workflow through the Workflows API, as the ``add_session_inbound`` and
``remove_session_inbound`` Updates and the ``list_session_inbounds`` query, with the worker's own credential. The
Workflow owns the set and checks every change, and the controller only mirrors what the Workflow sends it: so, unlike a
hook's messages and instructions, these calls do not go through the Agents API.

The Workflows API cuts an Update's call at 20 seconds while the Update goes on, and a continuing Session refuses one
for its next run to take: either way the same call is sent again, until the budget runs out. The Workflow has the
Update sent again join the change in flight, so it answers as that change does, and the controller gets one change.
"""

import asyncio
from collections.abc import Awaitable, Callable
from typing import Any, Final

import httpx
import pydantic
import temporalio.activity
from pydantic import JsonValue

from mistralai.client import Mistral
from mistralai.client import errors as mistral_errors
from mistralai.vibe.harness.runtime.logging import get_logger
from mistralai.vibe_agents import session_workflow as wire
from mistralai.vibe_agents.sdk.app.worker import model_clients
from mistralai.vibe_agents.sdk.assembly.connectors import RunAs
from mistralai.vibe_agents.sdk.authoring.channels.errors import (
    ChannelError,
    ChannelErrorCode,
    InboundError,
    _channel_error,
)
from mistralai.vibe_agents.session_workflow.session_inbounds import (
    AddSessionInboundResult,
    ClassInbound,
    RemoveSessionInboundInput,
    RemoveSessionInboundResult,
)

logger = get_logger(__name__)

# Above the longest a change takes in the Workflow (``session_inbounds.CHANGE_BUDGET`` from the Update's arrival, its
# restore and building the inbound), which a call sent again joins: ``add`` says up to about a minute. No call runs past
# it.
SEND_BUDGET_SECONDS: Final = 75.0
# Above the Workflows API's own cut of a call: 20 seconds for an Update, 10 for a query.
_CALL_TIMEOUT_MS: Final = 30_000
_RETRY_DELAYS: Final = (0.5, 1.0, 2.0, 4.0)
_LEAST_CALL_SECONDS: Final = 2.0
# The Workflows API's answer to an Update or query the Session's task queue registers no handler for: a Session whose
# workers are all of a build before Session inbounds.
_NO_HANDLER: Final = "not found on workflow"
_CONTINUING: Final = wire.SessionCommandVerdictReason.SESSION_CONTINUING.value


class WorkflowSessionInboundSender:
    """Sends the inbound calls of the tool or hook an Activity runs to that Activity's own Session Workflow."""

    def __init__(self, workflow_id: str | None = None) -> None:
        self._given_workflow_id = workflow_id

    @property
    def _workflow_id(self) -> str:
        # Read at the call, from the Activity running it, when not given: a tool that never calls reads nothing.
        return self._given_workflow_id if self._given_workflow_id is not None else own_workflow_id()

    async def add_inbound(self, *, inbound: ClassInbound) -> str:
        answer, _ = await self._send(
            wire.ADD_SESSION_INBOUND_UPDATE_NAME, inbound.model_dump(mode="json", by_alias=True), change="added"
        )
        result = AddSessionInboundResult.model_validate(answer)
        if result.refusal is not None:
            raise _channel_error(result.refusal, InboundError)
        if result.inbound_id is None:
            raise InboundError(ChannelErrorCode.UNAVAILABLE)
        return result.inbound_id

    async def list_inbounds(self) -> list[str]:
        answer = await self._query()
        if not isinstance(answer, list) or not all(isinstance(inbound_id, str) for inbound_id in answer):
            raise InboundError(ChannelErrorCode.UNAVAILABLE)
        return [str(inbound_id) for inbound_id in answer]

    async def remove_inbound(self, *, inbound_id: str) -> bool:
        try:
            change = RemoveSessionInboundInput(inbound_id=inbound_id)
        except pydantic.ValidationError:
            # Not an id an inbound can have, such as "" or one with a space: the Session holds no such inbound.
            return False
        listed = inbound_id in await self.list_inbounds()
        # Sent even for an id the Session does not list: an add of it may be in flight, and the Session answers the
        # removal under its lock, once that add has landed.
        answer, resent = await self._send(
            wire.REMOVE_SESSION_INBOUND_UPDATE_NAME, change.model_dump(mode="json"), change="removed"
        )
        result = RemoveSessionInboundResult.model_validate(answer)
        if result.refusal is not None:
            raise _channel_error(result.refusal, InboundError)
        # The Session held it a moment ago, so a call sent again that finds it gone answers for the first one.
        return bool(result.removed) or (resent and listed)

    async def _send(self, name: str, update: dict[str, Any], *, change: str) -> tuple[JsonValue, bool]:
        """The Update's answer, and whether it was sent more than once."""

        async def send(client: Mistral, timeout_ms: int) -> JsonValue:
            response = await client.workflows.executions.update_workflow_execution_async(
                execution_id=self._workflow_id, name=name, input=update, timeout_ms=timeout_ms
            )
            return response.result

        return await self._call(name, send, change=change)

    async def _query(self) -> JsonValue:
        async def query(client: Mistral, timeout_ms: int) -> JsonValue:
            response = await client.workflows.executions.query_workflow_execution_async(
                execution_id=self._workflow_id, name=wire.LIST_SESSION_INBOUNDS_QUERY_NAME, timeout_ms=timeout_ms
            )
            return response.result

        answer, _ = await self._call(wire.LIST_SESSION_INBOUNDS_QUERY_NAME, query, change=None)
        return answer

    async def _call(
        self, name: str, call: Callable[[Mistral, int], Awaitable[JsonValue]], *, change: str | None
    ) -> tuple[JsonValue, bool]:
        """The call's answer, sent again while it may yet be answered, and whether it was sent more than once."""

        loop = asyncio.get_running_loop()
        deadline = loop.time() + SEND_BUDGET_SECONDS
        sends = 0
        delays = iter(_RETRY_DELAYS)
        while True:
            sends += 1
            timeout_ms = min(_CALL_TIMEOUT_MS, int((deadline - loop.time()) * 1000))
            try:
                async with model_clients.workflow_client(RunAs.DEPLOYMENT) as client:
                    return await call(client, timeout_ms), sends > 1
            except Exception as error:  # noqa: BLE001 - each failure is read below, and the tool gets a ChannelError
                if not _send_again(error):
                    raise _failure(
                        name, error, workflow_id=self._workflow_id, change=change, resent=sends > 1
                    ) from error
            delay = next(delays, _RETRY_DELAYS[-1])
            # A call needs a few seconds to be answered: none starts that the budget would cut.
            if loop.time() + delay + _LEAST_CALL_SECONDS >= deadline:
                logger.warning("session_inbound_call_unanswered", workflow_id=self._workflow_id, call=name, sends=sends)
                raise _unanswered(change)
            await asyncio.sleep(delay)


def _send_again(error: Exception) -> bool:
    """True when the same call may succeed sent again: no answer in time, or a Session continuing as new."""

    if isinstance(error, (httpx.TransportError, mistral_errors.NoResponseError, TimeoutError)):
        return True
    if isinstance(error, mistral_errors.MistralError):
        # A 500 is also how the Workflows API answers a Temporal error it does not map, such as an unavailable
        # frontend: the call may have reached the Session, and sending it again is safe.
        if error.status_code in {408, 429, 500, 502, 503, 504}:
            return True
        if error.status_code == 422 and _CONTINUING in error.body:
            return True
    return False


def _unanswered(change: str | None) -> ChannelError:
    if change is None:
        return InboundError(ChannelErrorCode.UNAVAILABLE, "The session's inbounds could not be read: try again later.")
    # A call sent may still be taken: the tool lists the inbounds to know.
    return InboundError(
        ChannelErrorCode.UNAVAILABLE,
        f"The session did not answer in time: the inbound may yet be {change}. List the inbounds to check.",
    )


def _failure(
    name: str, error: Exception, *, workflow_id: str, change: str | None = None, resent: bool = False
) -> ChannelError:
    # Only the Workflows API's refusal of the Update or query itself: any other answer with these words is not it.
    body = error.body if isinstance(error, mistral_errors.MistralError) and error.status_code in {400, 422} else ""
    if _NO_HANDLER in body:
        # No worker of the Session's task queue has the handler: they are all of a build before Session inbounds.
        return InboundError(ChannelErrorCode.UNSUPPORTED, "The session's worker is too old for session-level inbounds.")
    logger.warning(
        "session_inbound_call_failed",
        workflow_id=workflow_id,
        call=name,
        error_type=type(error).__name__,
        status_code=getattr(error, "status_code", None),
        # An API error's message embeds the response body, which is not logged.
        error_message=None if isinstance(error, mistral_errors.MistralError) else str(error)[:300],
    )
    if resent:
        # An earlier call of this change was cut, not refused: it may still be taken.
        return _unanswered(change)
    return InboundError(
        ChannelErrorCode.UNAVAILABLE,
        "The session's inbounds could not be reached, and nothing was changed: try again later.",
    )


def own_workflow_id() -> str:
    """The Workflow the current Activity runs for: the Session whose tool or hook it runs."""

    workflow_id = temporalio.activity.info().workflow_id
    if workflow_id is None:
        raise RuntimeError("Workflow capability activity has no Workflow ID")
    return workflow_id


__all__ = ["SEND_BUDGET_SECONDS", "WorkflowSessionInboundSender", "own_workflow_id"]
