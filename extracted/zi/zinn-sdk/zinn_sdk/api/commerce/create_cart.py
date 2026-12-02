from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.cart import Cart
from ...models.cart_create import CartCreate
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: CartCreate | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/carts",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Cart | Error | None:
    if response.status_code == 201:
        response_201 = Cart.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Cart | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CartCreate | Unset = UNSET,
) -> Response[Cart | Error]:
    """Open a shopping cart.

     Creates an empty open cart for the organization. With no `currency` in the body it opens in the
    organization's billing currency (`default_currency`), never the display header (CHK-D r10); when
    that is outside the currencies its reseller offers clients, it opens in the quoted currency. A body
    `currency` outside that offering is refused with 422 `refusal.commerce.currencyOffer`
    (VERIFY-X1272), so a cart never opens in a currency the plan was not quoted in. Prices on its lines
    are server-authoritative and re-computed on every read (the client price is never trusted). Requires
    `billing.payment.manage`.

    Args:
        body (CartCreate | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Cart | Error]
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
    body: CartCreate | Unset = UNSET,
) -> Cart | Error | None:
    """Open a shopping cart.

     Creates an empty open cart for the organization. With no `currency` in the body it opens in the
    organization's billing currency (`default_currency`), never the display header (CHK-D r10); when
    that is outside the currencies its reseller offers clients, it opens in the quoted currency. A body
    `currency` outside that offering is refused with 422 `refusal.commerce.currencyOffer`
    (VERIFY-X1272), so a cart never opens in a currency the plan was not quoted in. Prices on its lines
    are server-authoritative and re-computed on every read (the client price is never trusted). Requires
    `billing.payment.manage`.

    Args:
        body (CartCreate | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Cart | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CartCreate | Unset = UNSET,
) -> Response[Cart | Error]:
    """Open a shopping cart.

     Creates an empty open cart for the organization. With no `currency` in the body it opens in the
    organization's billing currency (`default_currency`), never the display header (CHK-D r10); when
    that is outside the currencies its reseller offers clients, it opens in the quoted currency. A body
    `currency` outside that offering is refused with 422 `refusal.commerce.currencyOffer`
    (VERIFY-X1272), so a cart never opens in a currency the plan was not quoted in. Prices on its lines
    are server-authoritative and re-computed on every read (the client price is never trusted). Requires
    `billing.payment.manage`.

    Args:
        body (CartCreate | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Cart | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: CartCreate | Unset = UNSET,
) -> Cart | Error | None:
    """Open a shopping cart.

     Creates an empty open cart for the organization. With no `currency` in the body it opens in the
    organization's billing currency (`default_currency`), never the display header (CHK-D r10); when
    that is outside the currencies its reseller offers clients, it opens in the quoted currency. A body
    `currency` outside that offering is refused with 422 `refusal.commerce.currencyOffer`
    (VERIFY-X1272), so a cart never opens in a currency the plan was not quoted in. Prices on its lines
    are server-authoritative and re-computed on every read (the client price is never trusted). Requires
    `billing.payment.manage`.

    Args:
        body (CartCreate | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Cart | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
