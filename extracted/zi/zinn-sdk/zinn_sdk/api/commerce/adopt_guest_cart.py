from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.cart_adopt import CartAdopt
from ...models.cart_adopt_result import CartAdoptResult
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: CartAdopt,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/carts/adopt",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CartAdoptResult | Error | None:
    if response.status_code == 200:
        response_200 = CartAdoptResult.from_dict(response.json())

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
) -> Response[CartAdoptResult | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CartAdopt,
) -> Response[CartAdoptResult | Error]:
    """Carry a guest basket into the signed-in account.

     Moves the items of an anonymous guest cart into the caller's organization cart, so a visitor who
    built a basket on the public site and then signed in continues instead of starting again (`docs/87`
    §575, #2599).

    ⛔ **Two credentials, both required.** The raw cart `token` proves the caller built the basket; the
    authenticated principal decides which organization it lands in. Neither alone is sufficient — a
    token cannot name a destination and a session cannot claim a basket it never held.

    One-way and idempotent: the guest cart is closed under a conditional update, so a double-submit or a
    refresh adopts once. Requires `billing.payment.manage`.

    ⛔ Declared before `/v1/carts/{cartId}` so the literal `adopt` is not read as a cart id.

    Args:
        body (CartAdopt): Claim an anonymous guest basket for the signed-in organization.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CartAdoptResult | Error]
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
    body: CartAdopt,
) -> CartAdoptResult | Error | None:
    """Carry a guest basket into the signed-in account.

     Moves the items of an anonymous guest cart into the caller's organization cart, so a visitor who
    built a basket on the public site and then signed in continues instead of starting again (`docs/87`
    §575, #2599).

    ⛔ **Two credentials, both required.** The raw cart `token` proves the caller built the basket; the
    authenticated principal decides which organization it lands in. Neither alone is sufficient — a
    token cannot name a destination and a session cannot claim a basket it never held.

    One-way and idempotent: the guest cart is closed under a conditional update, so a double-submit or a
    refresh adopts once. Requires `billing.payment.manage`.

    ⛔ Declared before `/v1/carts/{cartId}` so the literal `adopt` is not read as a cart id.

    Args:
        body (CartAdopt): Claim an anonymous guest basket for the signed-in organization.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CartAdoptResult | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CartAdopt,
) -> Response[CartAdoptResult | Error]:
    """Carry a guest basket into the signed-in account.

     Moves the items of an anonymous guest cart into the caller's organization cart, so a visitor who
    built a basket on the public site and then signed in continues instead of starting again (`docs/87`
    §575, #2599).

    ⛔ **Two credentials, both required.** The raw cart `token` proves the caller built the basket; the
    authenticated principal decides which organization it lands in. Neither alone is sufficient — a
    token cannot name a destination and a session cannot claim a basket it never held.

    One-way and idempotent: the guest cart is closed under a conditional update, so a double-submit or a
    refresh adopts once. Requires `billing.payment.manage`.

    ⛔ Declared before `/v1/carts/{cartId}` so the literal `adopt` is not read as a cart id.

    Args:
        body (CartAdopt): Claim an anonymous guest basket for the signed-in organization.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CartAdoptResult | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: CartAdopt,
) -> CartAdoptResult | Error | None:
    """Carry a guest basket into the signed-in account.

     Moves the items of an anonymous guest cart into the caller's organization cart, so a visitor who
    built a basket on the public site and then signed in continues instead of starting again (`docs/87`
    §575, #2599).

    ⛔ **Two credentials, both required.** The raw cart `token` proves the caller built the basket; the
    authenticated principal decides which organization it lands in. Neither alone is sufficient — a
    token cannot name a destination and a session cannot claim a basket it never held.

    One-way and idempotent: the guest cart is closed under a conditional update, so a double-submit or a
    refresh adopts once. Requires `billing.payment.manage`.

    ⛔ Declared before `/v1/carts/{cartId}` so the literal `adopt` is not read as a cart id.

    Args:
        body (CartAdopt): Claim an anonymous guest basket for the signed-in organization.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CartAdoptResult | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
