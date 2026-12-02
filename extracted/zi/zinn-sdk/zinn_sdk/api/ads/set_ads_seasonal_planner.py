from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_seasonal_planner import AdsSeasonalPlanner
from ...models.error import Error
from ...models.set_ads_seasonal_planner_body import SetAdsSeasonalPlannerBody
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: SetAdsSeasonalPlannerBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/ads/connections/{connection_id}/seasonal".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsSeasonalPlanner | Error | None:
    if response.status_code == 200:
        response_200 = AdsSeasonalPlanner.from_dict(response.json())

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
) -> Response[AdsSeasonalPlanner | Error]:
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
    body: SetAdsSeasonalPlannerBody,
) -> Response[AdsSeasonalPlanner | Error]:
    """Edit the seasonal planner's thresholds or mode, or reset them to Recommended.

     Gated on `ads.manage`; audit action `ads.seasonal_settings`. `settings` keys: `peak_pct`,
    `quiet_pct`, `lead_days`, `budget_max_pct`, `min_history_months`, `min_clicks`, `bid_days`,
    `bid_min_change_pct`, `bid_min_conversions`; `null` sets one back to Recommended. `mode` `suggest`
    or `off`. `reset: true` sets every one back to Recommended. A value outside its bounds is refused
    `refusal.adsconnect.badSeasonalSetting`.

    Args:
        connection_id (UUID):
        body (SetAdsSeasonalPlannerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsSeasonalPlanner | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SetAdsSeasonalPlannerBody,
) -> AdsSeasonalPlanner | Error | None:
    """Edit the seasonal planner's thresholds or mode, or reset them to Recommended.

     Gated on `ads.manage`; audit action `ads.seasonal_settings`. `settings` keys: `peak_pct`,
    `quiet_pct`, `lead_days`, `budget_max_pct`, `min_history_months`, `min_clicks`, `bid_days`,
    `bid_min_change_pct`, `bid_min_conversions`; `null` sets one back to Recommended. `mode` `suggest`
    or `off`. `reset: true` sets every one back to Recommended. A value outside its bounds is refused
    `refusal.adsconnect.badSeasonalSetting`.

    Args:
        connection_id (UUID):
        body (SetAdsSeasonalPlannerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsSeasonalPlanner | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SetAdsSeasonalPlannerBody,
) -> Response[AdsSeasonalPlanner | Error]:
    """Edit the seasonal planner's thresholds or mode, or reset them to Recommended.

     Gated on `ads.manage`; audit action `ads.seasonal_settings`. `settings` keys: `peak_pct`,
    `quiet_pct`, `lead_days`, `budget_max_pct`, `min_history_months`, `min_clicks`, `bid_days`,
    `bid_min_change_pct`, `bid_min_conversions`; `null` sets one back to Recommended. `mode` `suggest`
    or `off`. `reset: true` sets every one back to Recommended. A value outside its bounds is refused
    `refusal.adsconnect.badSeasonalSetting`.

    Args:
        connection_id (UUID):
        body (SetAdsSeasonalPlannerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsSeasonalPlanner | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SetAdsSeasonalPlannerBody,
) -> AdsSeasonalPlanner | Error | None:
    """Edit the seasonal planner's thresholds or mode, or reset them to Recommended.

     Gated on `ads.manage`; audit action `ads.seasonal_settings`. `settings` keys: `peak_pct`,
    `quiet_pct`, `lead_days`, `budget_max_pct`, `min_history_months`, `min_clicks`, `bid_days`,
    `bid_min_change_pct`, `bid_min_conversions`; `null` sets one back to Recommended. `mode` `suggest`
    or `off`. `reset: true` sets every one back to Recommended. A value outside its bounds is refused
    `refusal.adsconnect.badSeasonalSetting`.

    Args:
        connection_id (UUID):
        body (SetAdsSeasonalPlannerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsSeasonalPlanner | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
