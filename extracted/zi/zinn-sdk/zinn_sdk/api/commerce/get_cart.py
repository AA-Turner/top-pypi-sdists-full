from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.cart import Cart
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    cart_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/carts/{cart_id}".format(
            cart_id=quote(str(cart_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Cart | Error | None:
    if response.status_code == 200:
        response_200 = Cart.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Cart | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    cart_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Cart | Error]:
    """Get a cart.

     Returns the cart with its lines re-priced from the live catalog and its pre-tax totals. An open cart
    is always priced in the account currency (the organization's billing currency): a cart opened in
    another currency is re-priced from the catalog in the account currency on read, all lines or none; a
    cart that cannot be priced in it keeps its own currency (P2-056).

    Args:
        cart_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Cart | Error]
    """

    kwargs = _get_kwargs(
        cart_id=cart_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    cart_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Cart | Error | None:
    """Get a cart.

     Returns the cart with its lines re-priced from the live catalog and its pre-tax totals. An open cart
    is always priced in the account currency (the organization's billing currency): a cart opened in
    another currency is re-priced from the catalog in the account currency on read, all lines or none; a
    cart that cannot be priced in it keeps its own currency (P2-056).

    Args:
        cart_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Cart | Error
    """

    return sync_detailed(
        cart_id=cart_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    cart_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Cart | Error]:
    """Get a cart.

     Returns the cart with its lines re-priced from the live catalog and its pre-tax totals. An open cart
    is always priced in the account currency (the organization's billing currency): a cart opened in
    another currency is re-priced from the catalog in the account currency on read, all lines or none; a
    cart that cannot be priced in it keeps its own currency (P2-056).

    Args:
        cart_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Cart | Error]
    """

    kwargs = _get_kwargs(
        cart_id=cart_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    cart_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Cart | Error | None:
    """Get a cart.

     Returns the cart with its lines re-priced from the live catalog and its pre-tax totals. An open cart
    is always priced in the account currency (the organization's billing currency): a cart opened in
    another currency is re-priced from the catalog in the account currency on read, all lines or none; a
    cart that cannot be priced in it keeps its own currency (P2-056).

    Args:
        cart_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Cart | Error
    """

    return (
        await asyncio_detailed(
            cart_id=cart_id,
            client=client,
        )
    ).parsed
