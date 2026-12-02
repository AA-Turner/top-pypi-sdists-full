from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_customer_seller_status import AdminCustomerSellerStatus
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    org_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/marketplace/customers/{org_id}/seller".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminCustomerSellerStatus | Error | None:
    if response.status_code == 200:
        response_200 = AdminCustomerSellerStatus.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminCustomerSellerStatus | Error]:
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
) -> Response[AdminCustomerSellerStatus | Error]:
    """Whether this customer sells, and whether we can pay them.

     docs/82 §7a: *"look up any customer and see at a glance whether they are a seller, and their
    verification state."* This is that glance, on the customer screen, in one call.

    ⭐ `is_seller: false` is a first-class `200`, not a `404`. The question is asked about **every**
    customer, and an error status for the common case would make the customer screen render an error
    block for most of the customer base.

    Args:
        org_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCustomerSellerStatus | Error]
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
) -> AdminCustomerSellerStatus | Error | None:
    """Whether this customer sells, and whether we can pay them.

     docs/82 §7a: *"look up any customer and see at a glance whether they are a seller, and their
    verification state."* This is that glance, on the customer screen, in one call.

    ⭐ `is_seller: false` is a first-class `200`, not a `404`. The question is asked about **every**
    customer, and an error status for the common case would make the customer screen render an error
    block for most of the customer base.

    Args:
        org_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCustomerSellerStatus | Error
    """

    return sync_detailed(
        org_id=org_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminCustomerSellerStatus | Error]:
    """Whether this customer sells, and whether we can pay them.

     docs/82 §7a: *"look up any customer and see at a glance whether they are a seller, and their
    verification state."* This is that glance, on the customer screen, in one call.

    ⭐ `is_seller: false` is a first-class `200`, not a `404`. The question is asked about **every**
    customer, and an error status for the common case would make the customer screen render an error
    block for most of the customer base.

    Args:
        org_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCustomerSellerStatus | Error]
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
) -> AdminCustomerSellerStatus | Error | None:
    """Whether this customer sells, and whether we can pay them.

     docs/82 §7a: *"look up any customer and see at a glance whether they are a seller, and their
    verification state."* This is that glance, on the customer screen, in one call.

    ⭐ `is_seller: false` is a first-class `200`, not a `404`. The question is asked about **every**
    customer, and an error status for the common case would make the customer screen render an error
    block for most of the customer base.

    Args:
        org_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCustomerSellerStatus | Error
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
        )
    ).parsed
