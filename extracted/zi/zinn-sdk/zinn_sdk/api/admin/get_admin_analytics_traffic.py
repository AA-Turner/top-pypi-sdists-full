import datetime
from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.analytics_traffic import AnalyticsTraffic
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    limit: int | Unset = 10,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_since: str | Unset = UNSET
    if not isinstance(since, Unset):
        json_since = since.isoformat()
    params["since"] = json_since

    json_until: str | Unset = UNSET
    if not isinstance(until, Unset):
        json_until = until.isoformat()
    params["until"] = json_until

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/analytics/traffic",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AnalyticsTraffic | Error | None:
    if response.status_code == 200:
        response_200 = AnalyticsTraffic.from_dict(response.json())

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
) -> Response[AnalyticsTraffic | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    limit: int | Unset = 10,
) -> Response[AnalyticsTraffic | Error]:
    """Public-site traffic and behaviour — who is looking at what.

     Page views, visitors, the daily series, and the top paths, locales, referrers and outbound
    destinations for the window. Sourced from the behavioural backend (PostHog EU), never from the
    primary database.

    ⛔ `available` is a first-class part of the answer. A behavioural backend that is unconfigured, rate-
    limited or unreachable is NOT the same fact as "nobody visited", and when `available` is `false`
    every count is `null` rather than `0` and `reason` says which state it is. A staff screen must be
    able to tell a quiet week from a blind instrument. Requires staff + `analytics.view`.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        limit (int | Unset):  Default: 10.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AnalyticsTraffic | Error]
    """

    kwargs = _get_kwargs(
        since=since,
        until=until,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    limit: int | Unset = 10,
) -> AnalyticsTraffic | Error | None:
    """Public-site traffic and behaviour — who is looking at what.

     Page views, visitors, the daily series, and the top paths, locales, referrers and outbound
    destinations for the window. Sourced from the behavioural backend (PostHog EU), never from the
    primary database.

    ⛔ `available` is a first-class part of the answer. A behavioural backend that is unconfigured, rate-
    limited or unreachable is NOT the same fact as "nobody visited", and when `available` is `false`
    every count is `null` rather than `0` and `reason` says which state it is. A staff screen must be
    able to tell a quiet week from a blind instrument. Requires staff + `analytics.view`.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        limit (int | Unset):  Default: 10.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AnalyticsTraffic | Error
    """

    return sync_detailed(
        client=client,
        since=since,
        until=until,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    limit: int | Unset = 10,
) -> Response[AnalyticsTraffic | Error]:
    """Public-site traffic and behaviour — who is looking at what.

     Page views, visitors, the daily series, and the top paths, locales, referrers and outbound
    destinations for the window. Sourced from the behavioural backend (PostHog EU), never from the
    primary database.

    ⛔ `available` is a first-class part of the answer. A behavioural backend that is unconfigured, rate-
    limited or unreachable is NOT the same fact as "nobody visited", and when `available` is `false`
    every count is `null` rather than `0` and `reason` says which state it is. A staff screen must be
    able to tell a quiet week from a blind instrument. Requires staff + `analytics.view`.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        limit (int | Unset):  Default: 10.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AnalyticsTraffic | Error]
    """

    kwargs = _get_kwargs(
        since=since,
        until=until,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    limit: int | Unset = 10,
) -> AnalyticsTraffic | Error | None:
    """Public-site traffic and behaviour — who is looking at what.

     Page views, visitors, the daily series, and the top paths, locales, referrers and outbound
    destinations for the window. Sourced from the behavioural backend (PostHog EU), never from the
    primary database.

    ⛔ `available` is a first-class part of the answer. A behavioural backend that is unconfigured, rate-
    limited or unreachable is NOT the same fact as "nobody visited", and when `available` is `false`
    every count is `null` rather than `0` and `reason` says which state it is. A staff screen must be
    able to tell a quiet week from a blind instrument. Requires staff + `analytics.view`.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        limit (int | Unset):  Default: 10.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AnalyticsTraffic | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            since=since,
            until=until,
            limit=limit,
        )
    ).parsed
