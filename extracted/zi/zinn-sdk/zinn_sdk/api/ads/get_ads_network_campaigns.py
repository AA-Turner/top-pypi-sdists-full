from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_ads_network_campaigns_response_200 import GetAdsNetworkCampaignsResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/network-campaigns".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetAdsNetworkCampaignsResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAdsNetworkCampaignsResponse200.from_dict(response.json())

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
) -> Response[Error | GetAdsNetworkCampaignsResponse200]:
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
) -> Response[Error | GetAdsNetworkCampaignsResponse200]:
    """Any campaign-feed network account's campaigns and spend over the last 30 days (za-54).

     Gated on `ads.view`. The same stored reading as `getAdsMetaCampaigns`, for every network whose
    registry row is a campaign feed (`campaign_feed` in `listAdsNetworks`). `reading` is `null` until
    the first read finishes; a failed read carries `failure` (the §2.57 class). A connection on a
    network that is not a campaign feed is a `422` `refusal.adsconnect.campaignsNotOnNetwork` (FIX13). A
    network whose report is built asynchronously (Amazon Ads, za-45) stores nothing while the report is
    being built, so `reading` stays at the previous reading (or `null`); a report Amazon fails is
    `reportFailed`, and one still not ready after 6 hours is `reportNotReady`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsNetworkCampaignsResponse200]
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
) -> Error | GetAdsNetworkCampaignsResponse200 | None:
    """Any campaign-feed network account's campaigns and spend over the last 30 days (za-54).

     Gated on `ads.view`. The same stored reading as `getAdsMetaCampaigns`, for every network whose
    registry row is a campaign feed (`campaign_feed` in `listAdsNetworks`). `reading` is `null` until
    the first read finishes; a failed read carries `failure` (the §2.57 class). A connection on a
    network that is not a campaign feed is a `422` `refusal.adsconnect.campaignsNotOnNetwork` (FIX13). A
    network whose report is built asynchronously (Amazon Ads, za-45) stores nothing while the report is
    being built, so `reading` stays at the previous reading (or `null`); a report Amazon fails is
    `reportFailed`, and one still not ready after 6 hours is `reportNotReady`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsNetworkCampaignsResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetAdsNetworkCampaignsResponse200]:
    """Any campaign-feed network account's campaigns and spend over the last 30 days (za-54).

     Gated on `ads.view`. The same stored reading as `getAdsMetaCampaigns`, for every network whose
    registry row is a campaign feed (`campaign_feed` in `listAdsNetworks`). `reading` is `null` until
    the first read finishes; a failed read carries `failure` (the §2.57 class). A connection on a
    network that is not a campaign feed is a `422` `refusal.adsconnect.campaignsNotOnNetwork` (FIX13). A
    network whose report is built asynchronously (Amazon Ads, za-45) stores nothing while the report is
    being built, so `reading` stays at the previous reading (or `null`); a report Amazon fails is
    `reportFailed`, and one still not ready after 6 hours is `reportNotReady`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsNetworkCampaignsResponse200]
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
) -> Error | GetAdsNetworkCampaignsResponse200 | None:
    """Any campaign-feed network account's campaigns and spend over the last 30 days (za-54).

     Gated on `ads.view`. The same stored reading as `getAdsMetaCampaigns`, for every network whose
    registry row is a campaign feed (`campaign_feed` in `listAdsNetworks`). `reading` is `null` until
    the first read finishes; a failed read carries `failure` (the §2.57 class). A connection on a
    network that is not a campaign feed is a `422` `refusal.adsconnect.campaignsNotOnNetwork` (FIX13). A
    network whose report is built asynchronously (Amazon Ads, za-45) stores nothing while the report is
    being built, so `reading` stays at the previous reading (or `null`); a report Amazon fails is
    `reportFailed`, and one still not ready after 6 hours is `reportNotReady`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsNetworkCampaignsResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
