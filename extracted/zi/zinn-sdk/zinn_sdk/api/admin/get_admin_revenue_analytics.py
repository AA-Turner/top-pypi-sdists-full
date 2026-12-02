import datetime
from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_admin_revenue_analytics_funnel import GetAdminRevenueAnalyticsFunnel
from ...models.get_admin_revenue_analytics_group import GetAdminRevenueAnalyticsGroup
from ...models.revenue_analytics import RevenueAnalytics
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    group: GetAdminRevenueAnalyticsGroup | Unset = GetAdminRevenueAnalyticsGroup.LINE,
    months: int | Unset = 12,
    funnel: GetAdminRevenueAnalyticsFunnel | Unset = GetAdminRevenueAnalyticsFunnel.CHANNEL,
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

    json_group: str | Unset = UNSET
    if not isinstance(group, Unset):
        json_group = group.value

    params["group"] = json_group

    params["months"] = months

    json_funnel: str | Unset = UNSET
    if not isinstance(funnel, Unset):
        json_funnel = funnel.value

    params["funnel"] = json_funnel

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/revenue-analytics",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RevenueAnalytics | None:
    if response.status_code == 200:
        response_200 = RevenueAnalytics.from_dict(response.json())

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
) -> Response[Error | RevenueAnalytics]:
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
    group: GetAdminRevenueAnalyticsGroup | Unset = GetAdminRevenueAnalyticsGroup.LINE,
    months: int | Unset = 12,
    funnel: GetAdminRevenueAnalyticsFunnel | Unset = GetAdminRevenueAnalyticsFunnel.CHANNEL,
) -> Response[Error | RevenueAnalytics]:
    """Recurring revenue and its movement, the funnel by channel, and return per ad campaign.

     docs/1002 §7b. **Recurring revenue** is read from month-end snapshots (one row per paying account,
    plan and currency, by the same definition as the daily summary's "booked" figure; our own and test
    accounts, free and comped plans excluded), in USD at the rate stored when each snapshot was taken.
    `current` is the latest month-end per `group` value with paying accounts and ARPA; `movement`
    bridges consecutive month-ends per `group` value: `start + new + reactivation + expansion -
    contraction - churn = end`. An upgrade is expansion, never churn plus new: movement compares an
    ACCOUNT's total inside the group, not subscription rows. `churn_rate_bp` is accounts lost in the
    month over accounts paying at its start. The current month is rebuilt daily until it ends
    (`latest_month_final`).

    **Funnel** (window `since`..`until`): per channel, Google Ads campaign or country — sign-ups, trials
    started and converted (credited to the channel that brought the account), first payments, net
    revenue and the two conversion rates. **`roas`**: per Google Ads campaign, Google's cost (the ads
    report's daily metrics, converted to USD) against the net revenue OUR ledgers attribute to the
    campaign through the click id — app invoices plus plugin-store sales and renewals, less refunds.
    Every rate is in basis points (10000 = 100%); money is integer USD minor units. Requires staff +
    `analytics.view`.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        group (GetAdminRevenueAnalyticsGroup | Unset):  Default:
            GetAdminRevenueAnalyticsGroup.LINE.
        months (int | Unset):  Default: 12.
        funnel (GetAdminRevenueAnalyticsFunnel | Unset):  Default:
            GetAdminRevenueAnalyticsFunnel.CHANNEL.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RevenueAnalytics]
    """

    kwargs = _get_kwargs(
        since=since,
        until=until,
        group=group,
        months=months,
        funnel=funnel,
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
    group: GetAdminRevenueAnalyticsGroup | Unset = GetAdminRevenueAnalyticsGroup.LINE,
    months: int | Unset = 12,
    funnel: GetAdminRevenueAnalyticsFunnel | Unset = GetAdminRevenueAnalyticsFunnel.CHANNEL,
) -> Error | RevenueAnalytics | None:
    """Recurring revenue and its movement, the funnel by channel, and return per ad campaign.

     docs/1002 §7b. **Recurring revenue** is read from month-end snapshots (one row per paying account,
    plan and currency, by the same definition as the daily summary's "booked" figure; our own and test
    accounts, free and comped plans excluded), in USD at the rate stored when each snapshot was taken.
    `current` is the latest month-end per `group` value with paying accounts and ARPA; `movement`
    bridges consecutive month-ends per `group` value: `start + new + reactivation + expansion -
    contraction - churn = end`. An upgrade is expansion, never churn plus new: movement compares an
    ACCOUNT's total inside the group, not subscription rows. `churn_rate_bp` is accounts lost in the
    month over accounts paying at its start. The current month is rebuilt daily until it ends
    (`latest_month_final`).

    **Funnel** (window `since`..`until`): per channel, Google Ads campaign or country — sign-ups, trials
    started and converted (credited to the channel that brought the account), first payments, net
    revenue and the two conversion rates. **`roas`**: per Google Ads campaign, Google's cost (the ads
    report's daily metrics, converted to USD) against the net revenue OUR ledgers attribute to the
    campaign through the click id — app invoices plus plugin-store sales and renewals, less refunds.
    Every rate is in basis points (10000 = 100%); money is integer USD minor units. Requires staff +
    `analytics.view`.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        group (GetAdminRevenueAnalyticsGroup | Unset):  Default:
            GetAdminRevenueAnalyticsGroup.LINE.
        months (int | Unset):  Default: 12.
        funnel (GetAdminRevenueAnalyticsFunnel | Unset):  Default:
            GetAdminRevenueAnalyticsFunnel.CHANNEL.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RevenueAnalytics
    """

    return sync_detailed(
        client=client,
        since=since,
        until=until,
        group=group,
        months=months,
        funnel=funnel,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    group: GetAdminRevenueAnalyticsGroup | Unset = GetAdminRevenueAnalyticsGroup.LINE,
    months: int | Unset = 12,
    funnel: GetAdminRevenueAnalyticsFunnel | Unset = GetAdminRevenueAnalyticsFunnel.CHANNEL,
) -> Response[Error | RevenueAnalytics]:
    """Recurring revenue and its movement, the funnel by channel, and return per ad campaign.

     docs/1002 §7b. **Recurring revenue** is read from month-end snapshots (one row per paying account,
    plan and currency, by the same definition as the daily summary's "booked" figure; our own and test
    accounts, free and comped plans excluded), in USD at the rate stored when each snapshot was taken.
    `current` is the latest month-end per `group` value with paying accounts and ARPA; `movement`
    bridges consecutive month-ends per `group` value: `start + new + reactivation + expansion -
    contraction - churn = end`. An upgrade is expansion, never churn plus new: movement compares an
    ACCOUNT's total inside the group, not subscription rows. `churn_rate_bp` is accounts lost in the
    month over accounts paying at its start. The current month is rebuilt daily until it ends
    (`latest_month_final`).

    **Funnel** (window `since`..`until`): per channel, Google Ads campaign or country — sign-ups, trials
    started and converted (credited to the channel that brought the account), first payments, net
    revenue and the two conversion rates. **`roas`**: per Google Ads campaign, Google's cost (the ads
    report's daily metrics, converted to USD) against the net revenue OUR ledgers attribute to the
    campaign through the click id — app invoices plus plugin-store sales and renewals, less refunds.
    Every rate is in basis points (10000 = 100%); money is integer USD minor units. Requires staff +
    `analytics.view`.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        group (GetAdminRevenueAnalyticsGroup | Unset):  Default:
            GetAdminRevenueAnalyticsGroup.LINE.
        months (int | Unset):  Default: 12.
        funnel (GetAdminRevenueAnalyticsFunnel | Unset):  Default:
            GetAdminRevenueAnalyticsFunnel.CHANNEL.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RevenueAnalytics]
    """

    kwargs = _get_kwargs(
        since=since,
        until=until,
        group=group,
        months=months,
        funnel=funnel,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    group: GetAdminRevenueAnalyticsGroup | Unset = GetAdminRevenueAnalyticsGroup.LINE,
    months: int | Unset = 12,
    funnel: GetAdminRevenueAnalyticsFunnel | Unset = GetAdminRevenueAnalyticsFunnel.CHANNEL,
) -> Error | RevenueAnalytics | None:
    """Recurring revenue and its movement, the funnel by channel, and return per ad campaign.

     docs/1002 §7b. **Recurring revenue** is read from month-end snapshots (one row per paying account,
    plan and currency, by the same definition as the daily summary's "booked" figure; our own and test
    accounts, free and comped plans excluded), in USD at the rate stored when each snapshot was taken.
    `current` is the latest month-end per `group` value with paying accounts and ARPA; `movement`
    bridges consecutive month-ends per `group` value: `start + new + reactivation + expansion -
    contraction - churn = end`. An upgrade is expansion, never churn plus new: movement compares an
    ACCOUNT's total inside the group, not subscription rows. `churn_rate_bp` is accounts lost in the
    month over accounts paying at its start. The current month is rebuilt daily until it ends
    (`latest_month_final`).

    **Funnel** (window `since`..`until`): per channel, Google Ads campaign or country — sign-ups, trials
    started and converted (credited to the channel that brought the account), first payments, net
    revenue and the two conversion rates. **`roas`**: per Google Ads campaign, Google's cost (the ads
    report's daily metrics, converted to USD) against the net revenue OUR ledgers attribute to the
    campaign through the click id — app invoices plus plugin-store sales and renewals, less refunds.
    Every rate is in basis points (10000 = 100%); money is integer USD minor units. Requires staff +
    `analytics.view`.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        group (GetAdminRevenueAnalyticsGroup | Unset):  Default:
            GetAdminRevenueAnalyticsGroup.LINE.
        months (int | Unset):  Default: 12.
        funnel (GetAdminRevenueAnalyticsFunnel | Unset):  Default:
            GetAdminRevenueAnalyticsFunnel.CHANNEL.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RevenueAnalytics
    """

    return (
        await asyncio_detailed(
            client=client,
            since=since,
            until=until,
            group=group,
            months=months,
            funnel=funnel,
        )
    ).parsed
