from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.public_cart import PublicCart
from ...models.public_cart_plan_create import PublicCartPlanCreate
from ...types import Response


def _get_kwargs(
    token: str,
    *,
    body: PublicCartPlanCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/cart/{token}/plan".format(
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
    body: PublicCartPlanCreate,
) -> Response[Error | PublicCart]:
    """Add a hosting plan, or a free trial of one, to an anonymous cart.

     Owner ruling D-W15-2: hosting, free trials and domains go through ONE public checkout, so a visitor
    never has to sign up in the app before they can buy. The price is computed by the server from the
    pinned plan VERSION in the cart's own currency; anything sent by the client is ignored. A basket may
    hold several plans, any mix of product lines (P1-082, ADR 0036): each plan line becomes its own
    subscription. A free trial goes in a basket on its own and a free plan is added once; either refusal
    is a `422`. `trial: true` prices the line at **zero** and is refused (`422`) on a plan that does not
    offer a trial — eligibility is read from the catalogue, never taken on trust.
    **Cross-origin callers.** Besides zinndigital.com, this route answers the browsers of the hosting
    sites' on-page free trial — zinnhosting.com, zinnhosting.co.uk and the zinndigital country sites
    (`engine.api.trial_cors`, list generated from the product-sites registry into
    `engine/engine/api/trial_origins.json`). Exact origins only, never credentials; the route's own
    budgets, Turnstile and trial guard apply unchanged (docs/749 §16).

    Args:
        token (str):
        body (PublicCartPlanCreate):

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
    body: PublicCartPlanCreate,
) -> Error | PublicCart | None:
    """Add a hosting plan, or a free trial of one, to an anonymous cart.

     Owner ruling D-W15-2: hosting, free trials and domains go through ONE public checkout, so a visitor
    never has to sign up in the app before they can buy. The price is computed by the server from the
    pinned plan VERSION in the cart's own currency; anything sent by the client is ignored. A basket may
    hold several plans, any mix of product lines (P1-082, ADR 0036): each plan line becomes its own
    subscription. A free trial goes in a basket on its own and a free plan is added once; either refusal
    is a `422`. `trial: true` prices the line at **zero** and is refused (`422`) on a plan that does not
    offer a trial — eligibility is read from the catalogue, never taken on trust.
    **Cross-origin callers.** Besides zinndigital.com, this route answers the browsers of the hosting
    sites' on-page free trial — zinnhosting.com, zinnhosting.co.uk and the zinndigital country sites
    (`engine.api.trial_cors`, list generated from the product-sites registry into
    `engine/engine/api/trial_origins.json`). Exact origins only, never credentials; the route's own
    budgets, Turnstile and trial guard apply unchanged (docs/749 §16).

    Args:
        token (str):
        body (PublicCartPlanCreate):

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
    body: PublicCartPlanCreate,
) -> Response[Error | PublicCart]:
    """Add a hosting plan, or a free trial of one, to an anonymous cart.

     Owner ruling D-W15-2: hosting, free trials and domains go through ONE public checkout, so a visitor
    never has to sign up in the app before they can buy. The price is computed by the server from the
    pinned plan VERSION in the cart's own currency; anything sent by the client is ignored. A basket may
    hold several plans, any mix of product lines (P1-082, ADR 0036): each plan line becomes its own
    subscription. A free trial goes in a basket on its own and a free plan is added once; either refusal
    is a `422`. `trial: true` prices the line at **zero** and is refused (`422`) on a plan that does not
    offer a trial — eligibility is read from the catalogue, never taken on trust.
    **Cross-origin callers.** Besides zinndigital.com, this route answers the browsers of the hosting
    sites' on-page free trial — zinnhosting.com, zinnhosting.co.uk and the zinndigital country sites
    (`engine.api.trial_cors`, list generated from the product-sites registry into
    `engine/engine/api/trial_origins.json`). Exact origins only, never credentials; the route's own
    budgets, Turnstile and trial guard apply unchanged (docs/749 §16).

    Args:
        token (str):
        body (PublicCartPlanCreate):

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
    body: PublicCartPlanCreate,
) -> Error | PublicCart | None:
    """Add a hosting plan, or a free trial of one, to an anonymous cart.

     Owner ruling D-W15-2: hosting, free trials and domains go through ONE public checkout, so a visitor
    never has to sign up in the app before they can buy. The price is computed by the server from the
    pinned plan VERSION in the cart's own currency; anything sent by the client is ignored. A basket may
    hold several plans, any mix of product lines (P1-082, ADR 0036): each plan line becomes its own
    subscription. A free trial goes in a basket on its own and a free plan is added once; either refusal
    is a `422`. `trial: true` prices the line at **zero** and is refused (`422`) on a plan that does not
    offer a trial — eligibility is read from the catalogue, never taken on trust.
    **Cross-origin callers.** Besides zinndigital.com, this route answers the browsers of the hosting
    sites' on-page free trial — zinnhosting.com, zinnhosting.co.uk and the zinndigital country sites
    (`engine.api.trial_cors`, list generated from the product-sites registry into
    `engine/engine/api/trial_origins.json`). Exact origins only, never credentials; the route's own
    budgets, Turnstile and trial guard apply unchanged (docs/749 §16).

    Args:
        token (str):
        body (PublicCartPlanCreate):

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
