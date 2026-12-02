import datetime
from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.analytics_carts import AnalyticsCarts
from ...models.error import Error
from ...models.get_admin_analytics_carts_status import GetAdminAnalyticsCartsStatus
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    status: GetAdminAnalyticsCartsStatus | Unset = UNSET,
    recovered: bool | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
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

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    params["recovered"] = recovered

    params["limit"] = limit

    params["offset"] = offset

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/analytics/carts",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AnalyticsCarts | Error | None:
    if response.status_code == 200:
        response_200 = AnalyticsCarts.from_dict(response.json())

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
) -> Response[AnalyticsCarts | Error]:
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
    status: GetAdminAnalyticsCartsStatus | Unset = UNSET,
    recovered: bool | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[AnalyticsCarts | Error]:
    """The basket lifecycle — abandoned, nudged and recovered — joined to the customer.

     Read from our own rows, not from the behavioural backend, because the whole value of this over
    PostHog's own UI is the join: each basket carries its org, the org's status, the owner's address,
    and the reseller above it when there is one, so a staff member can click an abandoned basket through
    to the people behind it.

    `recovery_rate` is **recovered ÷ nudged**, never recovered ÷ abandoned. A basket abandoned twenty
    minutes ago has not yet had its first follow-up (the sequence is 4h/24h/72h), so counting it in the
    denominator would make the sequence look worse every time traffic rose. `recovered_value` is per
    currency and never summed across currencies. Requires staff + `analytics.view`.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        status (GetAdminAnalyticsCartsStatus | Unset):
        recovered (bool | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AnalyticsCarts | Error]
    """

    kwargs = _get_kwargs(
        since=since,
        until=until,
        status=status,
        recovered=recovered,
        limit=limit,
        offset=offset,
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
    status: GetAdminAnalyticsCartsStatus | Unset = UNSET,
    recovered: bool | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> AnalyticsCarts | Error | None:
    """The basket lifecycle — abandoned, nudged and recovered — joined to the customer.

     Read from our own rows, not from the behavioural backend, because the whole value of this over
    PostHog's own UI is the join: each basket carries its org, the org's status, the owner's address,
    and the reseller above it when there is one, so a staff member can click an abandoned basket through
    to the people behind it.

    `recovery_rate` is **recovered ÷ nudged**, never recovered ÷ abandoned. A basket abandoned twenty
    minutes ago has not yet had its first follow-up (the sequence is 4h/24h/72h), so counting it in the
    denominator would make the sequence look worse every time traffic rose. `recovered_value` is per
    currency and never summed across currencies. Requires staff + `analytics.view`.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        status (GetAdminAnalyticsCartsStatus | Unset):
        recovered (bool | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AnalyticsCarts | Error
    """

    return sync_detailed(
        client=client,
        since=since,
        until=until,
        status=status,
        recovered=recovered,
        limit=limit,
        offset=offset,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    status: GetAdminAnalyticsCartsStatus | Unset = UNSET,
    recovered: bool | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[AnalyticsCarts | Error]:
    """The basket lifecycle — abandoned, nudged and recovered — joined to the customer.

     Read from our own rows, not from the behavioural backend, because the whole value of this over
    PostHog's own UI is the join: each basket carries its org, the org's status, the owner's address,
    and the reseller above it when there is one, so a staff member can click an abandoned basket through
    to the people behind it.

    `recovery_rate` is **recovered ÷ nudged**, never recovered ÷ abandoned. A basket abandoned twenty
    minutes ago has not yet had its first follow-up (the sequence is 4h/24h/72h), so counting it in the
    denominator would make the sequence look worse every time traffic rose. `recovered_value` is per
    currency and never summed across currencies. Requires staff + `analytics.view`.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        status (GetAdminAnalyticsCartsStatus | Unset):
        recovered (bool | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AnalyticsCarts | Error]
    """

    kwargs = _get_kwargs(
        since=since,
        until=until,
        status=status,
        recovered=recovered,
        limit=limit,
        offset=offset,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    status: GetAdminAnalyticsCartsStatus | Unset = UNSET,
    recovered: bool | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> AnalyticsCarts | Error | None:
    """The basket lifecycle — abandoned, nudged and recovered — joined to the customer.

     Read from our own rows, not from the behavioural backend, because the whole value of this over
    PostHog's own UI is the join: each basket carries its org, the org's status, the owner's address,
    and the reseller above it when there is one, so a staff member can click an abandoned basket through
    to the people behind it.

    `recovery_rate` is **recovered ÷ nudged**, never recovered ÷ abandoned. A basket abandoned twenty
    minutes ago has not yet had its first follow-up (the sequence is 4h/24h/72h), so counting it in the
    denominator would make the sequence look worse every time traffic rose. `recovered_value` is per
    currency and never summed across currencies. Requires staff + `analytics.view`.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        status (GetAdminAnalyticsCartsStatus | Unset):
        recovered (bool | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AnalyticsCarts | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            since=since,
            until=until,
            status=status,
            recovered=recovered,
            limit=limit,
            offset=offset,
        )
    ).parsed
