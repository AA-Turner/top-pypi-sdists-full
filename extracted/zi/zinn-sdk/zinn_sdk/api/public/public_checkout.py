from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.public_checkout_request import PublicCheckoutRequest
from ...models.public_checkout_result import PublicCheckoutResult
from ...types import Response


def _get_kwargs(
    *,
    body: PublicCheckoutRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/checkout",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PublicCheckoutResult | None:
    if response.status_code == 201:
        response_201 = PublicCheckoutResult.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PublicCheckoutResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PublicCheckoutRequest,
) -> Response[Error | PublicCheckoutResult]:
    """Check out as a guest — create the account and place the order.

     Converts an anonymous cart into a real tenant: it **creates the organization and the user at this
    point**, captures the billing details, and places an immutable order. Availability is **re-verified
    live** against the registrar first, so a name taken while the customer was typing aborts the whole
    call (`409`) with nothing created. Tax is computed against `billing.country` (§2.8).

    **It never takes a card, and what it does next depends entirely on the total.** The response is
    `{order_id, org_id, next}` plus the order's own `currency`, `subtotal_minor`, `tax_minor` and
    `total_minor`:

    - `"payment"` — the order has something to pay and is left `pending_payment`.
      Taking payment is the authenticated step that follows, because a brand-new
      organization has no payment mandate on file.

    - `"done"` — the total is **zero** (a free trial, a zero-priced plan, a 100%
      discount), so the order is **settled and provisioned inside this call**: a zero
      `Payment` is recorded, the order becomes `paid`, and the fulfilment workflow
      starts. No gateway is contacted — a brand-new organization has none to resolve,
      and there is nothing to charge. Owner ruling 2026-08-09: *a free trial takes no
      card and starts immediately.*


    ⛔ Between that ruling and 2026-08-12 this endpoint answered `"done"` and performed **none** of it —
    the order stayed `pending_payment` with no payment, no fulfilment and no workflow, so the customer
    was told their trial had started and no site was ever built. Anything that keys off `next` should
    key off it alone; the order state now follows it.

    **Idempotent on the cart.** A double-submit — concurrent or an hour later — produces one
    organization, one user and one order; the repeat returns the same ids. There is no `Idempotency-Key`
    header to send: the cart token *is* the key.

    If the email already has an account the call is refused with `409` and nothing is created: the
    purchase must be completed signed in, so that an unauthenticated request can never attach an order
    to somebody else's tenant. The cart stays open.
    **Cross-origin callers.** Besides zinndigital.com, this route answers the browsers of the hosting
    sites' on-page free trial — zinnhosting.com, zinnhosting.co.uk and the zinndigital country sites
    (`engine.api.trial_cors`, list generated from the product-sites registry into
    `engine/engine/api/trial_origins.json`). Exact origins only, never credentials; the route's own
    budgets, Turnstile and trial guard apply unchanged (docs/749 §16).

    Args:
        body (PublicCheckoutRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicCheckoutResult]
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
    body: PublicCheckoutRequest,
) -> Error | PublicCheckoutResult | None:
    """Check out as a guest — create the account and place the order.

     Converts an anonymous cart into a real tenant: it **creates the organization and the user at this
    point**, captures the billing details, and places an immutable order. Availability is **re-verified
    live** against the registrar first, so a name taken while the customer was typing aborts the whole
    call (`409`) with nothing created. Tax is computed against `billing.country` (§2.8).

    **It never takes a card, and what it does next depends entirely on the total.** The response is
    `{order_id, org_id, next}` plus the order's own `currency`, `subtotal_minor`, `tax_minor` and
    `total_minor`:

    - `"payment"` — the order has something to pay and is left `pending_payment`.
      Taking payment is the authenticated step that follows, because a brand-new
      organization has no payment mandate on file.

    - `"done"` — the total is **zero** (a free trial, a zero-priced plan, a 100%
      discount), so the order is **settled and provisioned inside this call**: a zero
      `Payment` is recorded, the order becomes `paid`, and the fulfilment workflow
      starts. No gateway is contacted — a brand-new organization has none to resolve,
      and there is nothing to charge. Owner ruling 2026-08-09: *a free trial takes no
      card and starts immediately.*


    ⛔ Between that ruling and 2026-08-12 this endpoint answered `"done"` and performed **none** of it —
    the order stayed `pending_payment` with no payment, no fulfilment and no workflow, so the customer
    was told their trial had started and no site was ever built. Anything that keys off `next` should
    key off it alone; the order state now follows it.

    **Idempotent on the cart.** A double-submit — concurrent or an hour later — produces one
    organization, one user and one order; the repeat returns the same ids. There is no `Idempotency-Key`
    header to send: the cart token *is* the key.

    If the email already has an account the call is refused with `409` and nothing is created: the
    purchase must be completed signed in, so that an unauthenticated request can never attach an order
    to somebody else's tenant. The cart stays open.
    **Cross-origin callers.** Besides zinndigital.com, this route answers the browsers of the hosting
    sites' on-page free trial — zinnhosting.com, zinnhosting.co.uk and the zinndigital country sites
    (`engine.api.trial_cors`, list generated from the product-sites registry into
    `engine/engine/api/trial_origins.json`). Exact origins only, never credentials; the route's own
    budgets, Turnstile and trial guard apply unchanged (docs/749 §16).

    Args:
        body (PublicCheckoutRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicCheckoutResult
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PublicCheckoutRequest,
) -> Response[Error | PublicCheckoutResult]:
    """Check out as a guest — create the account and place the order.

     Converts an anonymous cart into a real tenant: it **creates the organization and the user at this
    point**, captures the billing details, and places an immutable order. Availability is **re-verified
    live** against the registrar first, so a name taken while the customer was typing aborts the whole
    call (`409`) with nothing created. Tax is computed against `billing.country` (§2.8).

    **It never takes a card, and what it does next depends entirely on the total.** The response is
    `{order_id, org_id, next}` plus the order's own `currency`, `subtotal_minor`, `tax_minor` and
    `total_minor`:

    - `"payment"` — the order has something to pay and is left `pending_payment`.
      Taking payment is the authenticated step that follows, because a brand-new
      organization has no payment mandate on file.

    - `"done"` — the total is **zero** (a free trial, a zero-priced plan, a 100%
      discount), so the order is **settled and provisioned inside this call**: a zero
      `Payment` is recorded, the order becomes `paid`, and the fulfilment workflow
      starts. No gateway is contacted — a brand-new organization has none to resolve,
      and there is nothing to charge. Owner ruling 2026-08-09: *a free trial takes no
      card and starts immediately.*


    ⛔ Between that ruling and 2026-08-12 this endpoint answered `"done"` and performed **none** of it —
    the order stayed `pending_payment` with no payment, no fulfilment and no workflow, so the customer
    was told their trial had started and no site was ever built. Anything that keys off `next` should
    key off it alone; the order state now follows it.

    **Idempotent on the cart.** A double-submit — concurrent or an hour later — produces one
    organization, one user and one order; the repeat returns the same ids. There is no `Idempotency-Key`
    header to send: the cart token *is* the key.

    If the email already has an account the call is refused with `409` and nothing is created: the
    purchase must be completed signed in, so that an unauthenticated request can never attach an order
    to somebody else's tenant. The cart stays open.
    **Cross-origin callers.** Besides zinndigital.com, this route answers the browsers of the hosting
    sites' on-page free trial — zinnhosting.com, zinnhosting.co.uk and the zinndigital country sites
    (`engine.api.trial_cors`, list generated from the product-sites registry into
    `engine/engine/api/trial_origins.json`). Exact origins only, never credentials; the route's own
    budgets, Turnstile and trial guard apply unchanged (docs/749 §16).

    Args:
        body (PublicCheckoutRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicCheckoutResult]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PublicCheckoutRequest,
) -> Error | PublicCheckoutResult | None:
    """Check out as a guest — create the account and place the order.

     Converts an anonymous cart into a real tenant: it **creates the organization and the user at this
    point**, captures the billing details, and places an immutable order. Availability is **re-verified
    live** against the registrar first, so a name taken while the customer was typing aborts the whole
    call (`409`) with nothing created. Tax is computed against `billing.country` (§2.8).

    **It never takes a card, and what it does next depends entirely on the total.** The response is
    `{order_id, org_id, next}` plus the order's own `currency`, `subtotal_minor`, `tax_minor` and
    `total_minor`:

    - `"payment"` — the order has something to pay and is left `pending_payment`.
      Taking payment is the authenticated step that follows, because a brand-new
      organization has no payment mandate on file.

    - `"done"` — the total is **zero** (a free trial, a zero-priced plan, a 100%
      discount), so the order is **settled and provisioned inside this call**: a zero
      `Payment` is recorded, the order becomes `paid`, and the fulfilment workflow
      starts. No gateway is contacted — a brand-new organization has none to resolve,
      and there is nothing to charge. Owner ruling 2026-08-09: *a free trial takes no
      card and starts immediately.*


    ⛔ Between that ruling and 2026-08-12 this endpoint answered `"done"` and performed **none** of it —
    the order stayed `pending_payment` with no payment, no fulfilment and no workflow, so the customer
    was told their trial had started and no site was ever built. Anything that keys off `next` should
    key off it alone; the order state now follows it.

    **Idempotent on the cart.** A double-submit — concurrent or an hour later — produces one
    organization, one user and one order; the repeat returns the same ids. There is no `Idempotency-Key`
    header to send: the cart token *is* the key.

    If the email already has an account the call is refused with `409` and nothing is created: the
    purchase must be completed signed in, so that an unauthenticated request can never attach an order
    to somebody else's tenant. The cart stays open.
    **Cross-origin callers.** Besides zinndigital.com, this route answers the browsers of the hosting
    sites' on-page free trial — zinnhosting.com, zinnhosting.co.uk and the zinndigital country sites
    (`engine.api.trial_cors`, list generated from the product-sites registry into
    `engine/engine/api/trial_origins.json`). Exact origins only, never credentials; the route's own
    budgets, Turnstile and trial guard apply unchanged (docs/749 §16).

    Args:
        body (PublicCheckoutRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicCheckoutResult
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
