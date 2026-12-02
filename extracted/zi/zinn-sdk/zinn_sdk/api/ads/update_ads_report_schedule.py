from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.update_ads_report_schedule_body import UpdateAdsReportScheduleBody
from ...models.update_ads_report_schedule_response_200 import UpdateAdsReportScheduleResponse200
from ...types import Response


def _get_kwargs(
    schedule_id: UUID,
    *,
    body: UpdateAdsReportScheduleBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/ads/report/schedules/{schedule_id}".format(
            schedule_id=quote(str(schedule_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UpdateAdsReportScheduleResponse200 | None:
    if response.status_code == 200:
        response_200 = UpdateAdsReportScheduleResponse200.from_dict(response.json())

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
) -> Response[Error | UpdateAdsReportScheduleResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    schedule_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateAdsReportScheduleBody,
) -> Response[Error | UpdateAdsReportScheduleResponse200]:
    """Change a scheduled report's recipients, language, window or on/off (za-200).

     Gated on `ads.manage`; audit action `ads.report_schedule.save`.

    Args:
        schedule_id (UUID):
        body (UpdateAdsReportScheduleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateAdsReportScheduleResponse200]
    """

    kwargs = _get_kwargs(
        schedule_id=schedule_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    schedule_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateAdsReportScheduleBody,
) -> Error | UpdateAdsReportScheduleResponse200 | None:
    """Change a scheduled report's recipients, language, window or on/off (za-200).

     Gated on `ads.manage`; audit action `ads.report_schedule.save`.

    Args:
        schedule_id (UUID):
        body (UpdateAdsReportScheduleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateAdsReportScheduleResponse200
    """

    return sync_detailed(
        schedule_id=schedule_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    schedule_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateAdsReportScheduleBody,
) -> Response[Error | UpdateAdsReportScheduleResponse200]:
    """Change a scheduled report's recipients, language, window or on/off (za-200).

     Gated on `ads.manage`; audit action `ads.report_schedule.save`.

    Args:
        schedule_id (UUID):
        body (UpdateAdsReportScheduleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateAdsReportScheduleResponse200]
    """

    kwargs = _get_kwargs(
        schedule_id=schedule_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    schedule_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateAdsReportScheduleBody,
) -> Error | UpdateAdsReportScheduleResponse200 | None:
    """Change a scheduled report's recipients, language, window or on/off (za-200).

     Gated on `ads.manage`; audit action `ads.report_schedule.save`.

    Args:
        schedule_id (UUID):
        body (UpdateAdsReportScheduleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateAdsReportScheduleResponse200
    """

    return (
        await asyncio_detailed(
            schedule_id=schedule_id,
            client=client,
            body=body,
        )
    ).parsed
