from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_shield import AdsShield
from ...models.error import Error
from ...models.get_ads_shield_days import GetAdsShieldDays
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    days: GetAdsShieldDays | Unset = GetAdsShieldDays.VALUE_30,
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

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/shield",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsShield | Error | None:
    if response.status_code == 200:
        response_200 = AdsShield.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdsShield | Error]:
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
    days: GetAdsShieldDays | Unset = GetAdsShieldDays.VALUE_30,
) -> Response[AdsShield | Error]:
    """The organisation's click-fraud shield and its totals for a period.

     Gated on `ads.view` (docs/1006 §15). Paid clicks (gclid, msclkid, fbclid, ttclid, li_fat_id, twclid,
    epik) that landed on the organisation's sites hosted by Zinn®, scored from the sites' own access
    logs. `estimated_wasted` is an ESTIMATE in integer minor units — suspected clicks times the
    organisation's own `avg_cpc_minor` — never a refund promise; Google decides what is invalid. The
    shield is free on all Zinn® hosting and on by default. With a connected Google Ads account the
    estimate uses Google's own measured average CPC for the click's keyword (else campaign) that day
    (`estimate_sources`).

    Args:
        org_id (UUID | Unset):
        days (GetAdsShieldDays | Unset):  Default: GetAdsShieldDays.VALUE_30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsShield | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        days=days,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    days: GetAdsShieldDays | Unset = GetAdsShieldDays.VALUE_30,
) -> AdsShield | Error | None:
    """The organisation's click-fraud shield and its totals for a period.

     Gated on `ads.view` (docs/1006 §15). Paid clicks (gclid, msclkid, fbclid, ttclid, li_fat_id, twclid,
    epik) that landed on the organisation's sites hosted by Zinn®, scored from the sites' own access
    logs. `estimated_wasted` is an ESTIMATE in integer minor units — suspected clicks times the
    organisation's own `avg_cpc_minor` — never a refund promise; Google decides what is invalid. The
    shield is free on all Zinn® hosting and on by default. With a connected Google Ads account the
    estimate uses Google's own measured average CPC for the click's keyword (else campaign) that day
    (`estimate_sources`).

    Args:
        org_id (UUID | Unset):
        days (GetAdsShieldDays | Unset):  Default: GetAdsShieldDays.VALUE_30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsShield | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        days=days,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    days: GetAdsShieldDays | Unset = GetAdsShieldDays.VALUE_30,
) -> Response[AdsShield | Error]:
    """The organisation's click-fraud shield and its totals for a period.

     Gated on `ads.view` (docs/1006 §15). Paid clicks (gclid, msclkid, fbclid, ttclid, li_fat_id, twclid,
    epik) that landed on the organisation's sites hosted by Zinn®, scored from the sites' own access
    logs. `estimated_wasted` is an ESTIMATE in integer minor units — suspected clicks times the
    organisation's own `avg_cpc_minor` — never a refund promise; Google decides what is invalid. The
    shield is free on all Zinn® hosting and on by default. With a connected Google Ads account the
    estimate uses Google's own measured average CPC for the click's keyword (else campaign) that day
    (`estimate_sources`).

    Args:
        org_id (UUID | Unset):
        days (GetAdsShieldDays | Unset):  Default: GetAdsShieldDays.VALUE_30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsShield | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        days=days,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    days: GetAdsShieldDays | Unset = GetAdsShieldDays.VALUE_30,
) -> AdsShield | Error | None:
    """The organisation's click-fraud shield and its totals for a period.

     Gated on `ads.view` (docs/1006 §15). Paid clicks (gclid, msclkid, fbclid, ttclid, li_fat_id, twclid,
    epik) that landed on the organisation's sites hosted by Zinn®, scored from the sites' own access
    logs. `estimated_wasted` is an ESTIMATE in integer minor units — suspected clicks times the
    organisation's own `avg_cpc_minor` — never a refund promise; Google decides what is invalid. The
    shield is free on all Zinn® hosting and on by default. With a connected Google Ads account the
    estimate uses Google's own measured average CPC for the click's keyword (else campaign) that day
    (`estimate_sources`).

    Args:
        org_id (UUID | Unset):
        days (GetAdsShieldDays | Unset):  Default: GetAdsShieldDays.VALUE_30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsShield | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            days=days,
        )
    ).parsed
