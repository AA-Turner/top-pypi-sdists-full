"""One client for the model service and the agents it runs.

The model service serves each deployment's Rasa routes under
``{model_service_url}/bot/{deployment_id}``, so a deployment reached through
the model service and a Rasa server reached directly answer the same paths.
:class:`DeploymentClient` covers both; only the base URL and the credential
differ.
"""

import asyncio
import json
import re
from contextlib import asynccontextmanager
from http import HTTPStatus
from typing import (
    Any,
    AsyncContextManager,
    AsyncIterator,
    Callable,
    Dict,
    List,
    Mapping,
    Optional,
    Sequence,
)
from urllib.parse import quote, urlencode

import aiohttp
import structlog
from pydantic import SecretStr, ValidationError

from rasa.builder.runtime.errors import (
    DeploymentBusy,
    DeploymentNotFound,
    InvalidRuntimeResponse,
    LeaseRefused,
    RuntimeAuthError,
    RuntimeClientError,
    RuntimeRequestError,
    RuntimeUnavailable,
)
from rasa.builder.runtime.models import (
    CopilotTrainingRequest,
    DeploymentLease,
    DeploymentSummary,
    RuntimeStatus,
    TrainingStarted,
)

structlogger = structlog.get_logger()

_DEPLOYMENT_ID_PATTERN = re.compile(r"[A-Za-z0-9._-]{1,255}")
LEASE_HOLDER_PATTERN = re.compile(r"[A-Za-z0-9._:-]{1,255}")
_COPILOT_DEPLOYMENT_KIND = "copilot"
_PROJECT_ZIP_FILENAME = "project.zip"
_AUTH_REJECTION_STATUSES = frozenset({HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN})
_DEFAULT_RETRY_DELAYS_S = (0.5, 1.0)

_LIST_DEPLOYMENTS_TIMEOUT_S = 10.0
_RUNNING_CHECK_TIMEOUT_S = 15.0
_STATUS_TIMEOUT_S = 30.0
_MESSAGE_TIMEOUT_S = 30.0
_TRACKER_TIMEOUT_S = 30.0
_CONVERSATION_DATA_TIMEOUT_S = 10.0
_TRAINING_UPLOAD_TIMEOUT_S = 60.0
_LEASE_TIMEOUT_S = 10.0


