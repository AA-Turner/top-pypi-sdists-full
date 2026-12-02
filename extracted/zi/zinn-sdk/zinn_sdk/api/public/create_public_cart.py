from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.public_cart import PublicCart
from ...models.public_cart_create import PublicCartCreate
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: PublicCartCreate | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/cart",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PublicCart | None:
    if response.status_code == 201:
        response_201 = PublicCart.from_dict(response.json())

        return response_201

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
    *,
    client: AuthenticatedClient | Client,
    body: PublicCartCreate | Unset = UNSET,
) -> Response[Error | PublicCart]:
    """Open an anonymous cart.

     Creates an empty cart with **no organization and no user** and returns its opaque bearer `token`.
    The token is returned **only here** — nothing can re-derive it from the cart afterwards, so a client
    that loses it has lost the cart. It is a credential: treat it like one. The cart expires at
    `expires_at` (24 hours).
    **Cross-origin callers.** Besides zinndigital.com, this route answers the browsers of the hosting
    sites' on-page free trial — zinnhosting.com, zinnhosting.co.uk and the zinndigital country sites
    (`engine.api.trial_cors`, list generated from the product-sites registry into
    `engine/engine/api/trial_origins.json`). Exact origins only, never credentials; the route's own
    budgets, Turnstile and trial guard apply unchanged (docs/749 §16).

    Args:
        body (PublicCartCreate | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicCart]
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
    body: PublicCartCreate | Unset = UNSET,
) -> Error | PublicCart | None:
    """Open an anonymous cart.

     Creates an empty cart with **no organization and no user** and returns its opaque bearer `token`.
    The token is returned **only here** — nothing can re-derive it from the cart afterwards, so a client
    that loses it has lost the cart. It is a credential: treat it like one. The cart expires at
    `expires_at` (24 hours).
    **Cross-origin callers.** Besides zinndigital.com, this route answers the browsers of the hosting
    sites' on-page free trial — zinnhosting.com, zinnhosting.co.uk and the zinndigital country sites
    (`engine.api.trial_cors`, list generated from the product-sites registry into
    `engine/engine/api/trial_origins.json`). Exact origins only, never credentials; the route's own
    budgets, Turnstile and trial guard apply unchanged (docs/749 §16).

    Args:
        body (PublicCartCreate | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicCart
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PublicCartCreate | Unset = UNSET,
) -> Response[Error | PublicCart]:
    """Open an anonymous cart.

     Creates an empty cart with **no organization and no user** and returns its opaque bearer `token`.
    The token is returned **only here** — nothing can re-derive it from the cart afterwards, so a client
    that loses it has lost the cart. It is a credential: treat it like one. The cart expires at
    `expires_at` (24 hours).
    **Cross-origin callers.** Besides zinndigital.com, this route answers the browsers of the hosting
    sites' on-page free trial — zinnhosting.com, zinnhosting.co.uk and the zinndigital country sites
    (`engine.api.trial_cors`, list generated from the product-sites registry into
    `engine/engine/api/trial_origins.json`). Exact origins only, never credentials; the route's own
    budgets, Turnstile and trial guard apply unchanged (docs/749 §16).

    Args:
        body (PublicCartCreate | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicCart]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PublicCartCreate | Unset = UNSET,
) -> Error | PublicCart | None:
    """Open an anonymous cart.

     Creates an empty cart with **no organization and no user** and returns its opaque bearer `token`.
    The token is returned **only here** — nothing can re-derive it from the cart afterwards, so a client
    that loses it has lost the cart. It is a credential: treat it like one. The cart expires at
    `expires_at` (24 hours).
    **Cross-origin callers.** Besides zinndigital.com, this route answers the browsers of the hosting
    sites' on-page free trial — zinnhosting.com, zinnhosting.co.uk and the zinndigital country sites
    (`engine.api.trial_cors`, list generated from the product-sites registry into
    `engine/engine/api/trial_origins.json`). Exact origins only, never credentials; the route's own
    budgets, Turnstile and trial guard apply unchanged (docs/749 §16).

    Args:
        body (PublicCartCreate | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicCart
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
