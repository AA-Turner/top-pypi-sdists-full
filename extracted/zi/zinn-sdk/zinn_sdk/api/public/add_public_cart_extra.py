from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.public_cart import PublicCart
from ...models.public_cart_extra_create import PublicCartExtraCreate
from ...types import Response


def _get_kwargs(
    token: str,
    *,
    body: PublicCartExtraCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/cart/{token}/extra".format(
            token=quote(str(token), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PublicCart | None:
    if response.status_code == 201:
        response_201 = PublicCart.from_dict(response.json())

        return response_201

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | PublicCart]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: PublicCartExtraCreate,
) -> Response[Error | PublicCart]:
    """Add one purchasable service (an addon) to an anonymous cart.

     Owner ruling 2026-09-09: the order configuration page upsells addons *"suitable for the hosting
    type"*, and its running total has to match what checkout charges to the minor unit. That second half
    is what makes an addon a basket LINE rather than a second purchase path — a total including
    something the basket cannot hold would be a second place that adds money up.

    The price is computed by the server from the catalogue in the cart's own currency; anything sent by
    the client is ignored. Which addons this basket may buy is read from **its own plan line**, never
    from the request: this endpoint is anonymous, so a caller-supplied product line would put every PBN-
    only addon one request away from any basket. A basket with no plan in it can buy only the addons
    sold on every line.

    `422` covers all three refusals — withdrawn (no fulfilment handler is registered, so we could take
    the money and run nothing), not sold on this product line, or already in the basket. One of each
    service per basket. And one CDN tier per order: a Premium CDN or Enterprise-grade CDN rung beside
    one already in the basket is refused with `error.refusal.key` `refusal.cart.oneCdnTier` (params
    `current`, `extra`).

    Args:
        token (str):
        body (PublicCartExtraCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicCart]
    """

    kwargs = _get_kwargs(
        token=token,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: PublicCartExtraCreate,
) -> Error | PublicCart | None:
    """Add one purchasable service (an addon) to an anonymous cart.

     Owner ruling 2026-09-09: the order configuration page upsells addons *"suitable for the hosting
    type"*, and its running total has to match what checkout charges to the minor unit. That second half
    is what makes an addon a basket LINE rather than a second purchase path — a total including
    something the basket cannot hold would be a second place that adds money up.

    The price is computed by the server from the catalogue in the cart's own currency; anything sent by
    the client is ignored. Which addons this basket may buy is read from **its own plan line**, never
    from the request: this endpoint is anonymous, so a caller-supplied product line would put every PBN-
    only addon one request away from any basket. A basket with no plan in it can buy only the addons
    sold on every line.

    `422` covers all three refusals — withdrawn (no fulfilment handler is registered, so we could take
    the money and run nothing), not sold on this product line, or already in the basket. One of each
    service per basket. And one CDN tier per order: a Premium CDN or Enterprise-grade CDN rung beside
    one already in the basket is refused with `error.refusal.key` `refusal.cart.oneCdnTier` (params
    `current`, `extra`).

    Args:
        token (str):
        body (PublicCartExtraCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicCart
    """

    return sync_detailed(
        token=token,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: PublicCartExtraCreate,
) -> Response[Error | PublicCart]:
    """Add one purchasable service (an addon) to an anonymous cart.

     Owner ruling 2026-09-09: the order configuration page upsells addons *"suitable for the hosting
    type"*, and its running total has to match what checkout charges to the minor unit. That second half
    is what makes an addon a basket LINE rather than a second purchase path — a total including
    something the basket cannot hold would be a second place that adds money up.

    The price is computed by the server from the catalogue in the cart's own currency; anything sent by
    the client is ignored. Which addons this basket may buy is read from **its own plan line**, never
    from the request: this endpoint is anonymous, so a caller-supplied product line would put every PBN-
    only addon one request away from any basket. A basket with no plan in it can buy only the addons
    sold on every line.

    `422` covers all three refusals — withdrawn (no fulfilment handler is registered, so we could take
    the money and run nothing), not sold on this product line, or already in the basket. One of each
    service per basket. And one CDN tier per order: a Premium CDN or Enterprise-grade CDN rung beside
    one already in the basket is refused with `error.refusal.key` `refusal.cart.oneCdnTier` (params
    `current`, `extra`).

    Args:
        token (str):
        body (PublicCartExtraCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicCart]
    """

    kwargs = _get_kwargs(
        token=token,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: PublicCartExtraCreate,
) -> Error | PublicCart | None:
    """Add one purchasable service (an addon) to an anonymous cart.

     Owner ruling 2026-09-09: the order configuration page upsells addons *"suitable for the hosting
    type"*, and its running total has to match what checkout charges to the minor unit. That second half
    is what makes an addon a basket LINE rather than a second purchase path — a total including
    something the basket cannot hold would be a second place that adds money up.

    The price is computed by the server from the catalogue in the cart's own currency; anything sent by
    the client is ignored. Which addons this basket may buy is read from **its own plan line**, never
    from the request: this endpoint is anonymous, so a caller-supplied product line would put every PBN-
    only addon one request away from any basket. A basket with no plan in it can buy only the addons
    sold on every line.

    `422` covers all three refusals — withdrawn (no fulfilment handler is registered, so we could take
    the money and run nothing), not sold on this product line, or already in the basket. One of each
    service per basket. And one CDN tier per order: a Premium CDN or Enterprise-grade CDN rung beside
    one already in the basket is refused with `error.refusal.key` `refusal.cart.oneCdnTier` (params
    `current`, `extra`).

    Args:
        token (str):
        body (PublicCartExtraCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicCart
    """

    return (
        await asyncio_detailed(
            token=token,
            client=client,
            body=body,
        )
    ).parsed
