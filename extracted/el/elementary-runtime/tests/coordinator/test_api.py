import json

import httpx
import pytest

from elementary_runtime.coordinator.api import CloudApi
from elementary_runtime.coordinator.errors import ApiRequestError, ApiTransportError
from elementary_runtime.protocol.enums import ConnectionHealth, ErrorCode
from elementary_runtime.protocol.http import Headers, Paths
from elementary_runtime.protocol.instances import (
    ConnectionReport,
    RegisterInstanceRequest,
)
from elementary_runtime.protocol.tasks.heartbeat import TaskHeartbeat
from elementary_runtime.protocol.tasks.run_sql import RunSqlResult

from .factory import Factory
from .orchestrator._support import http_config


def _register_request() -> RegisterInstanceRequest:
    return RegisterInstanceRequest(
        display_name=None,
        agent_version="0.0.0",
        supported_task_types=["run_sql.v1"],
        connections=[
            ConnectionReport(
                warehouse_connection_id=Factory.CONNECTION_ID,
                health=ConnectionHealth.NOT_CHECKED,
                observed_warehouse_identity=None,
                error_code=None,
            )
        ],
    )


async def test_register_instance_posts_json_and_expects_204() -> None:
    captured: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return httpx.Response(204)

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        await CloudApi(http_config(), client).register_instance(_register_request())
    request = captured[0]
    assert request.url.path.endswith(Paths.REGISTER_INSTANCE)
    assert request.headers["authorization"] == f"Bearer {Factory.TOKEN}"
    assert request.headers[Headers.INSTANCE_ID] == Factory.INSTANCE_ID
    body = json.loads(request.content)
    assert body["agent_version"] == "0.0.0"
    assert body["connections"][0]["health"] == "not_checked"


async def test_register_instance_rejects_a_success_status_other_than_204() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        del request
        return httpx.Response(200)

    transport = httpx.MockTransport(handler)
    with pytest.raises(ApiRequestError) as caught:
        async with httpx.AsyncClient(transport=transport) as client:
            await CloudApi(http_config(), client).register_instance(_register_request())
    assert caught.value.status_code == 200
    assert caught.value.retryable is False


async def test_heartbeat_and_submit_parse_success_bodies() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith(Paths.HEARTBEAT_TASKS):
            return httpx.Response(200, json=Factory.heartbeat_response("stale"))
        return httpx.Response(200, json=Factory.submit_response())

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        api = CloudApi(http_config(), client)
        heartbeat = await api.heartbeat_tasks(
            [TaskHeartbeat(task_id=Factory.TASK_ID, delivery_id=Factory.DELIVERY_ID)]
        )
        submitted = await api.submit_results(
            [RunSqlResult.model_validate(Factory.run_sql_result())]
        )
    assert heartbeat.tasks[0].status.value == "stale"
    assert submitted.results[0].status.value == "accepted"


async def test_post_json_surfaces_task_ids_and_hides_body() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        del request
        return httpx.Response(
            422,
            headers={Headers.RETRY_AFTER: "5"},
            json=Factory.error_body(
                code="invalid_result",
                message=Factory.SQL,
                retryable=False,
                details={"task_ids": [Factory.TASK_ID]},
            ),
        )

    transport = httpx.MockTransport(handler)
    with pytest.raises(ApiRequestError) as caught:
        async with httpx.AsyncClient(transport=transport) as client:
            await CloudApi(http_config(), client).submit_results(
                [RunSqlResult.model_validate(Factory.run_sql_result())]
            )
    error = caught.value
    assert error.status_code == 422
    assert error.code is ErrorCode.INVALID_RESULT
    assert error.retryable is False
    assert error.task_ids == [Factory.TASK_ID]
    assert error.retry_after == "5"
    assert Factory.SQL not in str(error)


async def test_transport_error_is_retryable_and_hides_the_url() -> None:
    marker = "https://secret.example/private"

    def handler(request: httpx.Request) -> httpx.Response:
        del request
        raise httpx.ConnectError(marker)

    transport = httpx.MockTransport(handler)
    with pytest.raises(ApiTransportError) as caught:
        async with httpx.AsyncClient(transport=transport) as client:
            await CloudApi(http_config(), client).heartbeat_tasks(
                [
                    TaskHeartbeat(
                        task_id=Factory.TASK_ID, delivery_id=Factory.DELIVERY_ID
                    )
                ]
            )
    error = caught.value
    assert error.retryable is True
    assert error.status_code == 0
    assert marker not in str(error)
    assert error.__cause__ is None
