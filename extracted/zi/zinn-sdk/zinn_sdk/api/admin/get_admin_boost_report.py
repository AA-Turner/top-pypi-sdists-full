import datetime
from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_boost_report import AdminBoostReport
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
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

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/boosts",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminBoostReport | Error | None:
    if response.status_code == 200:
        response_200 = AdminBoostReport.from_dict(response.json())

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
) -> Response[AdminBoostReport | Error]:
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
    org_id: UUID | Unset = UNSET,
) -> Response[AdminBoostReport | Error]:
    """Every performance boost, what it brings in by level, and what moved (staff).

     Both boost products: the whole-account PBN Performance Boost (`pbn`) and the per-site mainstream
    boost (`site`). `holders` lists every live boost — organisation, level, the site or PBN site count,
    applied vs waiting-for-room, current monthly price, since when and the renewal date. `summary` is
    per product and level: active boosts, staff comps, monthly revenue per currency (the renewing
    charges' amounts, never converted), and in the window purchases (`new`, level changes included),
    level changes, cancellations and lapses. `org_id` narrows `holders` to one customer (the customer
    page). Requires staff + `customer.view` (`docs/897` §5).

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminBoostReport | Error]
    """

    kwargs = _get_kwargs(
        since=since,
        until=until,
        org_id=org_id,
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
    org_id: UUID | Unset = UNSET,
) -> AdminBoostReport | Error | None:
    """Every performance boost, what it brings in by level, and what moved (staff).

     Both boost products: the whole-account PBN Performance Boost (`pbn`) and the per-site mainstream
    boost (`site`). `holders` lists every live boost — organisation, level, the site or PBN site count,
    applied vs waiting-for-room, current monthly price, since when and the renewal date. `summary` is
    per product and level: active boosts, staff comps, monthly revenue per currency (the renewing
    charges' amounts, never converted), and in the window purchases (`new`, level changes included),
    level changes, cancellations and lapses. `org_id` narrows `holders` to one customer (the customer
    page). Requires staff + `customer.view` (`docs/897` §5).

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminBoostReport | Error
    """

    return sync_detailed(
        client=client,
        since=since,
        until=until,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[AdminBoostReport | Error]:
    """Every performance boost, what it brings in by level, and what moved (staff).

     Both boost products: the whole-account PBN Performance Boost (`pbn`) and the per-site mainstream
    boost (`site`). `holders` lists every live boost — organisation, level, the site or PBN site count,
    applied vs waiting-for-room, current monthly price, since when and the renewal date. `summary` is
    per product and level: active boosts, staff comps, monthly revenue per currency (the renewing
    charges' amounts, never converted), and in the window purchases (`new`, level changes included),
    level changes, cancellations and lapses. `org_id` narrows `holders` to one customer (the customer
    page). Requires staff + `customer.view` (`docs/897` §5).

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminBoostReport | Error]
    """

    kwargs = _get_kwargs(
        since=since,
        until=until,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> AdminBoostReport | Error | None:
    """Every performance boost, what it brings in by level, and what moved (staff).

     Both boost products: the whole-account PBN Performance Boost (`pbn`) and the per-site mainstream
    boost (`site`). `holders` lists every live boost — organisation, level, the site or PBN site count,
    applied vs waiting-for-room, current monthly price, since when and the renewal date. `summary` is
    per product and level: active boosts, staff comps, monthly revenue per currency (the renewing
    charges' amounts, never converted), and in the window purchases (`new`, level changes included),
    level changes, cancellations and lapses. `org_id` narrows `holders` to one customer (the customer
    page). Requires staff + `customer.view` (`docs/897` §5).

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminBoostReport | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            since=since,
            until=until,
            org_id=org_id,
        )
    ).parsed
