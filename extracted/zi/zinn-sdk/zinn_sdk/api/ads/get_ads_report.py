from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_ads_report_days import GetAdsReportDays
from ...models.get_ads_report_response_200 import GetAdsReportResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    days: GetAdsReportDays | Unset = GetAdsReportDays.VALUE_30,
    connection_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_days: int | Unset = UNSET
    if not isinstance(days, Unset):
        json_days = days.value

    params["days"] = json_days

    json_connection_id: str | Unset = UNSET
    if not isinstance(connection_id, Unset):
        json_connection_id = str(connection_id)
    params["connection_id"] = json_connection_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/report",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetAdsReportResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAdsReportResponse200.from_dict(response.json())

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
) -> Response[Error | GetAdsReportResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    days: GetAdsReportDays | Unset = GetAdsReportDays.VALUE_30,
    connection_id: UUID | Unset = UNSET,
) -> Response[Error | GetAdsReportResponse200]:
    """Reporting per ad account and per agency client (za-23).

     Gated on `ads.view`. Every connected ad account in the organisations the person can view — for an
    agency its own organisation and every client organisation below it — with spend, clicks,
    impressions, conversions, conversion value and ROAS over the last `days` days, the fraud the click
    shield blocked (exclusions added, their clicks and measured cost), the invalid-activity credit
    recovered, and what the autopilot changed (applied in the window, waiting now). `clients` totals the
    accounts per client organisation, one row PER CURRENCY (money is never summed across currencies).
    `org_id` narrows to that organisation and its clients. `connection_id` adds `detail`: that account's
    figures by campaign, product and country. Stored rows only (the daily audit's figures) — never a
    network call in the request. Spend and value are micros of the account currency; conversions are
    thousandths; ROAS is basis points (10000 = 1x, `null` with no spend); shield figures are minor
    units.

    Args:
        org_id (UUID | Unset):
        days (GetAdsReportDays | Unset):  Default: GetAdsReportDays.VALUE_30.
        connection_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsReportResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        days=days,
        connection_id=connection_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    days: GetAdsReportDays | Unset = GetAdsReportDays.VALUE_30,
    connection_id: UUID | Unset = UNSET,
) -> Error | GetAdsReportResponse200 | None:
    """Reporting per ad account and per agency client (za-23).

     Gated on `ads.view`. Every connected ad account in the organisations the person can view — for an
    agency its own organisation and every client organisation below it — with spend, clicks,
    impressions, conversions, conversion value and ROAS over the last `days` days, the fraud the click
    shield blocked (exclusions added, their clicks and measured cost), the invalid-activity credit
    recovered, and what the autopilot changed (applied in the window, waiting now). `clients` totals the
    accounts per client organisation, one row PER CURRENCY (money is never summed across currencies).
    `org_id` narrows to that organisation and its clients. `connection_id` adds `detail`: that account's
    figures by campaign, product and country. Stored rows only (the daily audit's figures) — never a
    network call in the request. Spend and value are micros of the account currency; conversions are
    thousandths; ROAS is basis points (10000 = 1x, `null` with no spend); shield figures are minor
    units.

    Args:
        org_id (UUID | Unset):
        days (GetAdsReportDays | Unset):  Default: GetAdsReportDays.VALUE_30.
        connection_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsReportResponse200
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        days=days,
        connection_id=connection_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    days: GetAdsReportDays | Unset = GetAdsReportDays.VALUE_30,
    connection_id: UUID | Unset = UNSET,
) -> Response[Error | GetAdsReportResponse200]:
    """Reporting per ad account and per agency client (za-23).

     Gated on `ads.view`. Every connected ad account in the organisations the person can view — for an
    agency its own organisation and every client organisation below it — with spend, clicks,
    impressions, conversions, conversion value and ROAS over the last `days` days, the fraud the click
    shield blocked (exclusions added, their clicks and measured cost), the invalid-activity credit
    recovered, and what the autopilot changed (applied in the window, waiting now). `clients` totals the
    accounts per client organisation, one row PER CURRENCY (money is never summed across currencies).
    `org_id` narrows to that organisation and its clients. `connection_id` adds `detail`: that account's
    figures by campaign, product and country. Stored rows only (the daily audit's figures) — never a
    network call in the request. Spend and value are micros of the account currency; conversions are
    thousandths; ROAS is basis points (10000 = 1x, `null` with no spend); shield figures are minor
    units.

    Args:
        org_id (UUID | Unset):
        days (GetAdsReportDays | Unset):  Default: GetAdsReportDays.VALUE_30.
        connection_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsReportResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        days=days,
        connection_id=connection_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    days: GetAdsReportDays | Unset = GetAdsReportDays.VALUE_30,
    connection_id: UUID | Unset = UNSET,
) -> Error | GetAdsReportResponse200 | None:
    """Reporting per ad account and per agency client (za-23).

     Gated on `ads.view`. Every connected ad account in the organisations the person can view — for an
    agency its own organisation and every client organisation below it — with spend, clicks,
    impressions, conversions, conversion value and ROAS over the last `days` days, the fraud the click
    shield blocked (exclusions added, their clicks and measured cost), the invalid-activity credit
    recovered, and what the autopilot changed (applied in the window, waiting now). `clients` totals the
    accounts per client organisation, one row PER CURRENCY (money is never summed across currencies).
    `org_id` narrows to that organisation and its clients. `connection_id` adds `detail`: that account's
    figures by campaign, product and country. Stored rows only (the daily audit's figures) — never a
    network call in the request. Spend and value are micros of the account currency; conversions are
    thousandths; ROAS is basis points (10000 = 1x, `null` with no spend); shield figures are minor
    units.

    Args:
        org_id (UUID | Unset):
        days (GetAdsReportDays | Unset):  Default: GetAdsReportDays.VALUE_30.
        connection_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsReportResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            days=days,
            connection_id=connection_id,
        )
    ).parsed
