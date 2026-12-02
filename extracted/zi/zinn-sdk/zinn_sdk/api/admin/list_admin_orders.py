from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_order_page import AdminOrderPage
from ...models.error import Error
from ...models.order_status import OrderStatus
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: OrderStatus | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    search: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["search"] = search

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/orders",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdminOrderPage | Error | None:
    if response.status_code == 200:
        response_200 = AdminOrderPage.from_dict(response.json())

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
) -> Response[AdminOrderPage | Error]:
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
    status: OrderStatus | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    search: str | Unset = UNSET,
) -> Response[AdminOrderPage | Error]:
    """List every order on the platform (staff, cross-tenant).

     Newest first, cursor-paginated. Filter by status or organization, or search by order reference or
    organization name. Each row carries the latest fulfilment run's status, so a part-delivered order is
    visible from the list. Requires staff + `customer.view` (#7255).

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (OrderStatus | Unset): An order's lifecycle state (docs/31 §4.3).
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        search (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminOrderPage | Error]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        status=status,
        org_id=org_id,
        search=search,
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
    status: OrderStatus | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    search: str | Unset = UNSET,
) -> AdminOrderPage | Error | None:
    """List every order on the platform (staff, cross-tenant).

     Newest first, cursor-paginated. Filter by status or organization, or search by order reference or
    organization name. Each row carries the latest fulfilment run's status, so a part-delivered order is
    visible from the list. Requires staff + `customer.view` (#7255).

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (OrderStatus | Unset): An order's lifecycle state (docs/31 §4.3).
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        search (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminOrderPage | Error
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        status=status,
        org_id=org_id,
        search=search,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: OrderStatus | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    search: str | Unset = UNSET,
) -> Response[AdminOrderPage | Error]:
    """List every order on the platform (staff, cross-tenant).

     Newest first, cursor-paginated. Filter by status or organization, or search by order reference or
    organization name. Each row carries the latest fulfilment run's status, so a part-delivered order is
    visible from the list. Requires staff + `customer.view` (#7255).

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (OrderStatus | Unset): An order's lifecycle state (docs/31 §4.3).
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        search (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminOrderPage | Error]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        status=status,
        org_id=org_id,
        search=search,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: OrderStatus | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    search: str | Unset = UNSET,
) -> AdminOrderPage | Error | None:
    """List every order on the platform (staff, cross-tenant).

     Newest first, cursor-paginated. Filter by status or organization, or search by order reference or
    organization name. Each row carries the latest fulfilment run's status, so a part-delivered order is
    visible from the list. Requires staff + `customer.view` (#7255).

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (OrderStatus | Unset): An order's lifecycle state (docs/31 §4.3).
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        search (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminOrderPage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            status=status,
            org_id=org_id,
            search=search,
        )
    ).parsed
