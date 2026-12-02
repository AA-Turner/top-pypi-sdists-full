from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_placement_goal_input import AdsPlacementGoalInput
from ...models.error import Error
from ...models.set_ads_placement_goal_response_200 import SetAdsPlacementGoalResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    campaign_id: str,
    *,
    body: AdsPlacementGoalInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/ads/connections/{connection_id}/placement-goals/{campaign_id}".format(
            connection_id=quote(str(connection_id), safe=""),
            campaign_id=quote(str(campaign_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SetAdsPlacementGoalResponse200 | None:
    if response.status_code == 200:
        response_200 = SetAdsPlacementGoalResponse200.from_dict(response.json())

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
) -> Response[Error | SetAdsPlacementGoalResponse200]:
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
    body: AdsPlacementGoalInput,
) -> Response[Error | SetAdsPlacementGoalResponse200]:
    """Set a campaign's top-of-page goal — it sends nothing to the ad account (za-187).

     Gated on `ads.manage`; audit action `ads.placement_goal_set`. Replaces the campaign's goal; the
    account's audit starts at once so it is measured today. A goal is a target, never a change: below
    target the audit proposes its fixes as one finding a person applies (approve-first, each with its
    Undo). `422 badPick` names the field that is missing or wrong; `404` for a Search campaign the daily
    audit has not read.

    Args:
        connection_id (UUID):
        campaign_id (str):
        body (AdsPlacementGoalInput): A campaign's top-of-page goal (za-187, docs/1006 §47). Money
            is integer micros of the account's currency (§2.8); 0 leaves it to Zinn® Ads to price from
            the network's own top-of-page bid estimates.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SetAdsPlacementGoalResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        campaign_id=campaign_id,
        body=body,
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
    body: AdsPlacementGoalInput,
) -> Error | SetAdsPlacementGoalResponse200 | None:
    """Set a campaign's top-of-page goal — it sends nothing to the ad account (za-187).

     Gated on `ads.manage`; audit action `ads.placement_goal_set`. Replaces the campaign's goal; the
    account's audit starts at once so it is measured today. A goal is a target, never a change: below
    target the audit proposes its fixes as one finding a person applies (approve-first, each with its
    Undo). `422 badPick` names the field that is missing or wrong; `404` for a Search campaign the daily
    audit has not read.

    Args:
        connection_id (UUID):
        campaign_id (str):
        body (AdsPlacementGoalInput): A campaign's top-of-page goal (za-187, docs/1006 §47). Money
            is integer micros of the account's currency (§2.8); 0 leaves it to Zinn® Ads to price from
            the network's own top-of-page bid estimates.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SetAdsPlacementGoalResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        campaign_id=campaign_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    campaign_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdsPlacementGoalInput,
) -> Response[Error | SetAdsPlacementGoalResponse200]:
    """Set a campaign's top-of-page goal — it sends nothing to the ad account (za-187).

     Gated on `ads.manage`; audit action `ads.placement_goal_set`. Replaces the campaign's goal; the
    account's audit starts at once so it is measured today. A goal is a target, never a change: below
    target the audit proposes its fixes as one finding a person applies (approve-first, each with its
    Undo). `422 badPick` names the field that is missing or wrong; `404` for a Search campaign the daily
    audit has not read.

    Args:
        connection_id (UUID):
        campaign_id (str):
        body (AdsPlacementGoalInput): A campaign's top-of-page goal (za-187, docs/1006 §47). Money
            is integer micros of the account's currency (§2.8); 0 leaves it to Zinn® Ads to price from
            the network's own top-of-page bid estimates.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SetAdsPlacementGoalResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        campaign_id=campaign_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    campaign_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdsPlacementGoalInput,
) -> Error | SetAdsPlacementGoalResponse200 | None:
    """Set a campaign's top-of-page goal — it sends nothing to the ad account (za-187).

     Gated on `ads.manage`; audit action `ads.placement_goal_set`. Replaces the campaign's goal; the
    account's audit starts at once so it is measured today. A goal is a target, never a change: below
    target the audit proposes its fixes as one finding a person applies (approve-first, each with its
    Undo). `422 badPick` names the field that is missing or wrong; `404` for a Search campaign the daily
    audit has not read.

    Args:
        connection_id (UUID):
        campaign_id (str):
        body (AdsPlacementGoalInput): A campaign's top-of-page goal (za-187, docs/1006 §47). Money
            is integer micros of the account's currency (§2.8); 0 leaves it to Zinn® Ads to price from
            the network's own top-of-page bid estimates.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SetAdsPlacementGoalResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            campaign_id=campaign_id,
            client=client,
            body=body,
        )
    ).parsed
