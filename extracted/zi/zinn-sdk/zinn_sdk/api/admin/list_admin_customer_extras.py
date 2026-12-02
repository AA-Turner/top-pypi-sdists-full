from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_admin_customer_extras_response_200 import ListAdminCustomerExtrasResponse200
from ...types import Response


def _get_kwargs(
    org_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/customers/{org_id}/extras".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdminCustomerExtrasResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdminCustomerExtrasResponse200.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListAdminCustomerExtrasResponse200]:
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
) -> Response[Error | ListAdminCustomerExtrasResponse200]:
    """Every service one customer holds, with each purchase id (staff).

     The customer's add-on purchases, **newest first**: bought and comped, open and finished, each with
    its purchase `id`, its captured price and, on a comp, its `comp_ends_at`. This is the read
    `setExtraCompEnd` is keyed on; Customer 360 lists it with a "Set end date" action on each comp. The
    window is capped at 500 rows and `total` always carries the true count, so a long list says so
    rather than looking finished. Requires staff + `billing.entitlement.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdminCustomerExtrasResponse200]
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
) -> Error | ListAdminCustomerExtrasResponse200 | None:
    """Every service one customer holds, with each purchase id (staff).

     The customer's add-on purchases, **newest first**: bought and comped, open and finished, each with
    its purchase `id`, its captured price and, on a comp, its `comp_ends_at`. This is the read
    `setExtraCompEnd` is keyed on; Customer 360 lists it with a "Set end date" action on each comp. The
    window is capped at 500 rows and `total` always carries the true count, so a long list says so
    rather than looking finished. Requires staff + `billing.entitlement.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdminCustomerExtrasResponse200
    """

    return sync_detailed(
        org_id=org_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAdminCustomerExtrasResponse200]:
    """Every service one customer holds, with each purchase id (staff).

     The customer's add-on purchases, **newest first**: bought and comped, open and finished, each with
    its purchase `id`, its captured price and, on a comp, its `comp_ends_at`. This is the read
    `setExtraCompEnd` is keyed on; Customer 360 lists it with a "Set end date" action on each comp. The
    window is capped at 500 rows and `total` always carries the true count, so a long list says so
    rather than looking finished. Requires staff + `billing.entitlement.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdminCustomerExtrasResponse200]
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
) -> Error | ListAdminCustomerExtrasResponse200 | None:
    """Every service one customer holds, with each purchase id (staff).

     The customer's add-on purchases, **newest first**: bought and comped, open and finished, each with
    its purchase `id`, its captured price and, on a comp, its `comp_ends_at`. This is the read
    `setExtraCompEnd` is keyed on; Customer 360 lists it with a "Set end date" action on each comp. The
    window is capped at 500 rows and `total` always carries the true count, so a long list says so
    rather than looking finished. Requires staff + `billing.entitlement.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdminCustomerExtrasResponse200
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
        )
    ).parsed
