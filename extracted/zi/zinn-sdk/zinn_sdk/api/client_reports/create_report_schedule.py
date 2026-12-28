from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.report_schedule import ReportSchedule
from ...models.report_schedule_create import ReportScheduleCreate
from ...types import Response


def _get_kwargs(
    *,
    body: ReportScheduleCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/report-schedules",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | ReportSchedule | None:
    if response.status_code == 201:
        response_201 = ReportSchedule.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | ReportSchedule]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReportScheduleCreate,
) -> Response[Error | ReportSchedule]:
    """E-mail a free report about your own sites on a schedule.

     Own-use accounts only (a reseller's client is refused). Up to 10 active schedules per account. An
    address whose owner unsubscribed is refused, unless that person is signed in with it and has
    verified it. The first report is sent the next day. Requires `sites.create`.

    Args:
        body (ReportScheduleCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReportSchedule]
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
    body: ReportScheduleCreate,
) -> Error | ReportSchedule | None:
    """E-mail a free report about your own sites on a schedule.

     Own-use accounts only (a reseller's client is refused). Up to 10 active schedules per account. An
    address whose owner unsubscribed is refused, unless that person is signed in with it and has
    verified it. The first report is sent the next day. Requires `sites.create`.

    Args:
        body (ReportScheduleCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReportSchedule
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReportScheduleCreate,
) -> Response[Error | ReportSchedule]:
    """E-mail a free report about your own sites on a schedule.

     Own-use accounts only (a reseller's client is refused). Up to 10 active schedules per account. An
    address whose owner unsubscribed is refused, unless that person is signed in with it and has
    verified it. The first report is sent the next day. Requires `sites.create`.

    Args:
        body (ReportScheduleCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReportSchedule]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ReportScheduleCreate,
) -> Error | ReportSchedule | None:
    """E-mail a free report about your own sites on a schedule.

     Own-use accounts only (a reseller's client is refused). Up to 10 active schedules per account. An
    address whose owner unsubscribed is refused, unless that person is signed in with it and has
    verified it. The first report is sent the next day. Requires `sites.create`.

    Args:
        body (ReportScheduleCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReportSchedule
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
