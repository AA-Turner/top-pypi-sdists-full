import datetime
from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.acquisition_report import AcquisitionReport
from ...models.error import Error
from ...models.get_admin_acquisition_dimension import GetAdminAcquisitionDimension
from ...models.get_admin_acquisition_include_tests import GetAdminAcquisitionIncludeTests
from ...models.get_admin_acquisition_interval import GetAdminAcquisitionInterval
from ...models.get_admin_acquisition_touch import GetAdminAcquisitionTouch
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    dimension: GetAdminAcquisitionDimension | Unset = GetAdminAcquisitionDimension.SOURCE,
    touch: GetAdminAcquisitionTouch | Unset = GetAdminAcquisitionTouch.FIRST,
    interval: GetAdminAcquisitionInterval | Unset = GetAdminAcquisitionInterval.DAY,
    include_tests: GetAdminAcquisitionIncludeTests | Unset = UNSET,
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

    json_touch: str | Unset = UNSET
    if not isinstance(touch, Unset):
        json_touch = touch.value

    params["touch"] = json_touch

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
        "url": "/v1/admin/acquisition",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AcquisitionReport | Error | None:
    if response.status_code == 200:
        response_200 = AcquisitionReport.from_dict(response.json())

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
) -> Response[AcquisitionReport | Error]:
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
    dimension: GetAdminAcquisitionDimension | Unset = GetAdminAcquisitionDimension.SOURCE,
    touch: GetAdminAcquisitionTouch | Unset = GetAdminAcquisitionTouch.FIRST,
    interval: GetAdminAcquisitionInterval | Unset = GetAdminAcquisitionInterval.DAY,
    include_tests: GetAdminAcquisitionIncludeTests | Unset = UNSET,
) -> Response[AcquisitionReport | Error]:
    """Which of our sites brings sign-ups and revenue — by source, campaign or landing page.

     Read from the acquisition ledger (docs/750): one row per root customer sign-up and one per paid
    invoice issued by our own legal entity (never a reseller's), each with its first and last touch
    frozen at the time. `revenue_usd_minor` is NET of tax, in USD, from each invoice's own reporting
    figure; refunded or credited invoices are counted in `refunded_usd_minor` and never silently
    subtracted. An organization with no recorded touch is reported as `(unattributed)`, never guessed.

    `touch=last` groups revenue by the touch in force when each invoice was issued, not by today's last
    touch. The table is never truncated; the time series draws the six busiest keys and folds the rest
    into `(other)`. Requires staff + `analytics.view`.

    Our own and test organisations are left out of every figure and of the newest-rows feed, and what
    was left out is counted in `excluded`; `include_tests=1` counts them (the same exclusion as the
    daily sales summary and the recurring-revenue figures).

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        dimension (GetAdminAcquisitionDimension | Unset):  Default:
            GetAdminAcquisitionDimension.SOURCE.
        touch (GetAdminAcquisitionTouch | Unset):  Default: GetAdminAcquisitionTouch.FIRST.
        interval (GetAdminAcquisitionInterval | Unset):  Default: GetAdminAcquisitionInterval.DAY.
        include_tests (GetAdminAcquisitionIncludeTests | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AcquisitionReport | Error]
    """

    kwargs = _get_kwargs(
        since=since,
        until=until,
        dimension=dimension,
        touch=touch,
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
    dimension: GetAdminAcquisitionDimension | Unset = GetAdminAcquisitionDimension.SOURCE,
    touch: GetAdminAcquisitionTouch | Unset = GetAdminAcquisitionTouch.FIRST,
    interval: GetAdminAcquisitionInterval | Unset = GetAdminAcquisitionInterval.DAY,
    include_tests: GetAdminAcquisitionIncludeTests | Unset = UNSET,
) -> AcquisitionReport | Error | None:
    """Which of our sites brings sign-ups and revenue — by source, campaign or landing page.

     Read from the acquisition ledger (docs/750): one row per root customer sign-up and one per paid
    invoice issued by our own legal entity (never a reseller's), each with its first and last touch
    frozen at the time. `revenue_usd_minor` is NET of tax, in USD, from each invoice's own reporting
    figure; refunded or credited invoices are counted in `refunded_usd_minor` and never silently
    subtracted. An organization with no recorded touch is reported as `(unattributed)`, never guessed.

    `touch=last` groups revenue by the touch in force when each invoice was issued, not by today's last
    touch. The table is never truncated; the time series draws the six busiest keys and folds the rest
    into `(other)`. Requires staff + `analytics.view`.

    Our own and test organisations are left out of every figure and of the newest-rows feed, and what
    was left out is counted in `excluded`; `include_tests=1` counts them (the same exclusion as the
    daily sales summary and the recurring-revenue figures).

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        dimension (GetAdminAcquisitionDimension | Unset):  Default:
            GetAdminAcquisitionDimension.SOURCE.
        touch (GetAdminAcquisitionTouch | Unset):  Default: GetAdminAcquisitionTouch.FIRST.
        interval (GetAdminAcquisitionInterval | Unset):  Default: GetAdminAcquisitionInterval.DAY.
        include_tests (GetAdminAcquisitionIncludeTests | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AcquisitionReport | Error
    """

    return sync_detailed(
        client=client,
        since=since,
        until=until,
        dimension=dimension,
        touch=touch,
        interval=interval,
        include_tests=include_tests,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    dimension: GetAdminAcquisitionDimension | Unset = GetAdminAcquisitionDimension.SOURCE,
    touch: GetAdminAcquisitionTouch | Unset = GetAdminAcquisitionTouch.FIRST,
    interval: GetAdminAcquisitionInterval | Unset = GetAdminAcquisitionInterval.DAY,
    include_tests: GetAdminAcquisitionIncludeTests | Unset = UNSET,
) -> Response[AcquisitionReport | Error]:
    """Which of our sites brings sign-ups and revenue — by source, campaign or landing page.

     Read from the acquisition ledger (docs/750): one row per root customer sign-up and one per paid
    invoice issued by our own legal entity (never a reseller's), each with its first and last touch
    frozen at the time. `revenue_usd_minor` is NET of tax, in USD, from each invoice's own reporting
    figure; refunded or credited invoices are counted in `refunded_usd_minor` and never silently
    subtracted. An organization with no recorded touch is reported as `(unattributed)`, never guessed.

    `touch=last` groups revenue by the touch in force when each invoice was issued, not by today's last
    touch. The table is never truncated; the time series draws the six busiest keys and folds the rest
    into `(other)`. Requires staff + `analytics.view`.

    Our own and test organisations are left out of every figure and of the newest-rows feed, and what
    was left out is counted in `excluded`; `include_tests=1` counts them (the same exclusion as the
    daily sales summary and the recurring-revenue figures).

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        dimension (GetAdminAcquisitionDimension | Unset):  Default:
            GetAdminAcquisitionDimension.SOURCE.
        touch (GetAdminAcquisitionTouch | Unset):  Default: GetAdminAcquisitionTouch.FIRST.
        interval (GetAdminAcquisitionInterval | Unset):  Default: GetAdminAcquisitionInterval.DAY.
        include_tests (GetAdminAcquisitionIncludeTests | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AcquisitionReport | Error]
    """

    kwargs = _get_kwargs(
        since=since,
        until=until,
        dimension=dimension,
        touch=touch,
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
    dimension: GetAdminAcquisitionDimension | Unset = GetAdminAcquisitionDimension.SOURCE,
    touch: GetAdminAcquisitionTouch | Unset = GetAdminAcquisitionTouch.FIRST,
    interval: GetAdminAcquisitionInterval | Unset = GetAdminAcquisitionInterval.DAY,
    include_tests: GetAdminAcquisitionIncludeTests | Unset = UNSET,
) -> AcquisitionReport | Error | None:
    """Which of our sites brings sign-ups and revenue — by source, campaign or landing page.

     Read from the acquisition ledger (docs/750): one row per root customer sign-up and one per paid
    invoice issued by our own legal entity (never a reseller's), each with its first and last touch
    frozen at the time. `revenue_usd_minor` is NET of tax, in USD, from each invoice's own reporting
    figure; refunded or credited invoices are counted in `refunded_usd_minor` and never silently
    subtracted. An organization with no recorded touch is reported as `(unattributed)`, never guessed.

    `touch=last` groups revenue by the touch in force when each invoice was issued, not by today's last
    touch. The table is never truncated; the time series draws the six busiest keys and folds the rest
    into `(other)`. Requires staff + `analytics.view`.

    Our own and test organisations are left out of every figure and of the newest-rows feed, and what
    was left out is counted in `excluded`; `include_tests=1` counts them (the same exclusion as the
    daily sales summary and the recurring-revenue figures).

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        dimension (GetAdminAcquisitionDimension | Unset):  Default:
            GetAdminAcquisitionDimension.SOURCE.
        touch (GetAdminAcquisitionTouch | Unset):  Default: GetAdminAcquisitionTouch.FIRST.
        interval (GetAdminAcquisitionInterval | Unset):  Default: GetAdminAcquisitionInterval.DAY.
        include_tests (GetAdminAcquisitionIncludeTests | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AcquisitionReport | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            since=since,
            until=until,
            dimension=dimension,
            touch=touch,
            interval=interval,
            include_tests=include_tests,
        )
    ).parsed
