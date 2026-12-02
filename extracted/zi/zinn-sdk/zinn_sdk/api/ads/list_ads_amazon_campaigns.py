from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_ads_amazon_campaigns_response_200 import ListAdsAmazonCampaignsResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/amazon/campaigns".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdsAmazonCampaignsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdsAmazonCampaignsResponse200.from_dict(response.json())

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
) -> Response[Error | ListAdsAmazonCampaignsResponse200]:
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
) -> Response[Error | ListAdsAmazonCampaignsResponse200]:
    """An Amazon Ads profile's Sponsored Products campaigns with their daily budgets (AMZBIDS).

     Gated on `ads.view`. Read from Amazon now (`POST /sp/campaigns/list`, every page): each enabled or
    paused Sponsored Products campaign with its state and its daily budget (micros of the profile
    currency; `null` when the campaign's budget is not a daily one). `step_pct` is the most one change
    may move a budget or a bid. Refusals (`422`): `amazonOnly`, `amazonReadFailed` (carries
    `error.failure`, §2.57: `provider_outage` with Amazon Ads' status board, `our_fault` for our own
    4xx), `needsReconnect`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsAmazonCampaignsResponse200]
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
) -> Error | ListAdsAmazonCampaignsResponse200 | None:
    """An Amazon Ads profile's Sponsored Products campaigns with their daily budgets (AMZBIDS).

     Gated on `ads.view`. Read from Amazon now (`POST /sp/campaigns/list`, every page): each enabled or
    paused Sponsored Products campaign with its state and its daily budget (micros of the profile
    currency; `null` when the campaign's budget is not a daily one). `step_pct` is the most one change
    may move a budget or a bid. Refusals (`422`): `amazonOnly`, `amazonReadFailed` (carries
    `error.failure`, §2.57: `provider_outage` with Amazon Ads' status board, `our_fault` for our own
    4xx), `needsReconnect`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsAmazonCampaignsResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAdsAmazonCampaignsResponse200]:
    """An Amazon Ads profile's Sponsored Products campaigns with their daily budgets (AMZBIDS).

     Gated on `ads.view`. Read from Amazon now (`POST /sp/campaigns/list`, every page): each enabled or
    paused Sponsored Products campaign with its state and its daily budget (micros of the profile
    currency; `null` when the campaign's budget is not a daily one). `step_pct` is the most one change
    may move a budget or a bid. Refusals (`422`): `amazonOnly`, `amazonReadFailed` (carries
    `error.failure`, §2.57: `provider_outage` with Amazon Ads' status board, `our_fault` for our own
    4xx), `needsReconnect`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsAmazonCampaignsResponse200]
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
) -> Error | ListAdsAmazonCampaignsResponse200 | None:
    """An Amazon Ads profile's Sponsored Products campaigns with their daily budgets (AMZBIDS).

     Gated on `ads.view`. Read from Amazon now (`POST /sp/campaigns/list`, every page): each enabled or
    paused Sponsored Products campaign with its state and its daily budget (micros of the profile
    currency; `null` when the campaign's budget is not a daily one). `step_pct` is the most one change
    may move a budget or a bid. Refusals (`422`): `amazonOnly`, `amazonReadFailed` (carries
    `error.failure`, §2.57: `provider_outage` with Amazon Ads' status board, `our_fault` for our own
    4xx), `needsReconnect`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsAmazonCampaignsResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
