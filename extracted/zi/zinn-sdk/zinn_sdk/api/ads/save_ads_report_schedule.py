from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_report_schedule_input import AdsReportScheduleInput
from ...models.error import Error
from ...models.save_ads_report_schedule_response_200 import SaveAdsReportScheduleResponse200
from ...models.save_ads_report_schedule_response_201 import SaveAdsReportScheduleResponse201
from ...types import Response


def _get_kwargs(
    *,
    body: AdsReportScheduleInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/report/schedules",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SaveAdsReportScheduleResponse200 | SaveAdsReportScheduleResponse201 | None:
    if response.status_code == 200:
        response_200 = SaveAdsReportScheduleResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = SaveAdsReportScheduleResponse201.from_dict(response.json())

        return response_201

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
) -> Response[Error | SaveAdsReportScheduleResponse200 | SaveAdsReportScheduleResponse201]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdsReportScheduleInput,
) -> Response[Error | SaveAdsReportScheduleResponse200 | SaveAdsReportScheduleResponse201]:
    """Create or replace a client's weekly or monthly PDF report (za-200).

     Gated on `ads.manage`; audit action `ads.report_schedule.save`. One schedule per client organisation
    and cadence: posting the same cadence again replaces it (200), a new one answers 201. Weekly reports
    are sent on Monday at 06:00 UTC, monthly ones on the 1st at 06:00 UTC, by a Temporal workflow. A bad
    field answers `422 badLimit` naming it.

    Args:
        body (AdsReportScheduleInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SaveAdsReportScheduleResponse200 | SaveAdsReportScheduleResponse201]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: AdsReportScheduleInput,
) -> Error | SaveAdsReportScheduleResponse200 | SaveAdsReportScheduleResponse201 | None:
    """Create or replace a client's weekly or monthly PDF report (za-200).

     Gated on `ads.manage`; audit action `ads.report_schedule.save`. One schedule per client organisation
    and cadence: posting the same cadence again replaces it (200), a new one answers 201. Weekly reports
    are sent on Monday at 06:00 UTC, monthly ones on the 1st at 06:00 UTC, by a Temporal workflow. A bad
    field answers `422 badLimit` naming it.

    Args:
        body (AdsReportScheduleInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SaveAdsReportScheduleResponse200 | SaveAdsReportScheduleResponse201
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdsReportScheduleInput,
) -> Response[Error | SaveAdsReportScheduleResponse200 | SaveAdsReportScheduleResponse201]:
    """Create or replace a client's weekly or monthly PDF report (za-200).

     Gated on `ads.manage`; audit action `ads.report_schedule.save`. One schedule per client organisation
    and cadence: posting the same cadence again replaces it (200), a new one answers 201. Weekly reports
    are sent on Monday at 06:00 UTC, monthly ones on the 1st at 06:00 UTC, by a Temporal workflow. A bad
    field answers `422 badLimit` naming it.

    Args:
        body (AdsReportScheduleInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SaveAdsReportScheduleResponse200 | SaveAdsReportScheduleResponse201]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AdsReportScheduleInput,
) -> Error | SaveAdsReportScheduleResponse200 | SaveAdsReportScheduleResponse201 | None:
    """Create or replace a client's weekly or monthly PDF report (za-200).

     Gated on `ads.manage`; audit action `ads.report_schedule.save`. One schedule per client organisation
    and cadence: posting the same cadence again replaces it (200), a new one answers 201. Weekly reports
    are sent on Monday at 06:00 UTC, monthly ones on the 1st at 06:00 UTC, by a Temporal workflow. A bad
    field answers `422 badLimit` naming it.

    Args:
        body (AdsReportScheduleInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SaveAdsReportScheduleResponse200 | SaveAdsReportScheduleResponse201
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