class RuntimeClient:
    """Talks to the model service, and hands out clients for its deployments.

    Use it as an async context manager. It owns one HTTP session, shared by
    every :class:`DeploymentClient` it creates::

        async with RuntimeClient(model_service_url, authorization) as client:
            deployment = client.deployment(deployment_id)
            await deployment.check_running()
    """

    def __init__(
        self,
        model_service_url: Optional[str],
        authorization: Optional[SecretStr],
        *,
        retry_delays_s: Sequence[float] = _DEFAULT_RETRY_DELAYS_S,
    ) -> None:
        """Create a client.

        Args:
            model_service_url: Base URL of the model service, including its
                path prefix. None when only a local Rasa server is used.
            authorization: Value of the ``Authorization`` header for the model
                service. It is never sent to a local server.
            retry_delays_s: Seconds to wait before each retry of a request
                that never reached the agent (429 or connection refused). Its
                length is the number of retries.
        """
        self._model_service_url = (
            model_service_url.rstrip("/") if model_service_url else None
        )
        self._transport = _Transport(authorization, tuple(retry_delays_s))

    async def __aenter__(self) -> "RuntimeClient":
        """Open the HTTP session."""
        self._transport.open()
        return self

    async def __aexit__(self, *exc_info: object) -> None:
        """Close the HTTP session."""
        await self._transport.close()

    async def list_deployments(
        self, agent_id: Optional[str] = None
    ) -> List[DeploymentSummary]:
        """List the model service's deployments, optionally only one agent's.

        The model service filters by agent, so deployments whose id does not
        start with the agent id are listed too.

        Raises:
            RuntimeClientError: If the model service cannot answer.
        """
        operation = "list_deployments"
        url = f"{self._require_model_service_url()}/bot"
        if agent_id is not None:
            url = f"{url}?{urlencode({'agent': agent_id})}"
        payload = await self._transport.get_json(
            url,
            operation=operation,
            deployment_id=None,
            send_credentials=True,
            timeout_s=_LIST_DEPLOYMENTS_TIMEOUT_S,
        )
        return _parse_deployments(payload, operation)

    def deployment(self, deployment_id: str) -> "DeploymentClient":
        """Return a client for one deployment served by the model service.

        Raises:
            ValueError: If the deployment id is not valid, or no model service
                URL was given.
        """
        return DeploymentClient(
            self._transport,
            base_url=self._deployment_url(deployment_id),
            deployment_id=deployment_id,
        )

    async def start_copilot_training(
        self, training: CopilotTrainingRequest
    ) -> TrainingStarted:
        """Ask the model service to train a ``copilot`` deployment and deploy it.

        Sending the same deployment id again re-arms the training in progress.

        Raises:
            ValueError: If no model service URL was given.
            RuntimeClientError: If the model service refuses the training or
                cannot be reached.
        """
        operation = "start_training"
        payload = await self._transport.request_json(
            "POST",
            f"{self._require_model_service_url()}/training",
            operation=operation,
            deployment_id=None,
            send_credentials=True,
            timeout_s=_TRAINING_UPLOAD_TIMEOUT_S,
            form=lambda: _copilot_training_form(training),
        )
        try:
            return TrainingStarted.model_validate(payload)
        except ValidationError as exc:
            raise InvalidRuntimeResponse(operation) from exc

    async def acquire_lease(self, deployment_id: str, holder: str) -> DeploymentLease:
        """Acquire or renew ``holder``'s lease on a Copilot deployment.

        Raises:
            ValueError: If the deployment id or holder is not valid, or no model
                service URL was given.
            DeploymentNotFound: If the model service does not know the deployment.
            LeaseRefused: If the deployment has stopped or is not a Copilot
                deployment.
            RuntimeClientError: If the model service fails for another reason.
        """
        operation = "acquire_lease"
        try:
            payload = await self._transport.request_json(
                "PUT",
                self._lease_url(deployment_id, holder),
                operation=operation,
                deployment_id=deployment_id,
                send_credentials=True,
                timeout_s=_LEASE_TIMEOUT_S,
            )
        except RuntimeRequestError as exc:
            if exc.status == HTTPStatus.CONFLICT:
                raise LeaseRefused(deployment_id) from exc
            raise
        try:
            return DeploymentLease.model_validate(payload)
        except ValidationError as exc:
            raise InvalidRuntimeResponse(operation) from exc

    async def release_holder(self, holder: str, agent_id: str) -> None:
        """End ``holder``'s use of ``agent_id``'s deployments and trainings.

        The model service drops the holder from trainings still running, so they
        are not deployed for it, and releases its leases. Holding nothing succeeds.

        Raises:
            ValueError: If the holder is not valid, or no model service URL was
                given.
            RuntimeClientError: If the model service fails.
        """
        if not LEASE_HOLDER_PATTERN.fullmatch(holder):
            raise ValueError("The lease holder is not valid.")
        query = urlencode({"agent": agent_id})
        async with self._transport.response(
            "DELETE",
            f"{self._require_model_service_url()}/leases/{holder}?{query}",
            operation="release_holder",
            deployment_id=None,
            send_credentials=True,
            timeout_s=_LEASE_TIMEOUT_S,
        ):
            pass

    def local_server(self, server_url: str) -> "DeploymentClient":
        """Return a client for a Rasa server reached directly, without credentials."""
        return DeploymentClient(
            self._transport, base_url=server_url.rstrip("/"), deployment_id=None
        )

    def _require_model_service_url(self) -> str:
        if self._model_service_url is None:
            raise ValueError("No model service URL is configured.")
        return self._model_service_url

    def _deployment_url(self, deployment_id: str) -> str:
        if not _DEPLOYMENT_ID_PATTERN.fullmatch(deployment_id):
            raise ValueError("The deployment id is not valid.")
        return f"{self._require_model_service_url()}/bot/{deployment_id}"

    def _lease_url(self, deployment_id: str, holder: str) -> str:
        if not LEASE_HOLDER_PATTERN.fullmatch(holder):
            raise ValueError("The lease holder is not valid.")
        return f"{self._deployment_url(deployment_id)}/leases/{holder}"


