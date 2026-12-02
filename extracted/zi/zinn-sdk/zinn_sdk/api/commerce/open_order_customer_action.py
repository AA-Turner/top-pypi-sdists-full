from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.order_customer_action import OrderCustomerAction
from ...types import Response


def _get_kwargs(
    order_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/orders/{order_id}/customer-action".format(
            order_id=quote(str(order_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | OrderCustomerAction | None:
    if response.status_code == 200:
        response_200 = OrderCustomerAction.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | OrderCustomerAction]:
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
) -> Response[Error | OrderCustomerAction]:
    """Reopen the checkout for a payment that is waiting on the customer.

     Returns where the customer finishes paying an order that is already part-way through a payment — the
    NOWPayments hosted crypto invoice, a PayPal approval page, or a fresh Stripe SCA credential. This is
    what makes a crypto order payable: the gateway supplies that link once, at the instant the invoice
    is opened, and until this endpoint existed nothing gave it to the customer.

    **It never charges.** `POST /v1/orders/{orderId}/pay` is the guarded surface that opens a payment;
    this one only reopens the checkout for a payment already in progress, so it sits behind none of the
    card-testing defences and needs none. Call `/pay` first; come back here to send the customer to the
    checkout, and again whenever they return to it later.

    **A crypto action always returns the SAME invoice.** The confirming IPN is matched on the invoice id
    recorded against the payment, so a second invoice for one order would take the customer's money
    against a record that does not exist. NOWPayments has no read-invoice endpoint either, so the link
    captured when the invoice was opened is the only one there is.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrderCustomerAction]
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
) -> Error | OrderCustomerAction | None:
    """Reopen the checkout for a payment that is waiting on the customer.

     Returns where the customer finishes paying an order that is already part-way through a payment — the
    NOWPayments hosted crypto invoice, a PayPal approval page, or a fresh Stripe SCA credential. This is
    what makes a crypto order payable: the gateway supplies that link once, at the instant the invoice
    is opened, and until this endpoint existed nothing gave it to the customer.

    **It never charges.** `POST /v1/orders/{orderId}/pay` is the guarded surface that opens a payment;
    this one only reopens the checkout for a payment already in progress, so it sits behind none of the
    card-testing defences and needs none. Call `/pay` first; come back here to send the customer to the
    checkout, and again whenever they return to it later.

    **A crypto action always returns the SAME invoice.** The confirming IPN is matched on the invoice id
    recorded against the payment, so a second invoice for one order would take the customer's money
    against a record that does not exist. NOWPayments has no read-invoice endpoint either, so the link
    captured when the invoice was opened is the only one there is.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrderCustomerAction
    """

    return sync_detailed(
        order_id=order_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | OrderCustomerAction]:
    """Reopen the checkout for a payment that is waiting on the customer.

     Returns where the customer finishes paying an order that is already part-way through a payment — the
    NOWPayments hosted crypto invoice, a PayPal approval page, or a fresh Stripe SCA credential. This is
    what makes a crypto order payable: the gateway supplies that link once, at the instant the invoice
    is opened, and until this endpoint existed nothing gave it to the customer.

    **It never charges.** `POST /v1/orders/{orderId}/pay` is the guarded surface that opens a payment;
    this one only reopens the checkout for a payment already in progress, so it sits behind none of the
    card-testing defences and needs none. Call `/pay` first; come back here to send the customer to the
    checkout, and again whenever they return to it later.

    **A crypto action always returns the SAME invoice.** The confirming IPN is matched on the invoice id
    recorded against the payment, so a second invoice for one order would take the customer's money
    against a record that does not exist. NOWPayments has no read-invoice endpoint either, so the link
    captured when the invoice was opened is the only one there is.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrderCustomerAction]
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
) -> Error | OrderCustomerAction | None:
    """Reopen the checkout for a payment that is waiting on the customer.

     Returns where the customer finishes paying an order that is already part-way through a payment — the
    NOWPayments hosted crypto invoice, a PayPal approval page, or a fresh Stripe SCA credential. This is
    what makes a crypto order payable: the gateway supplies that link once, at the instant the invoice
    is opened, and until this endpoint existed nothing gave it to the customer.

    **It never charges.** `POST /v1/orders/{orderId}/pay` is the guarded surface that opens a payment;
    this one only reopens the checkout for a payment already in progress, so it sits behind none of the
    card-testing defences and needs none. Call `/pay` first; come back here to send the customer to the
    checkout, and again whenever they return to it later.

    **A crypto action always returns the SAME invoice.** The confirming IPN is matched on the invoice id
    recorded against the payment, so a second invoice for one order would take the customer's money
    against a record that does not exist. NOWPayments has no read-invoice endpoint either, so the link
    captured when the invoice was opened is the only one there is.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrderCustomerAction
    """

    return (
        await asyncio_detailed(
            order_id=order_id,
            client=client,
        )
    ).parsed
