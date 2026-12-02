from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.fleet_update_activity_list import FleetUpdateActivityList
from ...models.list_fleet_update_activity_sort import ListFleetUpdateActivitySort
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    host: UUID | Unset = UNSET,
    include_retired: bool | Unset = False,
    sort: ListFleetUpdateActivitySort | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    json_host: str | Unset = UNSET
    if not isinstance(host, Unset):
        json_host = str(host)
    params["host"] = json_host

    params["include_retired"] = include_retired

    json_sort: str | Unset = UNSET
    if not isinstance(sort, Unset):
        json_sort = sort.value

    params["sort"] = json_sort

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/fleet/updates",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | FleetUpdateActivityList | None:
    if response.status_code == 200:
        response_200 = FleetUpdateActivityList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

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
) -> Response[Error | FleetUpdateActivityList]:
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
    host: UUID | Unset = UNSET,
    include_retired: bool | Unset = False,
    sort: ListFleetUpdateActivitySort | Unset = UNSET,
) -> Response[Error | FleetUpdateActivityList]:
    """What the update agent has done to each box, and what it refused (staff).

     The fleet update timeline: one row per change the agent made or declined to make, with the version
    it moved from and to, the restore point it rested on, and — for a refusal — the reason. Refusals are
    the most valuable rows here and are never filtered out: on 2026-09-03 every apply on one worker was
    refused, twice a day apart for two different reasons, and nothing anywhere rendered either of them.
    `?host=` narrows it to one box; an unknown host is a 404, never an empty list, because a filter that
    silently matches nothing renders exactly like a box nothing has ever been done to. `summary` is
    present on the first page only, so the tiles describe the estate rather than changing as you scroll
    — and `hosts_never_reported` is the tile that says the rest of the screen may be lying, since a box
    that stopped answering shows no pending updates and no refusals. Requires staff + `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        host (UUID | Unset):
        include_retired (bool | Unset):  Default: False.
        sort (ListFleetUpdateActivitySort | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FleetUpdateActivityList]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        host=host,
        include_retired=include_retired,
        sort=sort,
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
    host: UUID | Unset = UNSET,
    include_retired: bool | Unset = False,
    sort: ListFleetUpdateActivitySort | Unset = UNSET,
) -> Error | FleetUpdateActivityList | None:
    """What the update agent has done to each box, and what it refused (staff).

     The fleet update timeline: one row per change the agent made or declined to make, with the version
    it moved from and to, the restore point it rested on, and — for a refusal — the reason. Refusals are
    the most valuable rows here and are never filtered out: on 2026-09-03 every apply on one worker was
    refused, twice a day apart for two different reasons, and nothing anywhere rendered either of them.
    `?host=` narrows it to one box; an unknown host is a 404, never an empty list, because a filter that
    silently matches nothing renders exactly like a box nothing has ever been done to. `summary` is
    present on the first page only, so the tiles describe the estate rather than changing as you scroll
    — and `hosts_never_reported` is the tile that says the rest of the screen may be lying, since a box
    that stopped answering shows no pending updates and no refusals. Requires staff + `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        host (UUID | Unset):
        include_retired (bool | Unset):  Default: False.
        sort (ListFleetUpdateActivitySort | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FleetUpdateActivityList
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        host=host,
        include_retired=include_retired,
        sort=sort,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    host: UUID | Unset = UNSET,
    include_retired: bool | Unset = False,
    sort: ListFleetUpdateActivitySort | Unset = UNSET,
) -> Response[Error | FleetUpdateActivityList]:
    """What the update agent has done to each box, and what it refused (staff).

     The fleet update timeline: one row per change the agent made or declined to make, with the version
    it moved from and to, the restore point it rested on, and — for a refusal — the reason. Refusals are
    the most valuable rows here and are never filtered out: on 2026-09-03 every apply on one worker was
    refused, twice a day apart for two different reasons, and nothing anywhere rendered either of them.
    `?host=` narrows it to one box; an unknown host is a 404, never an empty list, because a filter that
    silently matches nothing renders exactly like a box nothing has ever been done to. `summary` is
    present on the first page only, so the tiles describe the estate rather than changing as you scroll
    — and `hosts_never_reported` is the tile that says the rest of the screen may be lying, since a box
    that stopped answering shows no pending updates and no refusals. Requires staff + `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        host (UUID | Unset):
        include_retired (bool | Unset):  Default: False.
        sort (ListFleetUpdateActivitySort | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FleetUpdateActivityList]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        host=host,
        include_retired=include_retired,
        sort=sort,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    host: UUID | Unset = UNSET,
    include_retired: bool | Unset = False,
    sort: ListFleetUpdateActivitySort | Unset = UNSET,
) -> Error | FleetUpdateActivityList | None:
    """What the update agent has done to each box, and what it refused (staff).

     The fleet update timeline: one row per change the agent made or declined to make, with the version
    it moved from and to, the restore point it rested on, and — for a refusal — the reason. Refusals are
    the most valuable rows here and are never filtered out: on 2026-09-03 every apply on one worker was
    refused, twice a day apart for two different reasons, and nothing anywhere rendered either of them.
    `?host=` narrows it to one box; an unknown host is a 404, never an empty list, because a filter that
    silently matches nothing renders exactly like a box nothing has ever been done to. `summary` is
    present on the first page only, so the tiles describe the estate rather than changing as you scroll
    — and `hosts_never_reported` is the tile that says the rest of the screen may be lying, since a box
    that stopped answering shows no pending updates and no refusals. Requires staff + `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        host (UUID | Unset):
        include_retired (bool | Unset):  Default: False.
        sort (ListFleetUpdateActivitySort | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FleetUpdateActivityList
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            host=host,
            include_retired=include_retired,
            sort=sort,
        )
    ).parsed
