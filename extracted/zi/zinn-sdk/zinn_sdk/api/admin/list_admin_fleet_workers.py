from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.fleet_worker_page import FleetWorkerPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    include_retired: bool | Unset = False,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    params["include_retired"] = include_retired

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/fleet/workers",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | FleetWorkerPage | None:
    if response.status_code == 200:
        response_200 = FleetWorkerPage.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | FleetWorkerPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    include_retired: bool | Unset = False,
) -> Response[Error | FleetWorkerPage]:
    """The worker/host fleet (staff).

     Every fleet worker with health, capacity and drain state. Role, CPU/mem/disk and the agent version
    come from the box's latest host report, derived exactly as `/v1/admin/fleet/servers` derives them;
    load is null when that report is stale. Requires staff + `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        include_retired (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FleetWorkerPage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        include_retired=include_retired,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    include_retired: bool | Unset = False,
) -> Error | FleetWorkerPage | None:
    """The worker/host fleet (staff).

     Every fleet worker with health, capacity and drain state. Role, CPU/mem/disk and the agent version
    come from the box's latest host report, derived exactly as `/v1/admin/fleet/servers` derives them;
    load is null when that report is stale. Requires staff + `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        include_retired (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FleetWorkerPage
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        include_retired=include_retired,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    include_retired: bool | Unset = False,
) -> Response[Error | FleetWorkerPage]:
    """The worker/host fleet (staff).

     Every fleet worker with health, capacity and drain state. Role, CPU/mem/disk and the agent version
    come from the box's latest host report, derived exactly as `/v1/admin/fleet/servers` derives them;
    load is null when that report is stale. Requires staff + `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        include_retired (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FleetWorkerPage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        include_retired=include_retired,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    include_retired: bool | Unset = False,
) -> Error | FleetWorkerPage | None:
    """The worker/host fleet (staff).

     Every fleet worker with health, capacity and drain state. Role, CPU/mem/disk and the agent version
    come from the box's latest host report, derived exactly as `/v1/admin/fleet/servers` derives them;
    load is null when that report is stale. Requires staff + `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        include_retired (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FleetWorkerPage
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            include_retired=include_retired,
        )
    ).parsed
