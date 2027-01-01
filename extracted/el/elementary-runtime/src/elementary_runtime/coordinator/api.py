from collections.abc import Sequence
from typing import TypeVar

import httpx
from pydantic import ValidationError

from elementary_runtime.coordinator.errors import ApiRequestError, ApiTransportError
from elementary_runtime.coordinator.http import (
    HttpConfig,
    get_headers,
    get_url,
    parse_error_body,
)
from elementary_runtime.protocol.base import ProtocolModel
from elementary_runtime.protocol.http import Headers, Paths
from elementary_runtime.protocol.instances import RegisterInstanceRequest
from elementary_runtime.protocol.tasks.heartbeat import (
    HeartbeatTasksRequest,
    HeartbeatTasksResponse,
    TaskHeartbeat,
)
from elementary_runtime.protocol.tasks.registry import TaskResult
from elementary_runtime.protocol.tasks.results import (
    SubmitResultsRequest,
    SubmitResultsResponse,
)

API_REQUEST_TIMEOUT = httpx.Timeout(connect=10.0, read=30.0, write=10.0, pool=10.0)
_REGISTER_STATUS = 204

ResponseT = TypeVar("ResponseT", bound=ProtocolModel)


class CloudApi:
    def __init__(self, http_config: HttpConfig, client: httpx.AsyncClient) -> None:
        self._http_config = http_config
        self._client = client

    async def register_instance(self, request: RegisterInstanceRequest) -> None:
        response = await self._post(Paths.REGISTER_INSTANCE, request)
        _raise_for_status(response)
        if response.status_code != _REGISTER_STATUS:
            raise ApiRequestError(
                f"register request failed with status {response.status_code}",
                status_code=response.status_code,
                retry_after=response.headers.get(Headers.RETRY_AFTER),
                code=None,
                request_id=None,
                retryable=False,
            )

    async def heartbeat_tasks(
        self, tasks: Sequence[TaskHeartbeat]
    ) -> HeartbeatTasksResponse:
        return await self._post_json(
            Paths.HEARTBEAT_TASKS,
            HeartbeatTasksRequest(tasks=list(tasks)),
            HeartbeatTasksResponse,
        )

    async def submit_results(
        self, results: Sequence[TaskResult]
    ) -> SubmitResultsResponse:
        return await self._post_json(
            Paths.SUBMIT_RESULTS,
            SubmitResultsRequest(results=list(results)),
            SubmitResultsResponse,
        )

    async def _post(self, path: str, body: ProtocolModel) -> httpx.Response:
        try:
            return await self._client.post(
                get_url(self._http_config, path),
                json=body.model_dump(mode="json"),
                headers=get_headers(self._http_config),
                timeout=API_REQUEST_TIMEOUT,
            )
        except httpx.TransportError:
            raise ApiTransportError() from None

    async def _post_json(
        self, path: str, body: ProtocolModel, response_model: type[ResponseT]
    ) -> ResponseT:
        response = await self._post(path, body)
        _raise_for_status(response)
        return _parse_success(response, response_model)


def _is_retryable_status(status_code: int) -> bool:
    return status_code == 429 or status_code >= 500


def _raise_for_status(response: httpx.Response) -> None:
    if response.is_success:
        return
    retry_after = response.headers.get(Headers.RETRY_AFTER)
    error = parse_error_body(response.content)
    retryable = (
        error.retryable
        if error is not None
        else _is_retryable_status(response.status_code)
    )
    task_ids: list[str] = []
    if error is not None and error.details is not None:
        task_ids = list(error.details.task_ids)
    raise ApiRequestError(
        f"request failed with status {response.status_code}",
        status_code=response.status_code,
        retry_after=retry_after,
        code=error.code if error is not None else None,
        request_id=error.request_id if error is not None else None,
        retryable=retryable,
        task_ids=task_ids,
    )


def _parse_success(
    response: httpx.Response, response_model: type[ResponseT]
) -> ResponseT:
    retry_after = response.headers.get(Headers.RETRY_AFTER)
    try:
        return response_model.model_validate(response.json())
    except (ValueError, ValidationError):
        raise ApiRequestError(
            f"request failed with status {response.status_code}",
            status_code=response.status_code,
            retry_after=retry_after,
            code=None,
            request_id=None,
            retryable=False,
        ) from None
