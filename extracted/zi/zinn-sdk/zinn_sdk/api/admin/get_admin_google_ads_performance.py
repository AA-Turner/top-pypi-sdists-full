from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_google_ads_performance_envelope import AdminGoogleAdsPerformanceEnvelope
from ...models.error import Error
from ...models.get_admin_google_ads_performance_days import GetAdminGoogleAdsPerformanceDays
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    days: GetAdminGoogleAdsPerformanceDays | Unset = GetAdminGoogleAdsPerformanceDays.VALUE_30,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_days: int | Unset = UNSET
    if not isinstance(days, Unset):
        json_days = days.value

    params["days"] = json_days

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/google-ads/performance",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminGoogleAdsPerformanceEnvelope | Error | None:
    if response.status_code == 200:
        response_200 = AdminGoogleAdsPerformanceEnvelope.from_dict(response.json())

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
) -> Response[AdminGoogleAdsPerformanceEnvelope | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    days: GetAdminGoogleAdsPerformanceDays | Unset = GetAdminGoogleAdsPerformanceDays.VALUE_30,
) -> Response[AdminGoogleAdsPerformanceEnvelope | Error]:
    """Google Ads performance — figures, audit findings, runs and settings.

     docs/1003 §9. Our own advertising account's figures as the daily audit stored them (cost and
    conversion value in integer micros of the account currency; conversions in thousandths): totals, by
    campaign, product and country, search terms and keywords for the chosen window; the owner's short
    `needs_you` list (only a raise above the monthly ceiling, a new kind of campaign, a test verdict to
    keep the higher spend, Google's spend recommendations and a policy problem the audit cannot fix);
    `autopilot` — what the audit changed by itself in the last 14 days, each with `undoable`;
    `information` (no decision needed); `counts` (including the ideas being `watching`, never listed);
    the push `tests`; decisions people made; recent audit runs and the settings. Owner ruling
    2026-10-13, "Full autopilot" (docs/1003 §9.4). Capped lists carry their true `total` or a count.
    Requires `campaigns.view`.

    Args:
        days (GetAdminGoogleAdsPerformanceDays | Unset):  Default:
            GetAdminGoogleAdsPerformanceDays.VALUE_30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminGoogleAdsPerformanceEnvelope | Error]
    """

    kwargs = _get_kwargs(
        days=days,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    days: GetAdminGoogleAdsPerformanceDays | Unset = GetAdminGoogleAdsPerformanceDays.VALUE_30,
) -> AdminGoogleAdsPerformanceEnvelope | Error | None:
    """Google Ads performance — figures, audit findings, runs and settings.

     docs/1003 §9. Our own advertising account's figures as the daily audit stored them (cost and
    conversion value in integer micros of the account currency; conversions in thousandths): totals, by
    campaign, product and country, search terms and keywords for the chosen window; the owner's short
    `needs_you` list (only a raise above the monthly ceiling, a new kind of campaign, a test verdict to
    keep the higher spend, Google's spend recommendations and a policy problem the audit cannot fix);
    `autopilot` — what the audit changed by itself in the last 14 days, each with `undoable`;
    `information` (no decision needed); `counts` (including the ideas being `watching`, never listed);
    the push `tests`; decisions people made; recent audit runs and the settings. Owner ruling
    2026-10-13, "Full autopilot" (docs/1003 §9.4). Capped lists carry their true `total` or a count.
    Requires `campaigns.view`.

    Args:
        days (GetAdminGoogleAdsPerformanceDays | Unset):  Default:
            GetAdminGoogleAdsPerformanceDays.VALUE_30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminGoogleAdsPerformanceEnvelope | Error
    """

    return sync_detailed(
        client=client,
        days=days,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    days: GetAdminGoogleAdsPerformanceDays | Unset = GetAdminGoogleAdsPerformanceDays.VALUE_30,
) -> Response[AdminGoogleAdsPerformanceEnvelope | Error]:
    """Google Ads performance — figures, audit findings, runs and settings.

     docs/1003 §9. Our own advertising account's figures as the daily audit stored them (cost and
    conversion value in integer micros of the account currency; conversions in thousandths): totals, by
    campaign, product and country, search terms and keywords for the chosen window; the owner's short
    `needs_you` list (only a raise above the monthly ceiling, a new kind of campaign, a test verdict to
    keep the higher spend, Google's spend recommendations and a policy problem the audit cannot fix);
    `autopilot` — what the audit changed by itself in the last 14 days, each with `undoable`;
    `information` (no decision needed); `counts` (including the ideas being `watching`, never listed);
    the push `tests`; decisions people made; recent audit runs and the settings. Owner ruling
    2026-10-13, "Full autopilot" (docs/1003 §9.4). Capped lists carry their true `total` or a count.
    Requires `campaigns.view`.

    Args:
        days (GetAdminGoogleAdsPerformanceDays | Unset):  Default:
            GetAdminGoogleAdsPerformanceDays.VALUE_30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminGoogleAdsPerformanceEnvelope | Error]
    """

    kwargs = _get_kwargs(
        days=days,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    days: GetAdminGoogleAdsPerformanceDays | Unset = GetAdminGoogleAdsPerformanceDays.VALUE_30,
) -> AdminGoogleAdsPerformanceEnvelope | Error | None:
    """Google Ads performance — figures, audit findings, runs and settings.

     docs/1003 §9. Our own advertising account's figures as the daily audit stored them (cost and
    conversion value in integer micros of the account currency; conversions in thousandths): totals, by
    campaign, product and country, search terms and keywords for the chosen window; the owner's short
    `needs_you` list (only a raise above the monthly ceiling, a new kind of campaign, a test verdict to
    keep the higher spend, Google's spend recommendations and a policy problem the audit cannot fix);
    `autopilot` — what the audit changed by itself in the last 14 days, each with `undoable`;
    `information` (no decision needed); `counts` (including the ideas being `watching`, never listed);
    the push `tests`; decisions people made; recent audit runs and the settings. Owner ruling
    2026-10-13, "Full autopilot" (docs/1003 §9.4). Capped lists carry their true `total` or a count.
    Requires `campaigns.view`.

    Args:
        days (GetAdminGoogleAdsPerformanceDays | Unset):  Default:
            GetAdminGoogleAdsPerformanceDays.VALUE_30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminGoogleAdsPerformanceEnvelope | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            days=days,
        )
    ).parsed
