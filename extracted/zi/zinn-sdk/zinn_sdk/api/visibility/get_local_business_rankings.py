from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.local_rankings import LocalRankings
from ...types import Response


def _get_kwargs(
    target_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/visibility/targets/{target_id}/local".format(
            target_id=quote(str(target_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | LocalRankings | None:
    if response.status_code == 200:
        response_200 = LocalRankings.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | LocalRankings]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
) -> Response[Error | LocalRankings]:
    """One business's local set-up, every row's positions and their trend.

     A row is one keyword searched from one town. Each carries its latest reading — the map position (of
    up to 100 listings read), the local 3-pack position on the results page and the website's organic
    position — the change since the previous reading, the businesses above it on the map, and up to
    twelve readings of trend. `null` positions mean "we looked and the business was not there", never
    zero; a row with `latest: null` has not been checked yet, and `pending: true` means its answer has
    been paid for and is on its way.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LocalRankings]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
) -> Error | LocalRankings | None:
    """One business's local set-up, every row's positions and their trend.

     A row is one keyword searched from one town. Each carries its latest reading — the map position (of
    up to 100 listings read), the local 3-pack position on the results page and the website's organic
    position — the change since the previous reading, the businesses above it on the map, and up to
    twelve readings of trend. `null` positions mean "we looked and the business was not there", never
    zero; a row with `latest: null` has not been checked yet, and `pending: true` means its answer has
    been paid for and is on its way.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LocalRankings
    """

    return sync_detailed(
        target_id=target_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
) -> Response[Error | LocalRankings]:
    """One business's local set-up, every row's positions and their trend.

     A row is one keyword searched from one town. Each carries its latest reading — the map position (of
    up to 100 listings read), the local 3-pack position on the results page and the website's organic
    position — the change since the previous reading, the businesses above it on the map, and up to
    twelve readings of trend. `null` positions mean "we looked and the business was not there", never
    zero; a row with `latest: null` has not been checked yet, and `pending: true` means its answer has
    been paid for and is on its way.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LocalRankings]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
) -> Error | LocalRankings | None:
    """One business's local set-up, every row's positions and their trend.

     A row is one keyword searched from one town. Each carries its latest reading — the map position (of
    up to 100 listings read), the local 3-pack position on the results page and the website's organic
    position — the change since the previous reading, the businesses above it on the map, and up to
    twelve readings of trend. `null` positions mean "we looked and the business was not there", never
    zero; a row with `latest: null` has not been checked yet, and `pending: true` means its answer has
    been paid for and is on its way.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LocalRankings
    """

    return (
        await asyncio_detailed(
            target_id=target_id,
            client=client,
        )
    ).parsed
