import datetime
from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.analytics_funnel import AnalyticsFunnel
from ...models.error import Error
from ...models.get_admin_analytics_funnel_slice_by import GetAdminAnalyticsFunnelSliceBy
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    slice_by: GetAdminAnalyticsFunnelSliceBy | Unset = UNSET,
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

    json_slice_by: str | Unset = UNSET
    if not isinstance(slice_by, Unset):
        json_slice_by = slice_by.value

    params["slice_by"] = json_slice_by

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/analytics/funnel",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AnalyticsFunnel | Error | None:
    if response.status_code == 200:
        response_200 = AnalyticsFunnel.from_dict(response.json())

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
) -> Response[AnalyticsFunnel | Error]:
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
    slice_by: GetAdminAnalyticsFunnelSliceBy | Unset = UNSET,
) -> Response[AnalyticsFunnel | Error]:
    """The commercial funnel, landing through to paid.

     Distinct people at each step: landed, viewed pricing, chose a plan, added to basket, started
    checkout, placed the order, paid. Optionally repeated per product line or per locale via `slice_by`.

    ⛔ The last two steps are deliberately separate and are produced by different systems.
    `checkout_completed` is the browser saying an order was placed; `purchase` is the ENGINE saying
    money settled, emitted server-side so it survives ad-blockers and cookie loss. The gap between them
    is the failed-payment rate, which a funnel ending at the browser step cannot show. Counts are
    **people, not events** — a visitor who reads three plan pages is one person at that step. Requires
    staff + `analytics.view`.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        slice_by (GetAdminAnalyticsFunnelSliceBy | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AnalyticsFunnel | Error]
    """

    kwargs = _get_kwargs(
        since=since,
        until=until,
        slice_by=slice_by,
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
    slice_by: GetAdminAnalyticsFunnelSliceBy | Unset = UNSET,
) -> AnalyticsFunnel | Error | None:
    """The commercial funnel, landing through to paid.

     Distinct people at each step: landed, viewed pricing, chose a plan, added to basket, started
    checkout, placed the order, paid. Optionally repeated per product line or per locale via `slice_by`.

    ⛔ The last two steps are deliberately separate and are produced by different systems.
    `checkout_completed` is the browser saying an order was placed; `purchase` is the ENGINE saying
    money settled, emitted server-side so it survives ad-blockers and cookie loss. The gap between them
    is the failed-payment rate, which a funnel ending at the browser step cannot show. Counts are
    **people, not events** — a visitor who reads three plan pages is one person at that step. Requires
    staff + `analytics.view`.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        slice_by (GetAdminAnalyticsFunnelSliceBy | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AnalyticsFunnel | Error
    """

    return sync_detailed(
        client=client,
        since=since,
        until=until,
        slice_by=slice_by,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    slice_by: GetAdminAnalyticsFunnelSliceBy | Unset = UNSET,
) -> Response[AnalyticsFunnel | Error]:
    """The commercial funnel, landing through to paid.

     Distinct people at each step: landed, viewed pricing, chose a plan, added to basket, started
    checkout, placed the order, paid. Optionally repeated per product line or per locale via `slice_by`.

    ⛔ The last two steps are deliberately separate and are produced by different systems.
    `checkout_completed` is the browser saying an order was placed; `purchase` is the ENGINE saying
    money settled, emitted server-side so it survives ad-blockers and cookie loss. The gap between them
    is the failed-payment rate, which a funnel ending at the browser step cannot show. Counts are
    **people, not events** — a visitor who reads three plan pages is one person at that step. Requires
    staff + `analytics.view`.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        slice_by (GetAdminAnalyticsFunnelSliceBy | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AnalyticsFunnel | Error]
    """

    kwargs = _get_kwargs(
        since=since,
        until=until,
        slice_by=slice_by,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    slice_by: GetAdminAnalyticsFunnelSliceBy | Unset = UNSET,
) -> AnalyticsFunnel | Error | None:
    """The commercial funnel, landing through to paid.

     Distinct people at each step: landed, viewed pricing, chose a plan, added to basket, started
    checkout, placed the order, paid. Optionally repeated per product line or per locale via `slice_by`.

    ⛔ The last two steps are deliberately separate and are produced by different systems.
    `checkout_completed` is the browser saying an order was placed; `purchase` is the ENGINE saying
    money settled, emitted server-side so it survives ad-blockers and cookie loss. The gap between them
    is the failed-payment rate, which a funnel ending at the browser step cannot show. Counts are
    **people, not events** — a visitor who reads three plan pages is one person at that step. Requires
    staff + `analytics.view`.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        slice_by (GetAdminAnalyticsFunnelSliceBy | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AnalyticsFunnel | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            since=since,
            until=until,
            slice_by=slice_by,
        )
    ).parsed
