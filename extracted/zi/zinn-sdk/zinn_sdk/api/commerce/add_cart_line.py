from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.cart import Cart
from ...models.cart_line_create import CartLineCreate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    cart_id: UUID,
    *,
    body: CartLineCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/carts/{cart_id}/lines".format(
            cart_id=quote(str(cart_id), safe=""),
        ),
    }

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

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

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
    body: CartLineCreate,
) -> Response[Cart | Error]:
    """Add a line to a cart.

     Adds a priced line. A `hosting_plan` line needs a `plan_version_id`; a
    `domain_register`/`domain_transfer`/`domain_renew` line needs a `domain_name`, `tld` and
    `period_years`. The line shape and price are validated + stamped by the server; a bad shape (or a
    plan version with no price) is a `422`. Server capacity has no effect on adding a line: a plan is
    never refused, delayed or annotated for room before payment. A `domain_transfer` line that would be
    free under the transfer offer is also a `422` when a guard on the offer refuses it; `error.code` is
    one of `EMAIL_NOT_VERIFIED`, `NOT_IN_GOOD_STANDING`, `PREMIUM_NAME`, `CHECK_FAILED` or
    `FREE_TRANSFER_LIMIT`, and `error.refusal.key` (`refusal.freeTransfer.*`) is the sentence to show in
    the reader's language. Nothing is added to the cart by a refused call. One CDN tier per order: an
    `extra` line for a Premium CDN or Enterprise-grade CDN rung beside one already in the cart is a
    `422` with `error.refusal.key` `refusal.cart.oneCdnTier` (params `current`, `extra`); placing an
    order that holds two rungs is refused with the same key before any payment. A NEW marketplace
    package that is not reserved for you is refused: New business here has moved to Zinn Hub®: `422`
    with detail code `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/zinns/ (or `CLOSED`,
    with no address, for a branded reseller's client).

    Args:
        cart_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CartLineCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Cart | Error]
    """

    kwargs = _get_kwargs(
        cart_id=cart_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    cart_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CartLineCreate,
) -> Cart | Error | None:
    """Add a line to a cart.

     Adds a priced line. A `hosting_plan` line needs a `plan_version_id`; a
    `domain_register`/`domain_transfer`/`domain_renew` line needs a `domain_name`, `tld` and
    `period_years`. The line shape and price are validated + stamped by the server; a bad shape (or a
    plan version with no price) is a `422`. Server capacity has no effect on adding a line: a plan is
    never refused, delayed or annotated for room before payment. A `domain_transfer` line that would be
    free under the transfer offer is also a `422` when a guard on the offer refuses it; `error.code` is
    one of `EMAIL_NOT_VERIFIED`, `NOT_IN_GOOD_STANDING`, `PREMIUM_NAME`, `CHECK_FAILED` or
    `FREE_TRANSFER_LIMIT`, and `error.refusal.key` (`refusal.freeTransfer.*`) is the sentence to show in
    the reader's language. Nothing is added to the cart by a refused call. One CDN tier per order: an
    `extra` line for a Premium CDN or Enterprise-grade CDN rung beside one already in the cart is a
    `422` with `error.refusal.key` `refusal.cart.oneCdnTier` (params `current`, `extra`); placing an
    order that holds two rungs is refused with the same key before any payment. A NEW marketplace
    package that is not reserved for you is refused: New business here has moved to Zinn Hub®: `422`
    with detail code `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/zinns/ (or `CLOSED`,
    with no address, for a branded reseller's client).

    Args:
        cart_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CartLineCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Cart | Error
    """

    return sync_detailed(
        cart_id=cart_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    cart_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CartLineCreate,
) -> Response[Cart | Error]:
    """Add a line to a cart.

     Adds a priced line. A `hosting_plan` line needs a `plan_version_id`; a
    `domain_register`/`domain_transfer`/`domain_renew` line needs a `domain_name`, `tld` and
    `period_years`. The line shape and price are validated + stamped by the server; a bad shape (or a
    plan version with no price) is a `422`. Server capacity has no effect on adding a line: a plan is
    never refused, delayed or annotated for room before payment. A `domain_transfer` line that would be
    free under the transfer offer is also a `422` when a guard on the offer refuses it; `error.code` is
    one of `EMAIL_NOT_VERIFIED`, `NOT_IN_GOOD_STANDING`, `PREMIUM_NAME`, `CHECK_FAILED` or
    `FREE_TRANSFER_LIMIT`, and `error.refusal.key` (`refusal.freeTransfer.*`) is the sentence to show in
    the reader's language. Nothing is added to the cart by a refused call. One CDN tier per order: an
    `extra` line for a Premium CDN or Enterprise-grade CDN rung beside one already in the cart is a
    `422` with `error.refusal.key` `refusal.cart.oneCdnTier` (params `current`, `extra`); placing an
    order that holds two rungs is refused with the same key before any payment. A NEW marketplace
    package that is not reserved for you is refused: New business here has moved to Zinn Hub®: `422`
    with detail code `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/zinns/ (or `CLOSED`,
    with no address, for a branded reseller's client).

    Args:
        cart_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CartLineCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Cart | Error]
    """

    kwargs = _get_kwargs(
        cart_id=cart_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    cart_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CartLineCreate,
) -> Cart | Error | None:
    """Add a line to a cart.

     Adds a priced line. A `hosting_plan` line needs a `plan_version_id`; a
    `domain_register`/`domain_transfer`/`domain_renew` line needs a `domain_name`, `tld` and
    `period_years`. The line shape and price are validated + stamped by the server; a bad shape (or a
    plan version with no price) is a `422`. Server capacity has no effect on adding a line: a plan is
    never refused, delayed or annotated for room before payment. A `domain_transfer` line that would be
    free under the transfer offer is also a `422` when a guard on the offer refuses it; `error.code` is
    one of `EMAIL_NOT_VERIFIED`, `NOT_IN_GOOD_STANDING`, `PREMIUM_NAME`, `CHECK_FAILED` or
    `FREE_TRANSFER_LIMIT`, and `error.refusal.key` (`refusal.freeTransfer.*`) is the sentence to show in
    the reader's language. Nothing is added to the cart by a refused call. One CDN tier per order: an
    `extra` line for a Premium CDN or Enterprise-grade CDN rung beside one already in the cart is a
    `422` with `error.refusal.key` `refusal.cart.oneCdnTier` (params `current`, `extra`); placing an
    order that holds two rungs is refused with the same key before any payment. A NEW marketplace
    package that is not reserved for you is refused: New business here has moved to Zinn Hub®: `422`
    with detail code `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/zinns/ (or `CLOSED`,
    with no address, for a branded reseller's client).

    Args:
        cart_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CartLineCreate):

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
            body=body,
        )
    ).parsed
