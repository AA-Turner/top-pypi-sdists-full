from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_ads_ad_quality_refresh import GetAdsAdQualityRefresh
from ...models.get_ads_ad_quality_response_200 import GetAdsAdQualityResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    connection_id: UUID,
    *,
    refresh: GetAdsAdQualityRefresh | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_refresh: str | Unset = UNSET
    if not isinstance(refresh, Unset):
        json_refresh = refresh.value

    params["refresh"] = json_refresh

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/ad-quality".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetAdsAdQualityResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAdsAdQualityResponse200.from_dict(response.json())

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
) -> Response[Error | GetAdsAdQualityResponse200]:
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
    refresh: GetAdsAdQualityRefresh | Unset = UNSET,
) -> Response[Error | GetAdsAdQualityResponse200]:
    """Ad quality — Limited Ad Serving, weak ads and their rewrites (za-150, za-162..165).

     Gated on `ads.view`. Reads the account (three bounded queries) and spends nothing; the rewrite
    itself runs in the connection's daily audit under the customer's `ads` mode. `limited_serving` is
    read from what the network's API gives (ads approved-limited, a limited-serving policy topic, a
    first spend inside 90 days) with the brand-clarity checks and the fix list. `weak_ads` lists every
    enabled responsive search ad the network rates POOR or AVERAGE, or that a guard refuses (brand not
    pinned in headline 1, another company's name, "free" for a software advertiser, generic-only lines,
    two lines that say the same thing or pins beyond the brand — za-334), with the rewrite's own score
    and its reasons when it cannot reach GOOD, and `google_says`: Google's own action items for the ad.
    The rewrite shown (and the one the audit sends) also takes Google's own suggested lines for the ad
    group (its `RESPONSIVE_SEARCH_AD_ASSET` / `…_IMPROVE_AD_STRENGTH` / `RESPONSIVE_SEARCH_AD`
    recommendations, one more bounded read) through the same checks. Cached 10 minutes per connection;
    `refresh=1` reads again. A Microsoft connection answers `supported: false`. A read that failed
    returns `report: null` with `failure` (a `VendorFailure`).

    Args:
        connection_id (UUID):
        refresh (GetAdsAdQualityRefresh | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsAdQualityResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        refresh=refresh,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    refresh: GetAdsAdQualityRefresh | Unset = UNSET,
) -> Error | GetAdsAdQualityResponse200 | None:
    """Ad quality — Limited Ad Serving, weak ads and their rewrites (za-150, za-162..165).

     Gated on `ads.view`. Reads the account (three bounded queries) and spends nothing; the rewrite
    itself runs in the connection's daily audit under the customer's `ads` mode. `limited_serving` is
    read from what the network's API gives (ads approved-limited, a limited-serving policy topic, a
    first spend inside 90 days) with the brand-clarity checks and the fix list. `weak_ads` lists every
    enabled responsive search ad the network rates POOR or AVERAGE, or that a guard refuses (brand not
    pinned in headline 1, another company's name, "free" for a software advertiser, generic-only lines,
    two lines that say the same thing or pins beyond the brand — za-334), with the rewrite's own score
    and its reasons when it cannot reach GOOD, and `google_says`: Google's own action items for the ad.
    The rewrite shown (and the one the audit sends) also takes Google's own suggested lines for the ad
    group (its `RESPONSIVE_SEARCH_AD_ASSET` / `…_IMPROVE_AD_STRENGTH` / `RESPONSIVE_SEARCH_AD`
    recommendations, one more bounded read) through the same checks. Cached 10 minutes per connection;
    `refresh=1` reads again. A Microsoft connection answers `supported: false`. A read that failed
    returns `report: null` with `failure` (a `VendorFailure`).

    Args:
        connection_id (UUID):
        refresh (GetAdsAdQualityRefresh | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsAdQualityResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        refresh=refresh,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    refresh: GetAdsAdQualityRefresh | Unset = UNSET,
) -> Response[Error | GetAdsAdQualityResponse200]:
    """Ad quality — Limited Ad Serving, weak ads and their rewrites (za-150, za-162..165).

     Gated on `ads.view`. Reads the account (three bounded queries) and spends nothing; the rewrite
    itself runs in the connection's daily audit under the customer's `ads` mode. `limited_serving` is
    read from what the network's API gives (ads approved-limited, a limited-serving policy topic, a
    first spend inside 90 days) with the brand-clarity checks and the fix list. `weak_ads` lists every
    enabled responsive search ad the network rates POOR or AVERAGE, or that a guard refuses (brand not
    pinned in headline 1, another company's name, "free" for a software advertiser, generic-only lines,
    two lines that say the same thing or pins beyond the brand — za-334), with the rewrite's own score
    and its reasons when it cannot reach GOOD, and `google_says`: Google's own action items for the ad.
    The rewrite shown (and the one the audit sends) also takes Google's own suggested lines for the ad
    group (its `RESPONSIVE_SEARCH_AD_ASSET` / `…_IMPROVE_AD_STRENGTH` / `RESPONSIVE_SEARCH_AD`
    recommendations, one more bounded read) through the same checks. Cached 10 minutes per connection;
    `refresh=1` reads again. A Microsoft connection answers `supported: false`. A read that failed
    returns `report: null` with `failure` (a `VendorFailure`).

    Args:
        connection_id (UUID):
        refresh (GetAdsAdQualityRefresh | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsAdQualityResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        refresh=refresh,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    refresh: GetAdsAdQualityRefresh | Unset = UNSET,
) -> Error | GetAdsAdQualityResponse200 | None:
    """Ad quality — Limited Ad Serving, weak ads and their rewrites (za-150, za-162..165).

     Gated on `ads.view`. Reads the account (three bounded queries) and spends nothing; the rewrite
    itself runs in the connection's daily audit under the customer's `ads` mode. `limited_serving` is
    read from what the network's API gives (ads approved-limited, a limited-serving policy topic, a
    first spend inside 90 days) with the brand-clarity checks and the fix list. `weak_ads` lists every
    enabled responsive search ad the network rates POOR or AVERAGE, or that a guard refuses (brand not
    pinned in headline 1, another company's name, "free" for a software advertiser, generic-only lines,
    two lines that say the same thing or pins beyond the brand — za-334), with the rewrite's own score
    and its reasons when it cannot reach GOOD, and `google_says`: Google's own action items for the ad.
    The rewrite shown (and the one the audit sends) also takes Google's own suggested lines for the ad
    group (its `RESPONSIVE_SEARCH_AD_ASSET` / `…_IMPROVE_AD_STRENGTH` / `RESPONSIVE_SEARCH_AD`
    recommendations, one more bounded read) through the same checks. Cached 10 minutes per connection;
    `refresh=1` reads again. A Microsoft connection answers `supported: false`. A read that failed
    returns `report: null` with `failure` (a `VendorFailure`).

    Args:
        connection_id (UUID):
        refresh (GetAdsAdQualityRefresh | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsAdQualityResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            refresh=refresh,
        )
    ).parsed
