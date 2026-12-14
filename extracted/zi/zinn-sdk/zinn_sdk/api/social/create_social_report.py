from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.social_report_schedule import SocialReportSchedule
from ...models.social_report_schedule_in import SocialReportScheduleIn
from ...types import Response


def _get_kwargs(
    *,
    body: SocialReportScheduleIn,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/social/reports",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SocialReportSchedule | None:
    if response.status_code == 201:
        response_201 = SocialReportSchedule.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SocialReportSchedule]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SocialReportScheduleIn,
) -> Response[Error | SocialReportSchedule]:
    """Schedule a Zinn® Social report. One per workspace and cadence; it goes out on Monday (weekly, last 7
    days) or the 1st (monthly, last 30 days) at 07:00 UTC.

     The PDF and the e-mail wear the brand the workspace renders under (an agency's white label) and are
    written in `locale`. A workspace not in good standing is skipped for that period and resumes on its
    own.

    Args:
        body (SocialReportScheduleIn):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialReportSchedule]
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
    body: SocialReportScheduleIn,
) -> Error | SocialReportSchedule | None:
    """Schedule a Zinn® Social report. One per workspace and cadence; it goes out on Monday (weekly, last 7
    days) or the 1st (monthly, last 30 days) at 07:00 UTC.

     The PDF and the e-mail wear the brand the workspace renders under (an agency's white label) and are
    written in `locale`. A workspace not in good standing is skipped for that period and resumes on its
    own.

    Args:
        body (SocialReportScheduleIn):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialReportSchedule
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SocialReportScheduleIn,
) -> Response[Error | SocialReportSchedule]:
    """Schedule a Zinn® Social report. One per workspace and cadence; it goes out on Monday (weekly, last 7
    days) or the 1st (monthly, last 30 days) at 07:00 UTC.

     The PDF and the e-mail wear the brand the workspace renders under (an agency's white label) and are
    written in `locale`. A workspace not in good standing is skipped for that period and resumes on its
    own.

    Args:
        body (SocialReportScheduleIn):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialReportSchedule]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SocialReportScheduleIn,
) -> Error | SocialReportSchedule | None:
    """Schedule a Zinn® Social report. One per workspace and cadence; it goes out on Monday (weekly, last 7
    days) or the 1st (monthly, last 30 days) at 07:00 UTC.

     The PDF and the e-mail wear the brand the workspace renders under (an agency's white label) and are
    written in `locale`. A workspace not in good standing is skipped for that period and resumes on its
    own.

    Args:
        body (SocialReportScheduleIn):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialReportSchedule
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
