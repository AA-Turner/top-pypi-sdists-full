from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.order import Order
from ...types import Response


def _get_kwargs(
    order_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/orders/{order_id}/cancel".format(
            order_id=quote(str(order_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | Order | None:
    if response.status_code == 200:
        response_200 = Order.from_dict(response.json())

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
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | Order]:
    """Cancel your own unpaid order.

     DAY-0296. Cancels an order that is still `pending_payment` or `payment_failed` and has no payment
    captured, refunded or still being confirmed (our record first, then the payment provider is asked).
    Nothing is charged. Cancelling an order that is already `canceled` returns it unchanged. A payment
    taken or still confirming is a `409` (`refusal.commerce.orderPaymentConfirmingCancel`); an order in
    any other state is a `409` (`refusal.commerce.orderNotUnpaidCancel`); another organization's order
    is a `404`. A card attempt the provider holds at `requires_payment_method`, `canceled`,
    `requires_action` (abandoned at its 3-D Secure step) or `requires_confirmation` (nothing authorised)
    is cancelled at the provider first and does not block the cancel; a provider that cannot be asked
    keeps the `409`. The cancel is audit-logged (`order.cancelled_unpaid`). Requires
    `billing.payment.manage`. When the platform's unpaid-order expiry is switched on, an unpaid order is
    also cancelled automatically 7 days after placing, at least 48 hours after the reminder that named
    that date.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Order]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | Order | None:
    """Cancel your own unpaid order.

     DAY-0296. Cancels an order that is still `pending_payment` or `payment_failed` and has no payment
    captured, refunded or still being confirmed (our record first, then the payment provider is asked).
    Nothing is charged. Cancelling an order that is already `canceled` returns it unchanged. A payment
    taken or still confirming is a `409` (`refusal.commerce.orderPaymentConfirmingCancel`); an order in
    any other state is a `409` (`refusal.commerce.orderNotUnpaidCancel`); another organization's order
    is a `404`. A card attempt the provider holds at `requires_payment_method`, `canceled`,
    `requires_action` (abandoned at its 3-D Secure step) or `requires_confirmation` (nothing authorised)
    is cancelled at the provider first and does not block the cancel; a provider that cannot be asked
    keeps the `409`. The cancel is audit-logged (`order.cancelled_unpaid`). Requires
    `billing.payment.manage`. When the platform's unpaid-order expiry is switched on, an unpaid order is
    also cancelled automatically 7 days after placing, at least 48 hours after the reminder that named
    that date.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Order
    """

    return sync_detailed(
        order_id=order_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | Order]:
    """Cancel your own unpaid order.

     DAY-0296. Cancels an order that is still `pending_payment` or `payment_failed` and has no payment
    captured, refunded or still being confirmed (our record first, then the payment provider is asked).
    Nothing is charged. Cancelling an order that is already `canceled` returns it unchanged. A payment
    taken or still confirming is a `409` (`refusal.commerce.orderPaymentConfirmingCancel`); an order in
    any other state is a `409` (`refusal.commerce.orderNotUnpaidCancel`); another organization's order
    is a `404`. A card attempt the provider holds at `requires_payment_method`, `canceled`,
    `requires_action` (abandoned at its 3-D Secure step) or `requires_confirmation` (nothing authorised)
    is cancelled at the provider first and does not block the cancel; a provider that cannot be asked
    keeps the `409`. The cancel is audit-logged (`order.cancelled_unpaid`). Requires
    `billing.payment.manage`. When the platform's unpaid-order expiry is switched on, an unpaid order is
    also cancelled automatically 7 days after placing, at least 48 hours after the reminder that named
    that date.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Order]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | Order | None:
    """Cancel your own unpaid order.

     DAY-0296. Cancels an order that is still `pending_payment` or `payment_failed` and has no payment
    captured, refunded or still being confirmed (our record first, then the payment provider is asked).
    Nothing is charged. Cancelling an order that is already `canceled` returns it unchanged. A payment
    taken or still confirming is a `409` (`refusal.commerce.orderPaymentConfirmingCancel`); an order in
    any other state is a `409` (`refusal.commerce.orderNotUnpaidCancel`); another organization's order
    is a `404`. A card attempt the provider holds at `requires_payment_method`, `canceled`,
    `requires_action` (abandoned at its 3-D Secure step) or `requires_confirmation` (nothing authorised)
    is cancelled at the provider first and does not block the cancel; a provider that cannot be asked
    keeps the `409`. The cancel is audit-logged (`order.cancelled_unpaid`). Requires
    `billing.payment.manage`. When the platform's unpaid-order expiry is switched on, an unpaid order is
    also cancelled automatically 7 days after placing, at least 48 hours after the reminder that named
    that date.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Order
    """

    return (
        await asyncio_detailed(
            order_id=order_id,
            client=client,
        )
    ).parsed