class DeploymentClient:
    """Calls one running agent, through the model service or directly.

    Get one from :meth:`RuntimeClient.deployment` or
    :meth:`RuntimeClient.local_server`. Conversation ids are URL-encoded, so
    any sender id is safe to pass.
    """

    def __init__(
        self,
        transport: "_Transport",
        *,
        base_url: str,
        deployment_id: Optional[str],
    ) -> None:
        """Create the client. Use the ``RuntimeClient`` factory methods instead."""
        self._transport = transport
        self._base_url = base_url
        self._deployment_id = deployment_id

    @property
    def deployment_id(self) -> Optional[str]:
        """The deployment this client targets, or None for a local server."""
        return self._deployment_id

    async def check_running(self) -> None:
        """Fail fast if the agent is not running.

        Any 2xx from the agent's ``/status`` counts as running; the body is not
        read.

        Raises:
            DeploymentNotFound: If the model service does not run the deployment.
            RuntimeClientError: If the agent cannot be reached for another reason.
        """
        async with self._response(
            "GET", "/status", "check_running", _RUNNING_CHECK_TIMEOUT_S
        ):
            pass

    async def get_status(self) -> RuntimeStatus:
        """Return the engine version and model id the agent reports.

        Raises:
            RuntimeClientError: If the agent cannot answer.
        """
        operation = "get_status"
        payload = await self._get_json("/status", operation, _STATUS_TIMEOUT_S)
        try:
            return RuntimeStatus.model_validate(payload)
        except ValidationError as exc:
            raise InvalidRuntimeResponse(operation) from exc

    @asynccontextmanager
    async def open_message_stream(
        self,
        conversation_id: str,
        text: str,
        metadata: Optional[Mapping[str, Any]] = None,
    ) -> AsyncIterator[aiohttp.ClientResponse]:
        """Send a user message and yield the agent's streamed reply.

        Posts to the REST webhook with ``stream=true``. The yielded response
        has a 2xx status; the caller reads its body (NDJSON, or a JSON array
        from servers that do not stream) inside the ``async with`` block.

        The request is retried only when it never reached the agent. A timeout
        is never retried here: the agent may already have processed the turn.

        Raises:
            RuntimeClientError: If the message could not be delivered.
        """
        payload: Dict[str, Any] = {"sender": conversation_id, "message": text}
        if metadata is not None:
            payload["metadata"] = dict(metadata)
        async with self._response(
            "POST",
            "/webhooks/rest/webhook",
            "send_message",
            _MESSAGE_TIMEOUT_S,
            json=payload,
            params={"stream": "true"},
        ) as response:
            yield response

    async def get_tracker(self, conversation_id: str) -> Dict[str, Any]:
        """Return the conversation's tracker as the agent serializes it.

        Raises:
            RuntimeClientError: If the agent cannot answer.
        """
        return await self._get_json_object(
            f"{self._conversation_path(conversation_id)}/tracker",
            "get_tracker",
            _TRACKER_TIMEOUT_S,
        )

    async def append_slot_events(
        self, conversation_id: str, slots: Mapping[str, Any]
    ) -> None:
        """Append one ``slot`` event per entry to the conversation's tracker.

        Does nothing when ``slots`` is empty.

        Raises:
            RuntimeClientError: If the agent refuses or cannot be reached.
        """
        if not slots:
            return
        events = [
            {"event": "slot", "name": name, "value": value}
            for name, value in slots.items()
        ]
        async with self._response(
            "POST",
            f"{self._conversation_path(conversation_id)}/tracker/events",
            "append_slot_events",
            _CONVERSATION_DATA_TIMEOUT_S,
            json=events,
        ):
            pass

    async def append_memory_events(
        self, conversation_id: str, memory: Mapping[str, Any]
    ) -> None:
        """Append one ProtoJSON ``memory_set`` event per entry to a Mantle tracker.

        A Mantle agent rejects classic ``slot`` events, so memory is written in
        the ProtoJSON form. Keys are full memory keys such as ``project.note``.
        Does nothing when ``memory`` is empty.

        Raises:
            RuntimeClientError: If the agent refuses or cannot be reached.
        """
        if not memory:
            return
        events = [
            {"memory_set": {"key": key, "value_json": json.dumps(value)}}
            for key, value in memory.items()
        ]
        async with self._response(
            "POST",
            f"{self._conversation_path(conversation_id)}/tracker/events",
            "append_memory_events",
            _CONVERSATION_DATA_TIMEOUT_S,
            json=events,
        ):
            pass

    async def get_engine_token_usage(self, conversation_id: str) -> Dict[str, Any]:
        """Return the engine's accumulated token usage for the conversation.

        Raises:
            RuntimeClientError: If the agent cannot answer.
        """
        return await self._get_json_object(
            f"{self._conversation_path(conversation_id)}/engine_tokens",
            "get_engine_token_usage",
            _CONVERSATION_DATA_TIMEOUT_S,
        )

    async def get_voice_usage(self, conversation_id: str) -> Dict[str, Any]:
        """Return the accumulated speech-to-text and text-to-speech usage.

        Raises:
            RuntimeClientError: If the agent cannot answer.
        """
        return await self._get_json_object(
            f"{self._conversation_path(conversation_id)}/voice_usage",
            "get_voice_usage",
            _CONVERSATION_DATA_TIMEOUT_S,
        )

    @property
    def _sends_credentials(self) -> bool:
        return self._deployment_id is not None

    @staticmethod
    def _conversation_path(conversation_id: str) -> str:
        return f"/conversations/{quote(conversation_id, safe='')}"

    def _response(
        self,
        method: str,
        path: str,
        operation: str,
        timeout_s: float,
        *,
        json: Any = None,
        params: Optional[Mapping[str, str]] = None,
    ) -> AsyncContextManager[aiohttp.ClientResponse]:
        return self._transport.response(
            method,
            f"{self._base_url}{path}",
            operation=operation,
            deployment_id=self._deployment_id,
            send_credentials=self._sends_credentials,
            timeout_s=timeout_s,
            json=json,
            params=params,
        )

    async def _get_json(self, path: str, operation: str, timeout_s: float) -> Any:
        return await self._transport.get_json(
            f"{self._base_url}{path}",
            operation=operation,
            deployment_id=self._deployment_id,
            send_credentials=self._sends_credentials,
            timeout_s=timeout_s,
        )

    async def _get_json_object(
        self, path: str, operation: str, timeout_s: float
    ) -> Dict[str, Any]:
        payload = await self._get_json(path, operation, timeout_s)
        if not isinstance(payload, dict):
            raise InvalidRuntimeResponse(operation)
        return payload


