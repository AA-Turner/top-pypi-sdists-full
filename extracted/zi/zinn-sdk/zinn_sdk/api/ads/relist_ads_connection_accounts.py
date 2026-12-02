from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.relist_ads_connection_accounts_response_200 import RelistAdsConnectionAccountsResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/relist".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RelistAdsConnectionAccountsResponse200 | None:
    if response.status_code == 200:
        response_200 = RelistAdsConnectionAccountsResponse200.from_dict(response.json())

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
) -> Response[Error | RelistAdsConnectionAccountsResponse200]:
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
) -> Response[Error | RelistAdsConnectionAccountsResponse200]:
    """Add accounts from the sign-in this account was connected with.

     ADSUI1 (za-245). Gated on `ads.manage`; audit action `ads.connection_relist`. Lists again every ad
    account the connection's sign-in reaches now (accounts made at the network since appear), stores the
    list on that sign-in's grant and returns its id: the dashboard opens the ordinary account picker on
    it (`GET /v1/ads/connect/{network}/grants/{grant_id}`), where the accounts already connected are
    marked. `grant_id` is `null` when only a new sign-in can list them (the sign-in is gone, or the
    network refused its token).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RelistAdsConnectionAccountsResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | RelistAdsConnectionAccountsResponse200 | None:
    """Add accounts from the sign-in this account was connected with.

     ADSUI1 (za-245). Gated on `ads.manage`; audit action `ads.connection_relist`. Lists again every ad
    account the connection's sign-in reaches now (accounts made at the network since appear), stores the
    list on that sign-in's grant and returns its id: the dashboard opens the ordinary account picker on
    it (`GET /v1/ads/connect/{network}/grants/{grant_id}`), where the accounts already connected are
    marked. `grant_id` is `null` when only a new sign-in can list them (the sign-in is gone, or the
    network refused its token).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RelistAdsConnectionAccountsResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | RelistAdsConnectionAccountsResponse200]:
    """Add accounts from the sign-in this account was connected with.

     ADSUI1 (za-245). Gated on `ads.manage`; audit action `ads.connection_relist`. Lists again every ad
    account the connection's sign-in reaches now (accounts made at the network since appear), stores the
    list on that sign-in's grant and returns its id: the dashboard opens the ordinary account picker on
    it (`GET /v1/ads/connect/{network}/grants/{grant_id}`), where the accounts already connected are
    marked. `grant_id` is `null` when only a new sign-in can list them (the sign-in is gone, or the
    network refused its token).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RelistAdsConnectionAccountsResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | RelistAdsConnectionAccountsResponse200 | None:
    """Add accounts from the sign-in this account was connected with.

     ADSUI1 (za-245). Gated on `ads.manage`; audit action `ads.connection_relist`. Lists again every ad
    account the connection's sign-in reaches now (accounts made at the network since appear), stores the
    list on that sign-in's grant and returns its id: the dashboard opens the ordinary account picker on
    it (`GET /v1/ads/connect/{network}/grants/{grant_id}`), where the accounts already connected are
    marked. `grant_id` is `null` when only a new sign-in can list them (the sign-in is gone, or the
    network refused its token).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RelistAdsConnectionAccountsResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
