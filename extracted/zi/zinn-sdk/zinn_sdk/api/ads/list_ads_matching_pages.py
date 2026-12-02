from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_ads_matching_pages_response_200 import ListAdsMatchingPagesResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    connection_id: UUID,
    *,
    alternatives_only: bool | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["alternatives_only"] = alternatives_only

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/matching-pages".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdsMatchingPagesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdsMatchingPagesResponse200.from_dict(response.json())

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
) -> Response[Error | ListAdsMatchingPagesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    alternatives_only: bool | Unset = UNSET,
) -> Response[Error | ListAdsMatchingPagesResponse200]:
    """Matching landing pages — the connection's pages and candidate ad groups (za-N6).

     Gated on `ads.view`. Every open page of the connection (a `candidate` ad group found by the scan, a
    page being written, ready to preview, publishing, live or being unpublished) and the 20 most recent
    closed ones. Read from our own rows — never a network call (docs/1006 §94). `alternatives_only=true`
    keeps only competitor alternative pages (za-109, a non-empty `rival`), as the MCP
    `ads_matching_pages` tool does.

    Args:
        connection_id (UUID):
        alternatives_only (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsMatchingPagesResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        alternatives_only=alternatives_only,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    alternatives_only: bool | Unset = UNSET,
) -> Error | ListAdsMatchingPagesResponse200 | None:
    """Matching landing pages — the connection's pages and candidate ad groups (za-N6).

     Gated on `ads.view`. Every open page of the connection (a `candidate` ad group found by the scan, a
    page being written, ready to preview, publishing, live or being unpublished) and the 20 most recent
    closed ones. Read from our own rows — never a network call (docs/1006 §94). `alternatives_only=true`
    keeps only competitor alternative pages (za-109, a non-empty `rival`), as the MCP
    `ads_matching_pages` tool does.

    Args:
        connection_id (UUID):
        alternatives_only (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsMatchingPagesResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        alternatives_only=alternatives_only,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    alternatives_only: bool | Unset = UNSET,
) -> Response[Error | ListAdsMatchingPagesResponse200]:
    """Matching landing pages — the connection's pages and candidate ad groups (za-N6).

     Gated on `ads.view`. Every open page of the connection (a `candidate` ad group found by the scan, a
    page being written, ready to preview, publishing, live or being unpublished) and the 20 most recent
    closed ones. Read from our own rows — never a network call (docs/1006 §94). `alternatives_only=true`
    keeps only competitor alternative pages (za-109, a non-empty `rival`), as the MCP
    `ads_matching_pages` tool does.

    Args:
        connection_id (UUID):
        alternatives_only (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsMatchingPagesResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        alternatives_only=alternatives_only,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    alternatives_only: bool | Unset = UNSET,
) -> Error | ListAdsMatchingPagesResponse200 | None:
    """Matching landing pages — the connection's pages and candidate ad groups (za-N6).

     Gated on `ads.view`. Every open page of the connection (a `candidate` ad group found by the scan, a
    page being written, ready to preview, publishing, live or being unpublished) and the 20 most recent
    closed ones. Read from our own rows — never a network call (docs/1006 §94). `alternatives_only=true`
    keeps only competitor alternative pages (za-109, a non-empty `rival`), as the MCP
    `ads_matching_pages` tool does.

    Args:
        connection_id (UUID):
        alternatives_only (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsMatchingPagesResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            alternatives_only=alternatives_only,
        )
    ).parsed
