from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_customer_create import AdminCustomerCreate
from ...models.admin_customer_created import AdminCustomerCreated
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AdminCustomerCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/customers",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminCustomerCreated | Error | None:
    if response.status_code == 201:
        response_201 = AdminCustomerCreated.from_dict(response.json())

        return response_201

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
) -> Response[AdminCustomerCreated | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminCustomerCreate,
) -> Response[AdminCustomerCreated | Error]:
    """Open an empty ROOT customer account (staff-arranged; no members yet).

     For a customer staff are moving in before they have signed in: `parent_org = null`, `type =
    customer`, the chosen currency, no members, optionally a billing country. Invite its first owner
    with `createAdminCustomerOwnerInvitation`. Audit-logged with the reason. Requires the staff key
    `billing.entitlement.manage` granted through a staff org.

    Args:
        body (AdminCustomerCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCustomerCreated | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: AdminCustomerCreate,
) -> AdminCustomerCreated | Error | None:
    """Open an empty ROOT customer account (staff-arranged; no members yet).

     For a customer staff are moving in before they have signed in: `parent_org = null`, `type =
    customer`, the chosen currency, no members, optionally a billing country. Invite its first owner
    with `createAdminCustomerOwnerInvitation`. Audit-logged with the reason. Requires the staff key
    `billing.entitlement.manage` granted through a staff org.

    Args:
        body (AdminCustomerCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCustomerCreated | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminCustomerCreate,
) -> Response[AdminCustomerCreated | Error]:
    """Open an empty ROOT customer account (staff-arranged; no members yet).

     For a customer staff are moving in before they have signed in: `parent_org = null`, `type =
    customer`, the chosen currency, no members, optionally a billing country. Invite its first owner
    with `createAdminCustomerOwnerInvitation`. Audit-logged with the reason. Requires the staff key
    `billing.entitlement.manage` granted through a staff org.

    Args:
        body (AdminCustomerCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCustomerCreated | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AdminCustomerCreate,
) -> AdminCustomerCreated | Error | None:
    """Open an empty ROOT customer account (staff-arranged; no members yet).

     For a customer staff are moving in before they have signed in: `parent_org = null`, `type =
    customer`, the chosen currency, no members, optionally a billing country. Invite its first owner
    with `createAdminCustomerOwnerInvitation`. Audit-logged with the reason. Requires the staff key
    `billing.entitlement.manage` granted through a staff org.

    Args:
        body (AdminCustomerCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCustomerCreated | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
