from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_admin_ads_network_watchlist_response_200 import GetAdminAdsNetworkWatchlistResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/ads/network-watchlist",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetAdminAdsNetworkWatchlistResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAdminAdsNetworkWatchlistResponse200.from_dict(response.json())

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
) -> Response[Error | GetAdminAdsNetworkWatchlistResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetAdminAdsNetworkWatchlistResponse200]:
    """Ad networks watched for the Zinn® Ads catalogue, with the API evidence (staff).

     docs/1006 §za-203. Apple Ads, LINE Yahoo! JAPAN Ads and ChatGPT Ads are watched; a network enters
    the catalogue only once its ads API is verified to exist. Each entry carries the public API
    reference that was fetched (`evidence_url`), what it documents (`api_name`), what a third-party tool
    needs to call it (`access`) and the day it was checked. A watched network is never a connectable
    platform. Requires `campaigns.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdminAdsNetworkWatchlistResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetAdminAdsNetworkWatchlistResponse200 | None:
    """Ad networks watched for the Zinn® Ads catalogue, with the API evidence (staff).

     docs/1006 §za-203. Apple Ads, LINE Yahoo! JAPAN Ads and ChatGPT Ads are watched; a network enters
    the catalogue only once its ads API is verified to exist. Each entry carries the public API
    reference that was fetched (`evidence_url`), what it documents (`api_name`), what a third-party tool
    needs to call it (`access`) and the day it was checked. A watched network is never a connectable
    platform. Requires `campaigns.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdminAdsNetworkWatchlistResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetAdminAdsNetworkWatchlistResponse200]:
    """Ad networks watched for the Zinn® Ads catalogue, with the API evidence (staff).

     docs/1006 §za-203. Apple Ads, LINE Yahoo! JAPAN Ads and ChatGPT Ads are watched; a network enters
    the catalogue only once its ads API is verified to exist. Each entry carries the public API
    reference that was fetched (`evidence_url`), what it documents (`api_name`), what a third-party tool
    needs to call it (`access`) and the day it was checked. A watched network is never a connectable
    platform. Requires `campaigns.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdminAdsNetworkWatchlistResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetAdminAdsNetworkWatchlistResponse200 | None:
    """Ad networks watched for the Zinn® Ads catalogue, with the API evidence (staff).

     docs/1006 §za-203. Apple Ads, LINE Yahoo! JAPAN Ads and ChatGPT Ads are watched; a network enters
    the catalogue only once its ads API is verified to exist. Each entry carries the public API
    reference that was fetched (`evidence_url`), what it documents (`api_name`), what a third-party tool
    needs to call it (`access`) and the day it was checked. A watched network is never a connectable
    platform. Requires `campaigns.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdminAdsNetworkWatchlistResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