class _Transport:
    """Sends requests, retries the safe failures, and maps errors to types."""

    def __init__(
        self, authorization: Optional[SecretStr], retry_delays_s: Sequence[float]
    ) -> None:
        self._authorization = authorization
        self._retry_delays_s = retry_delays_s
        self._session: Optional[aiohttp.ClientSession] = None

    def open(self) -> None:
        self._session = aiohttp.ClientSession()

    async def close(self) -> None:
        if self._session is not None:
            await self._session.close()
            self._session = None

    @asynccontextmanager
    async def response(
        self,
        method: str,
        url: str,
        *,
        operation: str,
        deployment_id: Optional[str],
        send_credentials: bool,
        timeout_s: float,
        json: Any = None,
        params: Optional[Mapping[str, str]] = None,
        form: Optional[Callable[[], aiohttp.FormData]] = None,
    ) -> AsyncIterator[aiohttp.ClientResponse]:
        """Yield a 2xx response, released when the block exits.

        ``form`` builds a multipart body per attempt: aiohttp cannot resend one.
        """
        request_kwargs: Dict[str, Any] = {
            "headers": self._headers(send_credentials),
            "timeout": aiohttp.ClientTimeout(total=timeout_s),
            "json": json,
            "params": params,
        }
        response = await self._send_with_retries(
            method, url, operation, deployment_id, request_kwargs, form
        )
        try:
            yield response
        finally:
            response.release()

    async def get_json(
        self,
        url: str,
        *,
        operation: str,
        deployment_id: Optional[str],
        send_credentials: bool,
        timeout_s: float,
    ) -> Any:
        """GET ``url`` and return its JSON body."""
        return await self.request_json(
            "GET",
            url,
            operation=operation,
            deployment_id=deployment_id,
            send_credentials=send_credentials,
            timeout_s=timeout_s,
        )

    async def request_json(
        self,
        method: str,
        url: str,
        *,
        operation: str,
        deployment_id: Optional[str],
        send_credentials: bool,
        timeout_s: float,
        form: Optional[Callable[[], aiohttp.FormData]] = None,
    ) -> Any:
        """Send a request to ``url`` and return its JSON body."""
        async with self.response(
            method,
            url,
            operation=operation,
            deployment_id=deployment_id,
            send_credentials=send_credentials,
            timeout_s=timeout_s,
            form=form,
        ) as response:
            try:
                return await response.json(content_type=None)
            except ValueError as exc:
                raise InvalidRuntimeResponse(operation) from exc
            except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
                raise RuntimeUnavailable(operation) from exc

    async def _send_with_retries(
        self,
        method: str,
        url: str,
        operation: str,
        deployment_id: Optional[str],
        request_kwargs: Dict[str, Any],
        form: Optional[Callable[[], aiohttp.FormData]],
    ) -> aiohttp.ClientResponse:
        for retry_delay_s in (*self._retry_delays_s, None):
            attempt_kwargs = (
                request_kwargs if form is None else {**request_kwargs, "data": form()}
            )
            response = await self._send_once(method, url, operation, attempt_kwargs)
            if response is not None and response.status < HTTPStatus.BAD_REQUEST:
                return response
            status = response.status if response is not None else None
            if response is not None:
                response.release()
            if retry_delay_s is None or not _never_reached_agent(status):
                break
            structlogger.debug(
                "runtime_client.retry",
                operation=operation,
                deployment_id=deployment_id,
                status=status,
            )
            await asyncio.sleep(retry_delay_s)
        raise _error_for_status(status, operation, deployment_id)

    async def _send_once(
        self,
        method: str,
        url: str,
        operation: str,
        request_kwargs: Dict[str, Any],
    ) -> Optional[aiohttp.ClientResponse]:
        """Send the request; return None if the connection was refused."""
        try:
            return await self._require_session().request(method, url, **request_kwargs)
        except aiohttp.ClientConnectorError:
            return None
        except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
            raise RuntimeUnavailable(operation) from exc

    def _headers(self, send_credentials: bool) -> Dict[str, str]:
        if not send_credentials or self._authorization is None:
            return {}
        return {"Authorization": self._authorization.get_secret_value()}

    def _require_session(self) -> aiohttp.ClientSession:
        if self._session is None:
            raise RuntimeError("Use RuntimeClient as an async context manager.")
        return self._session


