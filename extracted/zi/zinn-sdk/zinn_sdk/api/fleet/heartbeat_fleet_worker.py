from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.worker_heartbeat_request import WorkerHeartbeatRequest
from ...models.worker_heartbeat_response import WorkerHeartbeatResponse
from ...types import Response


def _get_kwargs(
    *,
    body: WorkerHeartbeatRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/fleet/heartbeat",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | WorkerHeartbeatResponse | None:
    if response.status_code == 200:
        response_200 = WorkerHeartbeatResponse.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | WorkerHeartbeatResponse]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: WorkerHeartbeatRequest,
) -> Response[Error | WorkerHeartbeatResponse]:
    """Stamp fleet liveness, ship the host report, collect queued commands.

     Sent every `heartbeatIntervalSeconds`. Carries the host health report — the same document the
    console has always shown — because the heartbeat and the report answer the same question, and one
    call means the report can never be fresher than the heartbeat it is judged against.
    **This is where a declared box becomes real capacity.** A host that has never heartbeated is
    promoted to `active` **and** starts accepting deploys on its first successful beat; every beat after
    that leaves `acceptsDeploys` untouched, so an operator's drain sticks across an agent restart. A
    `down` host that heartbeats again is revived to `active` or `draining` according to the operator's
    existing intent. A `decommissioned` host gets `continue: false` and nothing is written.
    The response carries any commands the engine claimed for this host (bounded per tick). The claim is
    still `SELECT … FOR UPDATE SKIP LOCKED`, so exactly-once semantics are unchanged; only *who runs the
    query* moved, because a worker box has no database connection.

    Args:
        body (WorkerHeartbeatRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WorkerHeartbeatResponse]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
    body: WorkerHeartbeatRequest,
) -> Error | WorkerHeartbeatResponse | None:
    """Stamp fleet liveness, ship the host report, collect queued commands.

     Sent every `heartbeatIntervalSeconds`. Carries the host health report — the same document the
    console has always shown — because the heartbeat and the report answer the same question, and one
    call means the report can never be fresher than the heartbeat it is judged against.
    **This is where a declared box becomes real capacity.** A host that has never heartbeated is
    promoted to `active` **and** starts accepting deploys on its first successful beat; every beat after
    that leaves `acceptsDeploys` untouched, so an operator's drain sticks across an agent restart. A
    `down` host that heartbeats again is revived to `active` or `draining` according to the operator's
    existing intent. A `decommissioned` host gets `continue: false` and nothing is written.
    The response carries any commands the engine claimed for this host (bounded per tick). The claim is
    still `SELECT … FOR UPDATE SKIP LOCKED`, so exactly-once semantics are unchanged; only *who runs the
    query* moved, because a worker box has no database connection.

    Args:
        body (WorkerHeartbeatRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WorkerHeartbeatResponse
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: WorkerHeartbeatRequest,
) -> Response[Error | WorkerHeartbeatResponse]:
    """Stamp fleet liveness, ship the host report, collect queued commands.

     Sent every `heartbeatIntervalSeconds`. Carries the host health report — the same document the
    console has always shown — because the heartbeat and the report answer the same question, and one
    call means the report can never be fresher than the heartbeat it is judged against.
    **This is where a declared box becomes real capacity.** A host that has never heartbeated is
    promoted to `active` **and** starts accepting deploys on its first successful beat; every beat after
    that leaves `acceptsDeploys` untouched, so an operator's drain sticks across an agent restart. A
    `down` host that heartbeats again is revived to `active` or `draining` according to the operator's
    existing intent. A `decommissioned` host gets `continue: false` and nothing is written.
    The response carries any commands the engine claimed for this host (bounded per tick). The claim is
    still `SELECT … FOR UPDATE SKIP LOCKED`, so exactly-once semantics are unchanged; only *who runs the
    query* moved, because a worker box has no database connection.

    Args:
        body (WorkerHeartbeatRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WorkerHeartbeatResponse]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: WorkerHeartbeatRequest,
) -> Error | WorkerHeartbeatResponse | None:
    """Stamp fleet liveness, ship the host report, collect queued commands.

     Sent every `heartbeatIntervalSeconds`. Carries the host health report — the same document the
    console has always shown — because the heartbeat and the report answer the same question, and one
    call means the report can never be fresher than the heartbeat it is judged against.
    **This is where a declared box becomes real capacity.** A host that has never heartbeated is
    promoted to `active` **and** starts accepting deploys on its first successful beat; every beat after
    that leaves `acceptsDeploys` untouched, so an operator's drain sticks across an agent restart. A
    `down` host that heartbeats again is revived to `active` or `draining` according to the operator's
    existing intent. A `decommissioned` host gets `continue: false` and nothing is written.
    The response carries any commands the engine claimed for this host (bounded per tick). The claim is
    still `SELECT … FOR UPDATE SKIP LOCKED`, so exactly-once semantics are unchanged; only *who runs the
    query* moved, because a worker box has no database connection.

    Args:
        body (WorkerHeartbeatRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WorkerHeartbeatResponse
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
