from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_ads_networks_response_200 import ListAdsNetworksResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/networks",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdsNetworksResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdsNetworksResponse200.from_dict(response.json())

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
) -> Response[Error | ListAdsNetworksResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAdsNetworksResponse200]:
    """Every ad network Zinn® Ads has a driver for (za-54).

     Gated on `ads.view`. Read from the one network registry (docs/1006 §66), never a call to a vendor.
    Each row names the network (`label`, a proper noun), the click id it adds to a landing URL, what the
    autopilot does there (`capabilities[]`, stable codes from `search_terms`, `keywords`, `negatives`,
    `bids`, `budgets`, `audiences`, `creatives`, `placements`), whether its campaigns and spend are read
    into the stored reading (`campaign_feed`), whether the daily audit runs on it (`audit`) and whether
    it can be connected now (`available`: its app credentials are configured).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsNetworksResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListAdsNetworksResponse200 | None:
    """Every ad network Zinn® Ads has a driver for (za-54).

     Gated on `ads.view`. Read from the one network registry (docs/1006 §66), never a call to a vendor.
    Each row names the network (`label`, a proper noun), the click id it adds to a landing URL, what the
    autopilot does there (`capabilities[]`, stable codes from `search_terms`, `keywords`, `negatives`,
    `bids`, `budgets`, `audiences`, `creatives`, `placements`), whether its campaigns and spend are read
    into the stored reading (`campaign_feed`), whether the daily audit runs on it (`audit`) and whether
    it can be connected now (`available`: its app credentials are configured).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsNetworksResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAdsNetworksResponse200]:
    """Every ad network Zinn® Ads has a driver for (za-54).

     Gated on `ads.view`. Read from the one network registry (docs/1006 §66), never a call to a vendor.
    Each row names the network (`label`, a proper noun), the click id it adds to a landing URL, what the
    autopilot does there (`capabilities[]`, stable codes from `search_terms`, `keywords`, `negatives`,
    `bids`, `budgets`, `audiences`, `creatives`, `placements`), whether its campaigns and spend are read
    into the stored reading (`campaign_feed`), whether the daily audit runs on it (`audit`) and whether
    it can be connected now (`available`: its app credentials are configured).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsNetworksResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListAdsNetworksResponse200 | None:
    """Every ad network Zinn® Ads has a driver for (za-54).

     Gated on `ads.view`. Read from the one network registry (docs/1006 §66), never a call to a vendor.
    Each row names the network (`label`, a proper noun), the click id it adds to a landing URL, what the
    autopilot does there (`capabilities[]`, stable codes from `search_terms`, `keywords`, `negatives`,
    `bids`, `budgets`, `audiences`, `creatives`, `placements`), whether its campaigns and spend are read
    into the stored reading (`campaign_feed`), whether the daily audit runs on it (`audit`) and whether
    it can be connected now (`available`: its app credentials are configured).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsNetworksResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
