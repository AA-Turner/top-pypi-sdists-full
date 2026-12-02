from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_amazon_bid_request import AdsAmazonBidRequest
from ...models.ads_change import AdsChange
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    campaign_id: str,
    ad_group_id: str,
    *,
    body: AdsAmazonBidRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/amazon/campaigns/{campaign_id}/ad-groups/{ad_group_id}/bid".format(
            connection_id=quote(str(connection_id), safe=""),
            campaign_id=quote(str(campaign_id), safe=""),
            ad_group_id=quote(str(ad_group_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsChange | Error | None:
    if response.status_code == 202:
        response_202 = AdsChange.from_dict(response.json())

        return response_202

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdsChange | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    campaign_id: str,
    ad_group_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdsAmazonBidRequest,
) -> Response[AdsChange | Error]:
    """Change an Amazon Ads ad group's default bid — the click is the approval (AMZBIDS).

     Gated on `ads.manage`; audit action `ads.amazon_bid_set`. Read from Amazon first, proposed as a
    `bids` change and approved in one step, sent once through the gate with a 30-day Undo that puts the
    default bid Amazon held back. Refusals (`422`): `amazonOnly`, `amazonBadBid`,
    `amazonNoSuchCampaign`, `amazonNoSuchAdGroup`, `amazonBidUnchanged`, `amazonStepTooBig`,
    `amazonBidOverBudget` (a bid above the campaign's daily budget), `amazonWritesOff`,
    `notInGoodStanding`, `amazonReadFailed`, `needsReconnect`.

    Args:
        connection_id (UUID):
        campaign_id (str):
        ad_group_id (str):
        body (AdsAmazonBidRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsChange | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        campaign_id=campaign_id,
        ad_group_id=ad_group_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    campaign_id: str,
    ad_group_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdsAmazonBidRequest,
) -> AdsChange | Error | None:
    """Change an Amazon Ads ad group's default bid — the click is the approval (AMZBIDS).

     Gated on `ads.manage`; audit action `ads.amazon_bid_set`. Read from Amazon first, proposed as a
    `bids` change and approved in one step, sent once through the gate with a 30-day Undo that puts the
    default bid Amazon held back. Refusals (`422`): `amazonOnly`, `amazonBadBid`,
    `amazonNoSuchCampaign`, `amazonNoSuchAdGroup`, `amazonBidUnchanged`, `amazonStepTooBig`,
    `amazonBidOverBudget` (a bid above the campaign's daily budget), `amazonWritesOff`,
    `notInGoodStanding`, `amazonReadFailed`, `needsReconnect`.

    Args:
        connection_id (UUID):
        campaign_id (str):
        ad_group_id (str):
        body (AdsAmazonBidRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsChange | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        campaign_id=campaign_id,
        ad_group_id=ad_group_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    campaign_id: str,
    ad_group_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdsAmazonBidRequest,
) -> Response[AdsChange | Error]:
    """Change an Amazon Ads ad group's default bid — the click is the approval (AMZBIDS).

     Gated on `ads.manage`; audit action `ads.amazon_bid_set`. Read from Amazon first, proposed as a
    `bids` change and approved in one step, sent once through the gate with a 30-day Undo that puts the
    default bid Amazon held back. Refusals (`422`): `amazonOnly`, `amazonBadBid`,
    `amazonNoSuchCampaign`, `amazonNoSuchAdGroup`, `amazonBidUnchanged`, `amazonStepTooBig`,
    `amazonBidOverBudget` (a bid above the campaign's daily budget), `amazonWritesOff`,
    `notInGoodStanding`, `amazonReadFailed`, `needsReconnect`.

    Args:
        connection_id (UUID):
        campaign_id (str):
        ad_group_id (str):
        body (AdsAmazonBidRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsChange | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        campaign_id=campaign_id,
        ad_group_id=ad_group_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    campaign_id: str,
    ad_group_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdsAmazonBidRequest,
) -> AdsChange | Error | None:
    """Change an Amazon Ads ad group's default bid — the click is the approval (AMZBIDS).

     Gated on `ads.manage`; audit action `ads.amazon_bid_set`. Read from Amazon first, proposed as a
    `bids` change and approved in one step, sent once through the gate with a 30-day Undo that puts the
    default bid Amazon held back. Refusals (`422`): `amazonOnly`, `amazonBadBid`,
    `amazonNoSuchCampaign`, `amazonNoSuchAdGroup`, `amazonBidUnchanged`, `amazonStepTooBig`,
    `amazonBidOverBudget` (a bid above the campaign's daily budget), `amazonWritesOff`,
    `notInGoodStanding`, `amazonReadFailed`, `needsReconnect`.

    Args:
        connection_id (UUID):
        campaign_id (str):
        ad_group_id (str):
        body (AdsAmazonBidRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsChange | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            campaign_id=campaign_id,
            ad_group_id=ad_group_id,
            client=client,
            body=body,
        )
    ).parsed
