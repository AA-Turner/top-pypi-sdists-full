from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.fleet_agent_replica_list import FleetAgentReplicaList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/fleet/agents",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | FleetAgentReplicaList | None:
    if response.status_code == 200:
        response_200 = FleetAgentReplicaList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | FleetAgentReplicaList]:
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
) -> Response[Error | FleetAgentReplicaList]:
    """The control-plane agent replicas (staff).

     The agent processes that serve **no** worker host — the Kubernetes replicas whose job is polling the
    Temporal task queues. They host no customer sites and are not fleet servers; before the docs/42 §4
    model split they registered as servers anyway, which put 21 dead pods on the admin console's Servers
    tab and left the one real box out of the list entirely. Worker-host replicas are **not** listed here
    — they appear nested under their host on `listFleetServers`, so a replica is never shown detached
    from the box it serves. Rows are reaped once they stop heartbeating; each still carries a recomputed
    `live` flag for the gap between going quiet and the next sweep. This is the **platform-estate**
    surface: our own infrastructure, which auto-registers on deploy and disappears on teardown. That
    behaviour is precisely why these belong here and not on the Servers tab — a worker host is durable
    and must never be auto-deleted, an agent replica is a process and must be. Requires staff +
    `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FleetAgentReplicaList]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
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
) -> Error | FleetAgentReplicaList | None:
    """The control-plane agent replicas (staff).

     The agent processes that serve **no** worker host — the Kubernetes replicas whose job is polling the
    Temporal task queues. They host no customer sites and are not fleet servers; before the docs/42 §4
    model split they registered as servers anyway, which put 21 dead pods on the admin console's Servers
    tab and left the one real box out of the list entirely. Worker-host replicas are **not** listed here
    — they appear nested under their host on `listFleetServers`, so a replica is never shown detached
    from the box it serves. Rows are reaped once they stop heartbeating; each still carries a recomputed
    `live` flag for the gap between going quiet and the next sweep. This is the **platform-estate**
    surface: our own infrastructure, which auto-registers on deploy and disappears on teardown. That
    behaviour is precisely why these belong here and not on the Servers tab — a worker host is durable
    and must never be auto-deleted, an agent replica is a process and must be. Requires staff +
    `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FleetAgentReplicaList
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | FleetAgentReplicaList]:
    """The control-plane agent replicas (staff).

     The agent processes that serve **no** worker host — the Kubernetes replicas whose job is polling the
    Temporal task queues. They host no customer sites and are not fleet servers; before the docs/42 §4
    model split they registered as servers anyway, which put 21 dead pods on the admin console's Servers
    tab and left the one real box out of the list entirely. Worker-host replicas are **not** listed here
    — they appear nested under their host on `listFleetServers`, so a replica is never shown detached
    from the box it serves. Rows are reaped once they stop heartbeating; each still carries a recomputed
    `live` flag for the gap between going quiet and the next sweep. This is the **platform-estate**
    surface: our own infrastructure, which auto-registers on deploy and disappears on teardown. That
    behaviour is precisely why these belong here and not on the Servers tab — a worker host is durable
    and must never be auto-deleted, an agent replica is a process and must be. Requires staff +
    `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FleetAgentReplicaList]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | FleetAgentReplicaList | None:
    """The control-plane agent replicas (staff).

     The agent processes that serve **no** worker host — the Kubernetes replicas whose job is polling the
    Temporal task queues. They host no customer sites and are not fleet servers; before the docs/42 §4
    model split they registered as servers anyway, which put 21 dead pods on the admin console's Servers
    tab and left the one real box out of the list entirely. Worker-host replicas are **not** listed here
    — they appear nested under their host on `listFleetServers`, so a replica is never shown detached
    from the box it serves. Rows are reaped once they stop heartbeating; each still carries a recomputed
    `live` flag for the gap between going quiet and the next sweep. This is the **platform-estate**
    surface: our own infrastructure, which auto-registers on deploy and disappears on teardown. That
    behaviour is precisely why these belong here and not on the Servers tab — a worker host is durable
    and must never be auto-deleted, an agent replica is a process and must be. Requires staff +
    `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FleetAgentReplicaList
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
