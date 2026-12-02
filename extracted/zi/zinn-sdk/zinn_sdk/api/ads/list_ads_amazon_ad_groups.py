from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_ads_amazon_ad_groups_response_200 import ListAdsAmazonAdGroupsResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    campaign_id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/amazon/campaigns/{campaign_id}/ad-groups".format(
            connection_id=quote(str(connection_id), safe=""),
            campaign_id=quote(str(campaign_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdsAmazonAdGroupsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdsAmazonAdGroupsResponse200.from_dict(response.json())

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
) -> Response[Error | ListAdsAmazonAdGroupsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    campaign_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAdsAmazonAdGroupsResponse200]:
    """One Amazon Ads campaign's ad groups with their default bids and keyword bids (AMZBIDS).

     Gated on `ads.view`. Read from Amazon now (`/sp/adGroups/list` and `/sp/keywords/list`, every page):
    each enabled or paused ad group with its default bid, and each keyword in it with its own bid
    (`null`: the keyword bids its ad group's default). Refusals (`422`): `amazonOnly`,
    `amazonNoSuchCampaign`, `amazonReadFailed`, `needsReconnect`.

    Args:
        connection_id (UUID):
        campaign_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsAmazonAdGroupsResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        campaign_id=campaign_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    campaign_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListAdsAmazonAdGroupsResponse200 | None:
    """One Amazon Ads campaign's ad groups with their default bids and keyword bids (AMZBIDS).

     Gated on `ads.view`. Read from Amazon now (`/sp/adGroups/list` and `/sp/keywords/list`, every page):
    each enabled or paused ad group with its default bid, and each keyword in it with its own bid
    (`null`: the keyword bids its ad group's default). Refusals (`422`): `amazonOnly`,
    `amazonNoSuchCampaign`, `amazonReadFailed`, `needsReconnect`.

    Args:
        connection_id (UUID):
        campaign_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsAmazonAdGroupsResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        campaign_id=campaign_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    campaign_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAdsAmazonAdGroupsResponse200]:
    """One Amazon Ads campaign's ad groups with their default bids and keyword bids (AMZBIDS).

     Gated on `ads.view`. Read from Amazon now (`/sp/adGroups/list` and `/sp/keywords/list`, every page):
    each enabled or paused ad group with its default bid, and each keyword in it with its own bid
    (`null`: the keyword bids its ad group's default). Refusals (`422`): `amazonOnly`,
    `amazonNoSuchCampaign`, `amazonReadFailed`, `needsReconnect`.

    Args:
        connection_id (UUID):
        campaign_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsAmazonAdGroupsResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        campaign_id=campaign_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    campaign_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListAdsAmazonAdGroupsResponse200 | None:
    """One Amazon Ads campaign's ad groups with their default bids and keyword bids (AMZBIDS).

     Gated on `ads.view`. Read from Amazon now (`/sp/adGroups/list` and `/sp/keywords/list`, every page):
    each enabled or paused ad group with its default bid, and each keyword in it with its own bid
    (`null`: the keyword bids its ad group's default). Refusals (`422`): `amazonOnly`,
    `amazonNoSuchCampaign`, `amazonReadFailed`, `needsReconnect`.

    Args:
        connection_id (UUID):
        campaign_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsAmazonAdGroupsResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            campaign_id=campaign_id,
            client=client,
        )
    ).parsed
