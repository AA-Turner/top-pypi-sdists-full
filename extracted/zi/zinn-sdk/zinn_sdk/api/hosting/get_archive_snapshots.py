from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.archive_snapshot_index import ArchiveSnapshotIndex
from ...models.error import Error
from ...types import UNSET, Response


def _get_kwargs(
    *,
    domain: str,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["domain"] = domain

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/site-imports/snapshots",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ArchiveSnapshotIndex | Error | None:
    if response.status_code == 200:
        response_200 = ArchiveSnapshotIndex.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = ArchiveSnapshotIndex.from_dict(response.json())

        return response_202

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
) -> Response[ArchiveSnapshotIndex | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    domain: str,
) -> Response[ArchiveSnapshotIndex | Error]:
    """What a web archive holds for a domain, by day.

     The date picker's data for a Wayback restore. ⛔ **A cached database read, never a live archive
    call.** The Internet Archive's CDX index answered a two-row query in 41.9 seconds when measured on
    2026-08-06, so an endpoint that blocked on it would hold a worker per customer and read as broken.
    When the cache is absent or stale this starts a durable refresh workflow and answers `202` with
    `state: "pending"`; poll it. `state` has four values and they are not interchangeable — `pending`
    (never fetched), `ready` (fresh), `stale` (usable but past its TTL, a refresh is running) and
    `error` (the archive refused, and the reason is in `error`). Requires `sites.view`.

    Args:
        domain (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ArchiveSnapshotIndex | Error]
    """

    kwargs = _get_kwargs(
        domain=domain,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    domain: str,
) -> ArchiveSnapshotIndex | Error | None:
    """What a web archive holds for a domain, by day.

     The date picker's data for a Wayback restore. ⛔ **A cached database read, never a live archive
    call.** The Internet Archive's CDX index answered a two-row query in 41.9 seconds when measured on
    2026-08-06, so an endpoint that blocked on it would hold a worker per customer and read as broken.
    When the cache is absent or stale this starts a durable refresh workflow and answers `202` with
    `state: "pending"`; poll it. `state` has four values and they are not interchangeable — `pending`
    (never fetched), `ready` (fresh), `stale` (usable but past its TTL, a refresh is running) and
    `error` (the archive refused, and the reason is in `error`). Requires `sites.view`.

    Args:
        domain (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ArchiveSnapshotIndex | Error
    """

    return sync_detailed(
        client=client,
        domain=domain,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    domain: str,
) -> Response[ArchiveSnapshotIndex | Error]:
    """What a web archive holds for a domain, by day.

     The date picker's data for a Wayback restore. ⛔ **A cached database read, never a live archive
    call.** The Internet Archive's CDX index answered a two-row query in 41.9 seconds when measured on
    2026-08-06, so an endpoint that blocked on it would hold a worker per customer and read as broken.
    When the cache is absent or stale this starts a durable refresh workflow and answers `202` with
    `state: "pending"`; poll it. `state` has four values and they are not interchangeable — `pending`
    (never fetched), `ready` (fresh), `stale` (usable but past its TTL, a refresh is running) and
    `error` (the archive refused, and the reason is in `error`). Requires `sites.view`.

    Args:
        domain (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ArchiveSnapshotIndex | Error]
    """

    kwargs = _get_kwargs(
        domain=domain,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    domain: str,
) -> ArchiveSnapshotIndex | Error | None:
    """What a web archive holds for a domain, by day.

     The date picker's data for a Wayback restore. ⛔ **A cached database read, never a live archive
    call.** The Internet Archive's CDX index answered a two-row query in 41.9 seconds when measured on
    2026-08-06, so an endpoint that blocked on it would hold a worker per customer and read as broken.
    When the cache is absent or stale this starts a durable refresh workflow and answers `202` with
    `state: "pending"`; poll it. `state` has four values and they are not interchangeable — `pending`
    (never fetched), `ready` (fresh), `stale` (usable but past its TTL, a refresh is running) and
    `error` (the archive refused, and the reason is in `error`). Requires `sites.view`.

    Args:
        domain (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ArchiveSnapshotIndex | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            domain=domain,
        )
    ).parsed
