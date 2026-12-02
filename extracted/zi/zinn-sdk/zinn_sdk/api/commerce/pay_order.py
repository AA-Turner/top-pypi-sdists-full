from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.pay_order_body import PayOrderBody
from ...models.pay_order_response_200 import PayOrderResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    order_id: UUID,
    *,
    body: PayOrderBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/orders/{order_id}/pay".format(
            order_id=quote(str(order_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PayOrderResponse200 | None:
    if response.status_code == 200:
        response_200 = PayOrderResponse200.from_dict(response.json())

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
) -> Response[Error | PayOrderResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PayOrderBody | Unset = UNSET,
) -> Response[Error | PayOrderResponse200]:
    """Pay an order that was placed but not charged.

     Charges an order left `pending_payment` (or retries one that is `payment_failed`), wallet credit
    first and the remainder on the org's default mandate. This is where the guest funnel's `next:
    "payment"` step lands: checkout converts the cart when it places the order, so the cart endpoint
    cannot settle it afterwards and this is the only surface that can.

    **Idempotent without an `Idempotency-Key`**, unlike checkout. The order already exists and is itself
    the dedup scope, so a double-submit records the same capture rather than taking a second one. A pay
    attempt against an already-paid order returns that order unchanged rather than an error.

    A **declined card answers 200**, not 402: the attempt was processed exactly as asked and the order
    comes back `payment_failed` for the caller to read. Only the platform being unable to charge at all
    — no gateway configured, or one an operator has deliberately disabled — is a 503. A decline on the
    customer's side (their bank said no, 3-D Secure not completed, card details wrong) arms ONE short
    help e-mail (`order.payment_help`) an hour later, tailored to the cause and the card's country, and
    sent only if nothing has been paid by then; a failure on our side never does.

    **Choosing a gateway.** Send `gateway` to settle this order on a specific rail rather than the org's
    default mandate — the owner's *"settle overdue bills with any gateway they like"*. It must be one of
    `getOrderPaymentOptions`'s entries, which is why a reseller's client (who has exactly one) cannot be
    re-routed. Rails that finish in the browser — PayPal approval, a crypto invoice — answer `200` with
    the order still `pending_payment` and a `customer_action` carrying the URL to send the customer to;
    the order settles when the gateway's webhook confirms it.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PayOrderBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PayOrderResponse200]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PayOrderBody | Unset = UNSET,
) -> Error | PayOrderResponse200 | None:
    """Pay an order that was placed but not charged.

     Charges an order left `pending_payment` (or retries one that is `payment_failed`), wallet credit
    first and the remainder on the org's default mandate. This is where the guest funnel's `next:
    "payment"` step lands: checkout converts the cart when it places the order, so the cart endpoint
    cannot settle it afterwards and this is the only surface that can.

    **Idempotent without an `Idempotency-Key`**, unlike checkout. The order already exists and is itself
    the dedup scope, so a double-submit records the same capture rather than taking a second one. A pay
    attempt against an already-paid order returns that order unchanged rather than an error.

    A **declined card answers 200**, not 402: the attempt was processed exactly as asked and the order
    comes back `payment_failed` for the caller to read. Only the platform being unable to charge at all
    — no gateway configured, or one an operator has deliberately disabled — is a 503. A decline on the
    customer's side (their bank said no, 3-D Secure not completed, card details wrong) arms ONE short
    help e-mail (`order.payment_help`) an hour later, tailored to the cause and the card's country, and
    sent only if nothing has been paid by then; a failure on our side never does.

    **Choosing a gateway.** Send `gateway` to settle this order on a specific rail rather than the org's
    default mandate — the owner's *"settle overdue bills with any gateway they like"*. It must be one of
    `getOrderPaymentOptions`'s entries, which is why a reseller's client (who has exactly one) cannot be
    re-routed. Rails that finish in the browser — PayPal approval, a crypto invoice — answer `200` with
    the order still `pending_payment` and a `customer_action` carrying the URL to send the customer to;
    the order settles when the gateway's webhook confirms it.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PayOrderBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PayOrderResponse200
    """

    return sync_detailed(
        order_id=order_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PayOrderBody | Unset = UNSET,
) -> Response[Error | PayOrderResponse200]:
    """Pay an order that was placed but not charged.

     Charges an order left `pending_payment` (or retries one that is `payment_failed`), wallet credit
    first and the remainder on the org's default mandate. This is where the guest funnel's `next:
    "payment"` step lands: checkout converts the cart when it places the order, so the cart endpoint
    cannot settle it afterwards and this is the only surface that can.

    **Idempotent without an `Idempotency-Key`**, unlike checkout. The order already exists and is itself
    the dedup scope, so a double-submit records the same capture rather than taking a second one. A pay
    attempt against an already-paid order returns that order unchanged rather than an error.

    A **declined card answers 200**, not 402: the attempt was processed exactly as asked and the order
    comes back `payment_failed` for the caller to read. Only the platform being unable to charge at all
    — no gateway configured, or one an operator has deliberately disabled — is a 503. A decline on the
    customer's side (their bank said no, 3-D Secure not completed, card details wrong) arms ONE short
    help e-mail (`order.payment_help`) an hour later, tailored to the cause and the card's country, and
    sent only if nothing has been paid by then; a failure on our side never does.

    **Choosing a gateway.** Send `gateway` to settle this order on a specific rail rather than the org's
    default mandate — the owner's *"settle overdue bills with any gateway they like"*. It must be one of
    `getOrderPaymentOptions`'s entries, which is why a reseller's client (who has exactly one) cannot be
    re-routed. Rails that finish in the browser — PayPal approval, a crypto invoice — answer `200` with
    the order still `pending_payment` and a `customer_action` carrying the URL to send the customer to;
    the order settles when the gateway's webhook confirms it.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PayOrderBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PayOrderResponse200]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PayOrderBody | Unset = UNSET,
) -> Error | PayOrderResponse200 | None:
    """Pay an order that was placed but not charged.

     Charges an order left `pending_payment` (or retries one that is `payment_failed`), wallet credit
    first and the remainder on the org's default mandate. This is where the guest funnel's `next:
    "payment"` step lands: checkout converts the cart when it places the order, so the cart endpoint
    cannot settle it afterwards and this is the only surface that can.

    **Idempotent without an `Idempotency-Key`**, unlike checkout. The order already exists and is itself
    the dedup scope, so a double-submit records the same capture rather than taking a second one. A pay
    attempt against an already-paid order returns that order unchanged rather than an error.

    A **declined card answers 200**, not 402: the attempt was processed exactly as asked and the order
    comes back `payment_failed` for the caller to read. Only the platform being unable to charge at all
    — no gateway configured, or one an operator has deliberately disabled — is a 503. A decline on the
    customer's side (their bank said no, 3-D Secure not completed, card details wrong) arms ONE short
    help e-mail (`order.payment_help`) an hour later, tailored to the cause and the card's country, and
    sent only if nothing has been paid by then; a failure on our side never does.

    **Choosing a gateway.** Send `gateway` to settle this order on a specific rail rather than the org's
    default mandate — the owner's *"settle overdue bills with any gateway they like"*. It must be one of
    `getOrderPaymentOptions`'s entries, which is why a reseller's client (who has exactly one) cannot be
    re-routed. Rails that finish in the browser — PayPal approval, a crypto invoice — answer `200` with
    the order still `pending_payment` and a `customer_action` carrying the URL to send the customer to;
    the order settles when the gateway's webhook confirms it.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PayOrderBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PayOrderResponse200
    """

    return (
        await asyncio_detailed(
            order_id=order_id,
            client=client,
            body=body,
        )
    ).parsed