def _never_reached_agent(status: Optional[int]) -> bool:
    """Tell whether a failure is safe to retry, even for a user message.

    A refused connection (``None``) and the model service's 429 both mean the
    request was turned away before any agent saw it.
    """
    return status is None or status == HTTPStatus.TOO_MANY_REQUESTS


def _error_for_status(
    status: Optional[int], operation: str, deployment_id: Optional[str]
) -> RuntimeClientError:
    if status is None or status >= HTTPStatus.INTERNAL_SERVER_ERROR:
        return RuntimeUnavailable(operation, status)
    if status in _AUTH_REJECTION_STATUSES:
        return RuntimeAuthError(status)
    if status == HTTPStatus.NOT_FOUND and deployment_id is not None:
        return DeploymentNotFound(deployment_id)
    if status == HTTPStatus.TOO_MANY_REQUESTS:
        return DeploymentBusy(deployment_id)
    return RuntimeRequestError(operation, status)


def _copilot_training_form(training: CopilotTrainingRequest) -> aiohttp.FormData:
    """Build the multipart body of a ``deploy=true`` Copilot training."""
    form = aiohttp.FormData()
    form.add_field("id", training.deployment_id)
    form.add_field("assistant_id", training.assistant_id)
    form.add_field("deploy", "true")
    form.add_field("kind", _COPILOT_DEPLOYMENT_KIND)
    form.add_field("agent", training.agent)
    form.add_field("commit", training.commit)
    if training.lease_holder is not None:
        form.add_field("lease_holder", training.lease_holder)
    form.add_field(
        "zip",
        training.project_zip,
        filename=_PROJECT_ZIP_FILENAME,
        content_type="application/zip",
    )
    return form


def _parse_deployments(payload: Any, operation: str) -> List[DeploymentSummary]:
    sessions = payload.get("deployment_sessions") if isinstance(payload, dict) else None
    if not isinstance(sessions, list):
        raise InvalidRuntimeResponse(operation)
    try:
        return [DeploymentSummary.model_validate(session) for session in sessions]
    except ValidationError as exc:
        raise InvalidRuntimeResponse(operation) from exc
