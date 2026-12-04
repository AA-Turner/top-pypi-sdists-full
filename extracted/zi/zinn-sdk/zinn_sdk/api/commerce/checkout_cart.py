from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.checkout_request import CheckoutRequest
from ...models.error import Error
from ...models.order import Order
from ...types import UNSET, Response, Unset


def _get_kwargs(
    cart_id: UUID,
    *,
    body: CheckoutRequest | Unset = UNSET,
    idempotency_key: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/carts/{cart_id}/checkout".format(
            cart_id=quote(str(cart_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | Order | None:
    if response.status_code == 201:
        response_201 = Order.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | Order]:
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
    body: CheckoutRequest | Unset = UNSET,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | Order]:
    """Check out a cart — place and charge an order.

     Converts the cart to an **immutable order**: re-prices every line, re-verifies each domain
    availability token (a stale/taken one is a `409`, with no charge), computes tax, places the order
    and charges it **wallet-first**. Fulfilment (provisioning/registration) then runs asynchronously as
    a Temporal workflow — this call never blocks on it (§2.9); poll the order `status` or the resource
    it produces. An **`Idempotency-Key` header is required**: a retried checkout returns the same order
    and never charges twice. A key that starts with a reserved billing-sweep prefix (`rebill:`,
    `adhoc:`, `final-overage:`) is stored under `client:`, so a checkout is never paid as a renewal
    sweep; the same key still replays the same order. Requires `billing.payment.manage`. An open cart
    still in another currency than the account currency is re-priced in the account currency and the
    checkout is refused with `422` `TOTAL_CHANGED` (nothing placed or charged), so the customer confirms
    the new figure (P2-056).

    **Pay first.** A cart carrying a new plan (`hosting_plan`, `compute_server`, `managed_database` or
    `boards_plan`) is refused with a `422` and the refusal `refusal.billing.renewalUnpaidNewPlan` while
    any subscription of the organisation owes an unpaid renewal, before tax is computed and before any
    order row or charge. Pay the renewal on the billing page, then check out.

    **Room.** Server capacity has no effect before payment (owner ruling 2026-11-22): checkout never
    refuses, delays or annotates an order for room. Once an order is paid and its sites do not fit, the
    owner is told once, and a customer who then deploys or adds a site with no room sees only "Your site
    is being set up." (owner, 2026-11-25).

    Args:
        cart_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (CheckoutRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Order]
    """

    kwargs = _get_kwargs(
        cart_id=cart_id,
        body=body,
        idempotency_key=idempotency_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    cart_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CheckoutRequest | Unset = UNSET,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | Order | None:
    """Check out a cart — place and charge an order.

     Converts the cart to an **immutable order**: re-prices every line, re-verifies each domain
    availability token (a stale/taken one is a `409`, with no charge), computes tax, places the order
    and charges it **wallet-first**. Fulfilment (provisioning/registration) then runs asynchronously as
    a Temporal workflow — this call never blocks on it (§2.9); poll the order `status` or the resource
    it produces. An **`Idempotency-Key` header is required**: a retried checkout returns the same order
    and never charges twice. A key that starts with a reserved billing-sweep prefix (`rebill:`,
    `adhoc:`, `final-overage:`) is stored under `client:`, so a checkout is never paid as a renewal
    sweep; the same key still replays the same order. Requires `billing.payment.manage`. An open cart
    still in another currency than the account currency is re-priced in the account currency and the
    checkout is refused with `422` `TOTAL_CHANGED` (nothing placed or charged), so the customer confirms
    the new figure (P2-056).

    **Pay first.** A cart carrying a new plan (`hosting_plan`, `compute_server`, `managed_database` or
    `boards_plan`) is refused with a `422` and the refusal `refusal.billing.renewalUnpaidNewPlan` while
    any subscription of the organisation owes an unpaid renewal, before tax is computed and before any
    order row or charge. Pay the renewal on the billing page, then check out.

    **Room.** Server capacity has no effect before payment (owner ruling 2026-11-22): checkout never
    refuses, delays or annotates an order for room. Once an order is paid and its sites do not fit, the
    owner is told once, and a customer who then deploys or adds a site with no room sees only "Your site
    is being set up." (owner, 2026-11-25).

    Args:
        cart_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (CheckoutRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Order
    """

    return sync_detailed(
        cart_id=cart_id,
        client=client,
        body=body,
        idempotency_key=idempotency_key,
    ).parsed


async def asyncio_detailed(
    cart_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CheckoutRequest | Unset = UNSET,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | Order]:
    """Check out a cart — place and charge an order.

     Converts the cart to an **immutable order**: re-prices every line, re-verifies each domain
    availability token (a stale/taken one is a `409`, with no charge), computes tax, places the order
    and charges it **wallet-first**. Fulfilment (provisioning/registration) then runs asynchronously as
    a Temporal workflow — this call never blocks on it (§2.9); poll the order `status` or the resource
    it produces. An **`Idempotency-Key` header is required**: a retried checkout returns the same order
    and never charges twice. A key that starts with a reserved billing-sweep prefix (`rebill:`,
    `adhoc:`, `final-overage:`) is stored under `client:`, so a checkout is never paid as a renewal
    sweep; the same key still replays the same order. Requires `billing.payment.manage`. An open cart
    still in another currency than the account currency is re-priced in the account currency and the
    checkout is refused with `422` `TOTAL_CHANGED` (nothing placed or charged), so the customer confirms
    the new figure (P2-056).

    **Pay first.** A cart carrying a new plan (`hosting_plan`, `compute_server`, `managed_database` or
    `boards_plan`) is refused with a `422` and the refusal `refusal.billing.renewalUnpaidNewPlan` while
    any subscription of the organisation owes an unpaid renewal, before tax is computed and before any
    order row or charge. Pay the renewal on the billing page, then check out.

    **Room.** Server capacity has no effect before payment (owner ruling 2026-11-22): checkout never
    refuses, delays or annotates an order for room. Once an order is paid and its sites do not fit, the
    owner is told once, and a customer who then deploys or adds a site with no room sees only "Your site
    is being set up." (owner, 2026-11-25).

    Args:
        cart_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (CheckoutRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Order]
    """

    kwargs = _get_kwargs(
        cart_id=cart_id,
        body=body,
        idempotency_key=idempotency_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    cart_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CheckoutRequest | Unset = UNSET,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | Order | None:
    """Check out a cart — place and charge an order.

     Converts the cart to an **immutable order**: re-prices every line, re-verifies each domain
    availability token (a stale/taken one is a `409`, with no charge), computes tax, places the order
    and charges it **wallet-first**. Fulfilment (provisioning/registration) then runs asynchronously as
    a Temporal workflow — this call never blocks on it (§2.9); poll the order `status` or the resource
    it produces. An **`Idempotency-Key` header is required**: a retried checkout returns the same order
    and never charges twice. A key that starts with a reserved billing-sweep prefix (`rebill:`,
    `adhoc:`, `final-overage:`) is stored under `client:`, so a checkout is never paid as a renewal
    sweep; the same key still replays the same order. Requires `billing.payment.manage`. An open cart
    still in another currency than the account currency is re-priced in the account currency and the
    checkout is refused with `422` `TOTAL_CHANGED` (nothing placed or charged), so the customer confirms
    the new figure (P2-056).

    **Pay first.** A cart carrying a new plan (`hosting_plan`, `compute_server`, `managed_database` or
    `boards_plan`) is refused with a `422` and the refusal `refusal.billing.renewalUnpaidNewPlan` while
    any subscription of the organisation owes an unpaid renewal, before tax is computed and before any
    order row or charge. Pay the renewal on the billing page, then check out.

    **Room.** Server capacity has no effect before payment (owner ruling 2026-11-22): checkout never
    refuses, delays or annotates an order for room. Once an order is paid and its sites do not fit, the
    owner is told once, and a customer who then deploys or adds a site with no room sees only "Your site
    is being set up." (owner, 2026-11-25).

    Args:
        cart_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (CheckoutRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Order
    """

    return (
        await asyncio_detailed(
            cart_id=cart_id,
            client=client,
            body=body,
            idempotency_key=idempotency_key,
        )
    ).parsed
