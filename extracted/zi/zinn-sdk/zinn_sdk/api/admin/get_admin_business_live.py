import datetime
from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_admin_business_live_days import GetAdminBusinessLiveDays
from ...models.get_admin_business_live_feed_only import GetAdminBusinessLiveFeedOnly
from ...models.get_admin_business_live_response_200 import GetAdminBusinessLiveResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    days: GetAdminBusinessLiveDays | Unset = GetAdminBusinessLiveDays.VALUE_0,
    since: datetime.datetime | Unset = UNSET,
    feed_only: GetAdminBusinessLiveFeedOnly | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_days: str | Unset = UNSET
    if not isinstance(days, Unset):
        json_days = days.value

    params["days"] = json_days

    json_since: str | Unset = UNSET
    if not isinstance(since, Unset):
        json_since = since.isoformat()
    params["since"] = json_since

    json_feed_only: str | Unset = UNSET
    if not isinstance(feed_only, Unset):
        json_feed_only = feed_only.value

    params["feed_only"] = json_feed_only

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/business-live",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetAdminBusinessLiveResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAdminBusinessLiveResponse200.from_dict(response.json())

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
) -> Response[Error | GetAdminBusinessLiveResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    days: GetAdminBusinessLiveDays | Unset = GetAdminBusinessLiveDays.VALUE_0,
    since: datetime.datetime | Unset = UNSET,
    feed_only: GetAdminBusinessLiveFeedOnly | Unset = UNSET,
) -> Response[Error | GetAdminBusinessLiveResponse200]:
    """Business live — the live business feed, the window's numbers and per-product funnels.

     s1014 L54. `feed` is the newest business events (sign-ups, trials, paid orders, renewals, declined
    payments, refunds, abandoned checkouts, marketplace orders, tickets, plugin-store
    installs/trials/sales and clicks on our sites), newest first, from the last 24 hours; with `since`
    (the previous response's `cursor`) only what is new, with a short overlap the client de-duplicates
    by `id`. `summary` (omitted with `feed_only=1`) holds the window's counts per kind, money in/out per
    currency, hosting funnels per product line (visits and checkouts from site analytics, trials and
    payments from our records) and plugin funnels (WordPress.org downloads, download/checkout clicks,
    installs, trials, purchases). Our own and test organisations are excluded. Cached 30 s server-side.
    Requires staff + `customer.view`.

    Args:
        days (GetAdminBusinessLiveDays | Unset):  Default: GetAdminBusinessLiveDays.VALUE_0.
        since (datetime.datetime | Unset):
        feed_only (GetAdminBusinessLiveFeedOnly | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdminBusinessLiveResponse200]
    """

    kwargs = _get_kwargs(
        days=days,
        since=since,
        feed_only=feed_only,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    days: GetAdminBusinessLiveDays | Unset = GetAdminBusinessLiveDays.VALUE_0,
    since: datetime.datetime | Unset = UNSET,
    feed_only: GetAdminBusinessLiveFeedOnly | Unset = UNSET,
) -> Error | GetAdminBusinessLiveResponse200 | None:
    """Business live — the live business feed, the window's numbers and per-product funnels.

     s1014 L54. `feed` is the newest business events (sign-ups, trials, paid orders, renewals, declined
    payments, refunds, abandoned checkouts, marketplace orders, tickets, plugin-store
    installs/trials/sales and clicks on our sites), newest first, from the last 24 hours; with `since`
    (the previous response's `cursor`) only what is new, with a short overlap the client de-duplicates
    by `id`. `summary` (omitted with `feed_only=1`) holds the window's counts per kind, money in/out per
    currency, hosting funnels per product line (visits and checkouts from site analytics, trials and
    payments from our records) and plugin funnels (WordPress.org downloads, download/checkout clicks,
    installs, trials, purchases). Our own and test organisations are excluded. Cached 30 s server-side.
    Requires staff + `customer.view`.

    Args:
        days (GetAdminBusinessLiveDays | Unset):  Default: GetAdminBusinessLiveDays.VALUE_0.
        since (datetime.datetime | Unset):
        feed_only (GetAdminBusinessLiveFeedOnly | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdminBusinessLiveResponse200
    """

    return sync_detailed(
        client=client,
        days=days,
        since=since,
        feed_only=feed_only,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    days: GetAdminBusinessLiveDays | Unset = GetAdminBusinessLiveDays.VALUE_0,
    since: datetime.datetime | Unset = UNSET,
    feed_only: GetAdminBusinessLiveFeedOnly | Unset = UNSET,
) -> Response[Error | GetAdminBusinessLiveResponse200]:
    """Business live — the live business feed, the window's numbers and per-product funnels.

     s1014 L54. `feed` is the newest business events (sign-ups, trials, paid orders, renewals, declined
    payments, refunds, abandoned checkouts, marketplace orders, tickets, plugin-store
    installs/trials/sales and clicks on our sites), newest first, from the last 24 hours; with `since`
    (the previous response's `cursor`) only what is new, with a short overlap the client de-duplicates
    by `id`. `summary` (omitted with `feed_only=1`) holds the window's counts per kind, money in/out per
    currency, hosting funnels per product line (visits and checkouts from site analytics, trials and
    payments from our records) and plugin funnels (WordPress.org downloads, download/checkout clicks,
    installs, trials, purchases). Our own and test organisations are excluded. Cached 30 s server-side.
    Requires staff + `customer.view`.

    Args:
        days (GetAdminBusinessLiveDays | Unset):  Default: GetAdminBusinessLiveDays.VALUE_0.
        since (datetime.datetime | Unset):
        feed_only (GetAdminBusinessLiveFeedOnly | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdminBusinessLiveResponse200]
    """

    kwargs = _get_kwargs(
        days=days,
        since=since,
        feed_only=feed_only,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    days: GetAdminBusinessLiveDays | Unset = GetAdminBusinessLiveDays.VALUE_0,
    since: datetime.datetime | Unset = UNSET,
    feed_only: GetAdminBusinessLiveFeedOnly | Unset = UNSET,
) -> Error | GetAdminBusinessLiveResponse200 | None:
    """Business live — the live business feed, the window's numbers and per-product funnels.

     s1014 L54. `feed` is the newest business events (sign-ups, trials, paid orders, renewals, declined
    payments, refunds, abandoned checkouts, marketplace orders, tickets, plugin-store
    installs/trials/sales and clicks on our sites), newest first, from the last 24 hours; with `since`
    (the previous response's `cursor`) only what is new, with a short overlap the client de-duplicates
    by `id`. `summary` (omitted with `feed_only=1`) holds the window's counts per kind, money in/out per
    currency, hosting funnels per product line (visits and checkouts from site analytics, trials and
    payments from our records) and plugin funnels (WordPress.org downloads, download/checkout clicks,
    installs, trials, purchases). Our own and test organisations are excluded. Cached 30 s server-side.
    Requires staff + `customer.view`.

    Args:
        days (GetAdminBusinessLiveDays | Unset):  Default: GetAdminBusinessLiveDays.VALUE_0.
        since (datetime.datetime | Unset):
        feed_only (GetAdminBusinessLiveFeedOnly | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdminBusinessLiveResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            days=days,
            since=since,
            feed_only=feed_only,
        )
    ).parsed
