from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_ads_report_pdf_days import GetAdsReportPdfDays
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    days: GetAdsReportPdfDays | Unset = GetAdsReportPdfDays.VALUE_30,
    locale: str | Unset = "en",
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

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/report/pdf",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | None:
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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error]:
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
    days: GetAdsReportPdfDays | Unset = GetAdsReportPdfDays.VALUE_30,
    locale: str | Unset = "en",
) -> Response[Error]:
    """One client's white-label advertising report as a PDF (za-200).

     Gated on `ads.view`. The same document a scheduled report e-mails: the client organisation's figures
    (and its sub-organisations') over the last `days` days, under the brand that organisation renders
    under (the agency's white label), in `locale` (any of the 58 platform languages; Arabic and Hebrew
    right to left). Stored rows only. Throttled per caller (`ads_report_render`, 300 per hour) on top of
    the account limits.

    Args:
        org_id (UUID | Unset):
        days (GetAdsReportPdfDays | Unset):  Default: GetAdsReportPdfDays.VALUE_30.
        locale (str | Unset):  Default: 'en'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        days=days,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    days: GetAdsReportPdfDays | Unset = GetAdsReportPdfDays.VALUE_30,
    locale: str | Unset = "en",
) -> Error | None:
    """One client's white-label advertising report as a PDF (za-200).

     Gated on `ads.view`. The same document a scheduled report e-mails: the client organisation's figures
    (and its sub-organisations') over the last `days` days, under the brand that organisation renders
    under (the agency's white label), in `locale` (any of the 58 platform languages; Arabic and Hebrew
    right to left). Stored rows only. Throttled per caller (`ads_report_render`, 300 per hour) on top of
    the account limits.

    Args:
        org_id (UUID | Unset):
        days (GetAdsReportPdfDays | Unset):  Default: GetAdsReportPdfDays.VALUE_30.
        locale (str | Unset):  Default: 'en'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        days=days,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    days: GetAdsReportPdfDays | Unset = GetAdsReportPdfDays.VALUE_30,
    locale: str | Unset = "en",
) -> Response[Error]:
    """One client's white-label advertising report as a PDF (za-200).

     Gated on `ads.view`. The same document a scheduled report e-mails: the client organisation's figures
    (and its sub-organisations') over the last `days` days, under the brand that organisation renders
    under (the agency's white label), in `locale` (any of the 58 platform languages; Arabic and Hebrew
    right to left). Stored rows only. Throttled per caller (`ads_report_render`, 300 per hour) on top of
    the account limits.

    Args:
        org_id (UUID | Unset):
        days (GetAdsReportPdfDays | Unset):  Default: GetAdsReportPdfDays.VALUE_30.
        locale (str | Unset):  Default: 'en'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        days=days,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    days: GetAdsReportPdfDays | Unset = GetAdsReportPdfDays.VALUE_30,
    locale: str | Unset = "en",
) -> Error | None:
    """One client's white-label advertising report as a PDF (za-200).

     Gated on `ads.view`. The same document a scheduled report e-mails: the client organisation's figures
    (and its sub-organisations') over the last `days` days, under the brand that organisation renders
    under (the agency's white label), in `locale` (any of the 58 platform languages; Arabic and Hebrew
    right to left). Stored rows only. Throttled per caller (`ads_report_render`, 300 per hour) on top of
    the account limits.

    Args:
        org_id (UUID | Unset):
        days (GetAdsReportPdfDays | Unset):  Default: GetAdsReportPdfDays.VALUE_30.
        locale (str | Unset):  Default: 'en'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            days=days,
            locale=locale,
        )
    ).parsed
