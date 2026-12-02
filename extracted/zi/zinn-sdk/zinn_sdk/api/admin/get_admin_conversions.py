import datetime
from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.conversions_report import ConversionsReport
from ...models.error import Error
from ...models.get_admin_conversions_dimension import GetAdminConversionsDimension
from ...models.get_admin_conversions_include_tests import GetAdminConversionsIncludeTests
from ...models.get_admin_conversions_interval import GetAdminConversionsInterval
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    dimension: GetAdminConversionsDimension | Unset = GetAdminConversionsDimension.PRODUCT,
    interval: GetAdminConversionsInterval | Unset = GetAdminConversionsInterval.DAY,
    include_tests: GetAdminConversionsIncludeTests | Unset = UNSET,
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

    json_dimension: str | Unset = UNSET
    if not isinstance(dimension, Unset):
        json_dimension = dimension.value

    params["dimension"] = json_dimension

    json_interval: str | Unset = UNSET
    if not isinstance(interval, Unset):
        json_interval = interval.value

    params["interval"] = json_interval

    json_include_tests: str | Unset = UNSET
    if not isinstance(include_tests, Unset):
        json_include_tests = include_tests.value

    params["include_tests"] = json_include_tests

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/conversions",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ConversionsReport | Error | None:
    if response.status_code == 200:
        response_200 = ConversionsReport.from_dict(response.json())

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
) -> Response[ConversionsReport | Error]:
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
    dimension: GetAdminConversionsDimension | Unset = GetAdminConversionsDimension.PRODUCT,
    interval: GetAdminConversionsInterval | Unset = GetAdminConversionsInterval.DAY,
    include_tests: GetAdminConversionsIncludeTests | Unset = UNSET,
) -> Response[ConversionsReport | Error]:
    """Every product's and every site's conversions in one report — app and Pro plugins.

     docs/1002 §6. Two ledgers read into one answer: the app's (sign-ups and paid invoices of
    zinndigital.com accounts, docs/750 — product `zinn-digital`, a first paid invoice is a `purchase`
    and a later one a `renewal`) and the plugin store's (every Pro plugin's `install`, `trial`,
    `purchase`, `renewal`, `refund` and `cancel`, discovered from the store). Grouped by `product`,
    `site`, `source`, `medium`, `campaign` or `kind`. `revenue_usd_minor` is NET of tax in USD; refunds
    are counted in `refunded_usd_minor` and never netted. The store's sandbox and our own accounts are
    excluded unless `include_tests=1`. Also returns the 50 newest plugin conversions with their Google
    Ads and GA4 outcome, and every store product with its sync state. Requires staff + `analytics.view`.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        dimension (GetAdminConversionsDimension | Unset):  Default:
            GetAdminConversionsDimension.PRODUCT.
        interval (GetAdminConversionsInterval | Unset):  Default: GetAdminConversionsInterval.DAY.
        include_tests (GetAdminConversionsIncludeTests | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConversionsReport | Error]
    """

    kwargs = _get_kwargs(
        since=since,
        until=until,
        dimension=dimension,
        interval=interval,
        include_tests=include_tests,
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
    dimension: GetAdminConversionsDimension | Unset = GetAdminConversionsDimension.PRODUCT,
    interval: GetAdminConversionsInterval | Unset = GetAdminConversionsInterval.DAY,
    include_tests: GetAdminConversionsIncludeTests | Unset = UNSET,
) -> ConversionsReport | Error | None:
    """Every product's and every site's conversions in one report — app and Pro plugins.

     docs/1002 §6. Two ledgers read into one answer: the app's (sign-ups and paid invoices of
    zinndigital.com accounts, docs/750 — product `zinn-digital`, a first paid invoice is a `purchase`
    and a later one a `renewal`) and the plugin store's (every Pro plugin's `install`, `trial`,
    `purchase`, `renewal`, `refund` and `cancel`, discovered from the store). Grouped by `product`,
    `site`, `source`, `medium`, `campaign` or `kind`. `revenue_usd_minor` is NET of tax in USD; refunds
    are counted in `refunded_usd_minor` and never netted. The store's sandbox and our own accounts are
    excluded unless `include_tests=1`. Also returns the 50 newest plugin conversions with their Google
    Ads and GA4 outcome, and every store product with its sync state. Requires staff + `analytics.view`.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        dimension (GetAdminConversionsDimension | Unset):  Default:
            GetAdminConversionsDimension.PRODUCT.
        interval (GetAdminConversionsInterval | Unset):  Default: GetAdminConversionsInterval.DAY.
        include_tests (GetAdminConversionsIncludeTests | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConversionsReport | Error
    """

    return sync_detailed(
        client=client,
        since=since,
        until=until,
        dimension=dimension,
        interval=interval,
        include_tests=include_tests,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    dimension: GetAdminConversionsDimension | Unset = GetAdminConversionsDimension.PRODUCT,
    interval: GetAdminConversionsInterval | Unset = GetAdminConversionsInterval.DAY,
    include_tests: GetAdminConversionsIncludeTests | Unset = UNSET,
) -> Response[ConversionsReport | Error]:
    """Every product's and every site's conversions in one report — app and Pro plugins.

     docs/1002 §6. Two ledgers read into one answer: the app's (sign-ups and paid invoices of
    zinndigital.com accounts, docs/750 — product `zinn-digital`, a first paid invoice is a `purchase`
    and a later one a `renewal`) and the plugin store's (every Pro plugin's `install`, `trial`,
    `purchase`, `renewal`, `refund` and `cancel`, discovered from the store). Grouped by `product`,
    `site`, `source`, `medium`, `campaign` or `kind`. `revenue_usd_minor` is NET of tax in USD; refunds
    are counted in `refunded_usd_minor` and never netted. The store's sandbox and our own accounts are
    excluded unless `include_tests=1`. Also returns the 50 newest plugin conversions with their Google
    Ads and GA4 outcome, and every store product with its sync state. Requires staff + `analytics.view`.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        dimension (GetAdminConversionsDimension | Unset):  Default:
            GetAdminConversionsDimension.PRODUCT.
        interval (GetAdminConversionsInterval | Unset):  Default: GetAdminConversionsInterval.DAY.
        include_tests (GetAdminConversionsIncludeTests | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConversionsReport | Error]
    """

    kwargs = _get_kwargs(
        since=since,
        until=until,
        dimension=dimension,
        interval=interval,
        include_tests=include_tests,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    dimension: GetAdminConversionsDimension | Unset = GetAdminConversionsDimension.PRODUCT,
    interval: GetAdminConversionsInterval | Unset = GetAdminConversionsInterval.DAY,
    include_tests: GetAdminConversionsIncludeTests | Unset = UNSET,
) -> ConversionsReport | Error | None:
    """Every product's and every site's conversions in one report — app and Pro plugins.

     docs/1002 §6. Two ledgers read into one answer: the app's (sign-ups and paid invoices of
    zinndigital.com accounts, docs/750 — product `zinn-digital`, a first paid invoice is a `purchase`
    and a later one a `renewal`) and the plugin store's (every Pro plugin's `install`, `trial`,
    `purchase`, `renewal`, `refund` and `cancel`, discovered from the store). Grouped by `product`,
    `site`, `source`, `medium`, `campaign` or `kind`. `revenue_usd_minor` is NET of tax in USD; refunds
    are counted in `refunded_usd_minor` and never netted. The store's sandbox and our own accounts are
    excluded unless `include_tests=1`. Also returns the 50 newest plugin conversions with their Google
    Ads and GA4 outcome, and every store product with its sync state. Requires staff + `analytics.view`.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        dimension (GetAdminConversionsDimension | Unset):  Default:
            GetAdminConversionsDimension.PRODUCT.
        interval (GetAdminConversionsInterval | Unset):  Default: GetAdminConversionsInterval.DAY.
        include_tests (GetAdminConversionsIncludeTests | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConversionsReport | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            since=since,
            until=until,
            dimension=dimension,
            interval=interval,
            include_tests=include_tests,
        )
    ).parsed
