from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_admin_customer_slots_response_200 import GetAdminCustomerSlotsResponse200
from ...types import Response


def _get_kwargs(
    org_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/customers/{org_id}/slots".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetAdminCustomerSlotsResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAdminCustomerSlotsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetAdminCustomerSlotsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetAdminCustomerSlotsResponse200]:
    """Which plans this customer holds, and how many site slots are spent (staff).

     ⚖️ Owner, 2026-09-09: *"we need it clearer in admin ... showing what plans they have and available
    slots and things used/not used and so on"*.

    ⭐⭐ **The SAME derivation the customer's own screen and `POST /v1/sites` use.** The numbers here come
    back through the site-quota resolver the create itself refuses on, so a support agent and the
    customer looking at their dashboard cannot be reading different figures — which is worse than a
    support agent with no figure at all.

    `breakdown` splits `used` by site status, because `used` is true and incomplete on its own: a failed
    build and a site midway through a scheduled teardown each hold a slot exactly as a live site does.
    That is the question a customer asking *"why does it say I have used 37?"* is actually asking.

    Figures are always disclosed here. The customer-facing endpoint additionally filters them by tenancy
    so a client org cannot see an aggregate over its siblings; staff hold `customer.view` over the
    estate by definition. Requires staff + `customer.view`. Every read is audit-logged as
    `admin.customer.visibility.slots`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdminCustomerSlotsResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetAdminCustomerSlotsResponse200 | None:
    """Which plans this customer holds, and how many site slots are spent (staff).

     ⚖️ Owner, 2026-09-09: *"we need it clearer in admin ... showing what plans they have and available
    slots and things used/not used and so on"*.

    ⭐⭐ **The SAME derivation the customer's own screen and `POST /v1/sites` use.** The numbers here come
    back through the site-quota resolver the create itself refuses on, so a support agent and the
    customer looking at their dashboard cannot be reading different figures — which is worse than a
    support agent with no figure at all.

    `breakdown` splits `used` by site status, because `used` is true and incomplete on its own: a failed
    build and a site midway through a scheduled teardown each hold a slot exactly as a live site does.
    That is the question a customer asking *"why does it say I have used 37?"* is actually asking.

    Figures are always disclosed here. The customer-facing endpoint additionally filters them by tenancy
    so a client org cannot see an aggregate over its siblings; staff hold `customer.view` over the
    estate by definition. Requires staff + `customer.view`. Every read is audit-logged as
    `admin.customer.visibility.slots`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdminCustomerSlotsResponse200
    """

    return sync_detailed(
        org_id=org_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetAdminCustomerSlotsResponse200]:
    """Which plans this customer holds, and how many site slots are spent (staff).

     ⚖️ Owner, 2026-09-09: *"we need it clearer in admin ... showing what plans they have and available
    slots and things used/not used and so on"*.

    ⭐⭐ **The SAME derivation the customer's own screen and `POST /v1/sites` use.** The numbers here come
    back through the site-quota resolver the create itself refuses on, so a support agent and the
    customer looking at their dashboard cannot be reading different figures — which is worse than a
    support agent with no figure at all.

    `breakdown` splits `used` by site status, because `used` is true and incomplete on its own: a failed
    build and a site midway through a scheduled teardown each hold a slot exactly as a live site does.
    That is the question a customer asking *"why does it say I have used 37?"* is actually asking.

    Figures are always disclosed here. The customer-facing endpoint additionally filters them by tenancy
    so a client org cannot see an aggregate over its siblings; staff hold `customer.view` over the
    estate by definition. Requires staff + `customer.view`. Every read is audit-logged as
    `admin.customer.visibility.slots`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdminCustomerSlotsResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetAdminCustomerSlotsResponse200 | None:
    """Which plans this customer holds, and how many site slots are spent (staff).

     ⚖️ Owner, 2026-09-09: *"we need it clearer in admin ... showing what plans they have and available
    slots and things used/not used and so on"*.

    ⭐⭐ **The SAME derivation the customer's own screen and `POST /v1/sites` use.** The numbers here come
    back through the site-quota resolver the create itself refuses on, so a support agent and the
    customer looking at their dashboard cannot be reading different figures — which is worse than a
    support agent with no figure at all.

    `breakdown` splits `used` by site status, because `used` is true and incomplete on its own: a failed
    build and a site midway through a scheduled teardown each hold a slot exactly as a live site does.
    That is the question a customer asking *"why does it say I have used 37?"* is actually asking.

    Figures are always disclosed here. The customer-facing endpoint additionally filters them by tenancy
    so a client org cannot see an aggregate over its siblings; staff hold `customer.view` over the
    estate by definition. Requires staff + `customer.view`. Every read is audit-logged as
    `admin.customer.visibility.slots`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdminCustomerSlotsResponse200
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
        )
    ).parsed
