from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_autopilot_progress import SeoAutopilotProgress
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    days: int | Unset = 30,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["days"] = days

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-autopilot/progress",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoAutopilotProgress | None:
    if response.status_code == 200:
        response_200 = SeoAutopilotProgress.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoAutopilotProgress]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 30,
) -> Response[Error | SeoAutopilotProgress]:
    """SEO Autopilot progress by day and the monthly cycle.

     Owner P086 (2026-12-19): per day for the last `days` days (UTC, oldest first), how many listings
    were submitted to their directory, approved (accepted by the directory) and found live. `cycle` is
    the granting plan's current 30-day period (the same clock as the monthly new-listing quota): plan
    start, period start and end, quota, listings planned and accepted this period and the completion
    percentage; null when no plan grants. `next_report_on` is the date the next monthly report is sent
    (the 1st of next month, UTC). Our house brands are never counted. Readable by any member; spends
    nothing.

    Args:
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAutopilotProgress]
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
    days: int | Unset = 30,
) -> Error | SeoAutopilotProgress | None:
    """SEO Autopilot progress by day and the monthly cycle.

     Owner P086 (2026-12-19): per day for the last `days` days (UTC, oldest first), how many listings
    were submitted to their directory, approved (accepted by the directory) and found live. `cycle` is
    the granting plan's current 30-day period (the same clock as the monthly new-listing quota): plan
    start, period start and end, quota, listings planned and accepted this period and the completion
    percentage; null when no plan grants. `next_report_on` is the date the next monthly report is sent
    (the 1st of next month, UTC). Our house brands are never counted. Readable by any member; spends
    nothing.

    Args:
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAutopilotProgress
    """

    return sync_detailed(
        client=client,
        days=days,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 30,
) -> Response[Error | SeoAutopilotProgress]:
    """SEO Autopilot progress by day and the monthly cycle.

     Owner P086 (2026-12-19): per day for the last `days` days (UTC, oldest first), how many listings
    were submitted to their directory, approved (accepted by the directory) and found live. `cycle` is
    the granting plan's current 30-day period (the same clock as the monthly new-listing quota): plan
    start, period start and end, quota, listings planned and accepted this period and the completion
    percentage; null when no plan grants. `next_report_on` is the date the next monthly report is sent
    (the 1st of next month, UTC). Our house brands are never counted. Readable by any member; spends
    nothing.

    Args:
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAutopilotProgress]
    """

    kwargs = _get_kwargs(
        days=days,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 30,
) -> Error | SeoAutopilotProgress | None:
    """SEO Autopilot progress by day and the monthly cycle.

     Owner P086 (2026-12-19): per day for the last `days` days (UTC, oldest first), how many listings
    were submitted to their directory, approved (accepted by the directory) and found live. `cycle` is
    the granting plan's current 30-day period (the same clock as the monthly new-listing quota): plan
    start, period start and end, quota, listings planned and accepted this period and the completion
    percentage; null when no plan grants. `next_report_on` is the date the next monthly report is sent
    (the 1st of next month, UTC). Our house brands are never counted. Readable by any member; spends
    nothing.

    Args:
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAutopilotProgress
    """

    return (
        await asyncio_detailed(
            client=client,
            days=days,
        )
    ).parsed
