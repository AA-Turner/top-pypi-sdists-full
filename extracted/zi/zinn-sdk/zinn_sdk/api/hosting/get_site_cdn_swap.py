from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_site_cdn_swap_response_200 import GetSiteCdnSwapResponse200
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/cdn/swap".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetSiteCdnSwapResponse200 | None:
    if response.status_code == 200:
        response_200 = GetSiteCdnSwapResponse200.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetSiteCdnSwapResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetSiteCdnSwapResponse200]:
    """The site's most recent CDN move, and what it is waiting for.

     The latest CDN move for this site, or `null` if there has never been one — **not a 404**, because
    "this site has never been moved" is a normal state and a 404 could not be told apart from "no such
    site".

    ⭐ The field to render is `nameservers`. While `status` is `awaiting_delegation` the move is complete
    on our side and waiting on **your registrar**: both edges serve the site throughout, and nothing is
    removed until the new nameservers are observed answering. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetSiteCdnSwapResponse200]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetSiteCdnSwapResponse200 | None:
    """The site's most recent CDN move, and what it is waiting for.

     The latest CDN move for this site, or `null` if there has never been one — **not a 404**, because
    "this site has never been moved" is a normal state and a 404 could not be told apart from "no such
    site".

    ⭐ The field to render is `nameservers`. While `status` is `awaiting_delegation` the move is complete
    on our side and waiting on **your registrar**: both edges serve the site throughout, and nothing is
    removed until the new nameservers are observed answering. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetSiteCdnSwapResponse200
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetSiteCdnSwapResponse200]:
    """The site's most recent CDN move, and what it is waiting for.

     The latest CDN move for this site, or `null` if there has never been one — **not a 404**, because
    "this site has never been moved" is a normal state and a 404 could not be told apart from "no such
    site".

    ⭐ The field to render is `nameservers`. While `status` is `awaiting_delegation` the move is complete
    on our side and waiting on **your registrar**: both edges serve the site throughout, and nothing is
    removed until the new nameservers are observed answering. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetSiteCdnSwapResponse200]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetSiteCdnSwapResponse200 | None:
    """The site's most recent CDN move, and what it is waiting for.

     The latest CDN move for this site, or `null` if there has never been one — **not a 404**, because
    "this site has never been moved" is a normal state and a 404 could not be told apart from "no such
    site".

    ⭐ The field to render is `nameservers`. While `status` is `awaiting_delegation` the move is complete
    on our side and waiting on **your registrar**: both edges serve the site throughout, and nothing is
    removed until the new nameservers are observed answering. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetSiteCdnSwapResponse200
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
