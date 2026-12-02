from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.cart import Cart
from ...models.error import Error
from ...models.promo_code_set import PromoCodeSet
from ...types import Response


def _get_kwargs(
    cart_id: UUID,
    *,
    body: PromoCodeSet,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/carts/{cart_id}/promo-code".format(
            cart_id=quote(str(cart_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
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
    cart_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PromoCodeSet,
) -> Response[Cart | Error]:
    """Type a discount code into a cart.

     Applies a hosting/SEO-tool coupon (docs/1311) to the basket. The saving is taken off the FIRST
    billing period of each eligible line only; renewals are never discounted, and VAT is computed on the
    discounted net at checkout. A code that cannot apply to this customer at all is a `422` whose
    `details[0].code` is one of `not_found`, `inactive`, `not_started`, `expired`, `exhausted`,
    `already_used`. A code that applies to nothing in the basket YET is accepted and reported on
    `Cart.coupon.reason` (`not_eligible`, `currency_mismatch`), because a customer may type it before
    choosing the plan. A domain promotion code is accepted here too and priced by the domain path.

    Args:
        cart_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PromoCodeSet):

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
    body: PromoCodeSet,
) -> Cart | Error | None:
    """Type a discount code into a cart.

     Applies a hosting/SEO-tool coupon (docs/1311) to the basket. The saving is taken off the FIRST
    billing period of each eligible line only; renewals are never discounted, and VAT is computed on the
    discounted net at checkout. A code that cannot apply to this customer at all is a `422` whose
    `details[0].code` is one of `not_found`, `inactive`, `not_started`, `expired`, `exhausted`,
    `already_used`. A code that applies to nothing in the basket YET is accepted and reported on
    `Cart.coupon.reason` (`not_eligible`, `currency_mismatch`), because a customer may type it before
    choosing the plan. A domain promotion code is accepted here too and priced by the domain path.

    Args:
        cart_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PromoCodeSet):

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
    body: PromoCodeSet,
) -> Response[Cart | Error]:
    """Type a discount code into a cart.

     Applies a hosting/SEO-tool coupon (docs/1311) to the basket. The saving is taken off the FIRST
    billing period of each eligible line only; renewals are never discounted, and VAT is computed on the
    discounted net at checkout. A code that cannot apply to this customer at all is a `422` whose
    `details[0].code` is one of `not_found`, `inactive`, `not_started`, `expired`, `exhausted`,
    `already_used`. A code that applies to nothing in the basket YET is accepted and reported on
    `Cart.coupon.reason` (`not_eligible`, `currency_mismatch`), because a customer may type it before
    choosing the plan. A domain promotion code is accepted here too and priced by the domain path.

    Args:
        cart_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PromoCodeSet):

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
    body: PromoCodeSet,
) -> Cart | Error | None:
    """Type a discount code into a cart.

     Applies a hosting/SEO-tool coupon (docs/1311) to the basket. The saving is taken off the FIRST
    billing period of each eligible line only; renewals are never discounted, and VAT is computed on the
    discounted net at checkout. A code that cannot apply to this customer at all is a `422` whose
    `details[0].code` is one of `not_found`, `inactive`, `not_started`, `expired`, `exhausted`,
    `already_used`. A code that applies to nothing in the basket YET is accepted and reported on
    `Cart.coupon.reason` (`not_eligible`, `currency_mismatch`), because a customer may type it before
    choosing the plan. A domain promotion code is accepted here too and priced by the domain path.

    Args:
        cart_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PromoCodeSet):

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
