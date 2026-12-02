from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_customer_page import AdminCustomerPage
from ...models.error import Error
from ...models.list_admin_customers_ordering import ListAdminCustomersOrdering
from ...models.list_admin_customers_state import ListAdminCustomersState
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    search: str | Unset = UNSET,
    state: ListAdminCustomersState | Unset = UNSET,
    plan: str | Unset = UNSET,
    ordering: ListAdminCustomersOrdering | Unset = ListAdminCustomersOrdering.VALUE_1,
    include_internal: bool | Unset = False,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    params["search"] = search

    json_state: str | Unset = UNSET
    if not isinstance(state, Unset):
        json_state = state.value

    params["state"] = json_state

    params["plan"] = plan

    json_ordering: str | Unset = UNSET
    if not isinstance(ordering, Unset):
        json_ordering = ordering.value

    params["ordering"] = json_ordering

    params["include_internal"] = include_internal

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/customers",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminCustomerPage | Error | None:
    if response.status_code == 200:
        response_200 = AdminCustomerPage.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminCustomerPage | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    search: str | Unset = UNSET,
    state: ListAdminCustomersState | Unset = UNSET,
    plan: str | Unset = UNSET,
    ordering: ListAdminCustomersOrdering | Unset = ListAdminCustomersOrdering.VALUE_1,
    include_internal: bool | Unset = False,
) -> Response[AdminCustomerPage | Error]:
    """List customer accounts (staff, cross-tenant).

     Every customer/reseller org with its owner, site count, plan/MRR, its customer `state` (paying,
    trial, never bought, lapsed, closed), the live plans it holds with price and renewal date, and what
    it has spent. Searchable by name/email/id; cursor-paginated. Requires staff + `customer.view`.

    ⚖️ Owner, 2026-10-06 (*"the customers are full of junk test records"*): by default only STRANGERS
    are listed — our own internal, staff and test orgs are left out (`include_internal=true` adds them,
    flagged `internal`) — and closed accounts are left out unless `state=closed`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        search (str | Unset):
        state (ListAdminCustomersState | Unset):
        plan (str | Unset):
        ordering (ListAdminCustomersOrdering | Unset):  Default:
            ListAdminCustomersOrdering.VALUE_1.
        include_internal (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCustomerPage | Error]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        search=search,
        state=state,
        plan=plan,
        ordering=ordering,
        include_internal=include_internal,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    search: str | Unset = UNSET,
    state: ListAdminCustomersState | Unset = UNSET,
    plan: str | Unset = UNSET,
    ordering: ListAdminCustomersOrdering | Unset = ListAdminCustomersOrdering.VALUE_1,
    include_internal: bool | Unset = False,
) -> AdminCustomerPage | Error | None:
    """List customer accounts (staff, cross-tenant).

     Every customer/reseller org with its owner, site count, plan/MRR, its customer `state` (paying,
    trial, never bought, lapsed, closed), the live plans it holds with price and renewal date, and what
    it has spent. Searchable by name/email/id; cursor-paginated. Requires staff + `customer.view`.

    ⚖️ Owner, 2026-10-06 (*"the customers are full of junk test records"*): by default only STRANGERS
    are listed — our own internal, staff and test orgs are left out (`include_internal=true` adds them,
    flagged `internal`) — and closed accounts are left out unless `state=closed`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        search (str | Unset):
        state (ListAdminCustomersState | Unset):
        plan (str | Unset):
        ordering (ListAdminCustomersOrdering | Unset):  Default:
            ListAdminCustomersOrdering.VALUE_1.
        include_internal (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCustomerPage | Error
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        search=search,
        state=state,
        plan=plan,
        ordering=ordering,
        include_internal=include_internal,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    search: str | Unset = UNSET,
    state: ListAdminCustomersState | Unset = UNSET,
    plan: str | Unset = UNSET,
    ordering: ListAdminCustomersOrdering | Unset = ListAdminCustomersOrdering.VALUE_1,
    include_internal: bool | Unset = False,
) -> Response[AdminCustomerPage | Error]:
    """List customer accounts (staff, cross-tenant).

     Every customer/reseller org with its owner, site count, plan/MRR, its customer `state` (paying,
    trial, never bought, lapsed, closed), the live plans it holds with price and renewal date, and what
    it has spent. Searchable by name/email/id; cursor-paginated. Requires staff + `customer.view`.

    ⚖️ Owner, 2026-10-06 (*"the customers are full of junk test records"*): by default only STRANGERS
    are listed — our own internal, staff and test orgs are left out (`include_internal=true` adds them,
    flagged `internal`) — and closed accounts are left out unless `state=closed`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        search (str | Unset):
        state (ListAdminCustomersState | Unset):
        plan (str | Unset):
        ordering (ListAdminCustomersOrdering | Unset):  Default:
            ListAdminCustomersOrdering.VALUE_1.
        include_internal (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCustomerPage | Error]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        search=search,
        state=state,
        plan=plan,
        ordering=ordering,
        include_internal=include_internal,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    search: str | Unset = UNSET,
    state: ListAdminCustomersState | Unset = UNSET,
    plan: str | Unset = UNSET,
    ordering: ListAdminCustomersOrdering | Unset = ListAdminCustomersOrdering.VALUE_1,
    include_internal: bool | Unset = False,
) -> AdminCustomerPage | Error | None:
    """List customer accounts (staff, cross-tenant).

     Every customer/reseller org with its owner, site count, plan/MRR, its customer `state` (paying,
    trial, never bought, lapsed, closed), the live plans it holds with price and renewal date, and what
    it has spent. Searchable by name/email/id; cursor-paginated. Requires staff + `customer.view`.

    ⚖️ Owner, 2026-10-06 (*"the customers are full of junk test records"*): by default only STRANGERS
    are listed — our own internal, staff and test orgs are left out (`include_internal=true` adds them,
    flagged `internal`) — and closed accounts are left out unless `state=closed`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        search (str | Unset):
        state (ListAdminCustomersState | Unset):
        plan (str | Unset):
        ordering (ListAdminCustomersOrdering | Unset):  Default:
            ListAdminCustomersOrdering.VALUE_1.
        include_internal (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCustomerPage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            search=search,
            state=state,
            plan=plan,
            ordering=ordering,
            include_internal=include_internal,
        )
    ).parsed
