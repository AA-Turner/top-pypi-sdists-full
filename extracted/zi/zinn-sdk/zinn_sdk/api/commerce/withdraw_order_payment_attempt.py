from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.withdraw_order_payment_attempt_response_200 import WithdrawOrderPaymentAttemptResponse200
from ...types import Response


def _get_kwargs(
    order_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/orders/{order_id}/payment-attempt/withdraw".format(
            order_id=quote(str(order_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | WithdrawOrderPaymentAttemptResponse200 | None:
    if response.status_code == 200:
        response_200 = WithdrawOrderPaymentAttemptResponse200.from_dict(response.json())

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
) -> Response[Error | WithdrawOrderPaymentAttemptResponse200]:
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
) -> Response[Error | WithdrawOrderPaymentAttemptResponse200]:
    """Withdraw a payment waiting on the customer, to pay another way.

     For an unpaid order whose payment is waiting on the customer (a 3-D Secure challenge, a PayPal
    approval not yet given). Each waiting attempt is withdrawn only when its payment provider confirms
    it can no longer take money: a card payment is cancelled at the processor (never one that is
    processing, authorised or captured); a PayPal payment only while PayPal holds no approval for it.
    Any account credit it held is given back. It never charges and never starts a payment: pay again
    with `payOrder` or the order's payment options. `withdrawn` is how many attempts were withdrawn (0
    when nothing was waiting); `step` is the order's payment step afterwards. A `422` with
    `refusal.commerce.paymentWithdrawMayLand` or `refusal.commerce.paymentWithdrawCannotStop` means a
    payment may still go through, and that attempt was left as it is.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WithdrawOrderPaymentAttemptResponse200]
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
) -> Error | WithdrawOrderPaymentAttemptResponse200 | None:
    """Withdraw a payment waiting on the customer, to pay another way.

     For an unpaid order whose payment is waiting on the customer (a 3-D Secure challenge, a PayPal
    approval not yet given). Each waiting attempt is withdrawn only when its payment provider confirms
    it can no longer take money: a card payment is cancelled at the processor (never one that is
    processing, authorised or captured); a PayPal payment only while PayPal holds no approval for it.
    Any account credit it held is given back. It never charges and never starts a payment: pay again
    with `payOrder` or the order's payment options. `withdrawn` is how many attempts were withdrawn (0
    when nothing was waiting); `step` is the order's payment step afterwards. A `422` with
    `refusal.commerce.paymentWithdrawMayLand` or `refusal.commerce.paymentWithdrawCannotStop` means a
    payment may still go through, and that attempt was left as it is.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WithdrawOrderPaymentAttemptResponse200
    """

    return sync_detailed(
        order_id=order_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | WithdrawOrderPaymentAttemptResponse200]:
    """Withdraw a payment waiting on the customer, to pay another way.

     For an unpaid order whose payment is waiting on the customer (a 3-D Secure challenge, a PayPal
    approval not yet given). Each waiting attempt is withdrawn only when its payment provider confirms
    it can no longer take money: a card payment is cancelled at the processor (never one that is
    processing, authorised or captured); a PayPal payment only while PayPal holds no approval for it.
    Any account credit it held is given back. It never charges and never starts a payment: pay again
    with `payOrder` or the order's payment options. `withdrawn` is how many attempts were withdrawn (0
    when nothing was waiting); `step` is the order's payment step afterwards. A `422` with
    `refusal.commerce.paymentWithdrawMayLand` or `refusal.commerce.paymentWithdrawCannotStop` means a
    payment may still go through, and that attempt was left as it is.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WithdrawOrderPaymentAttemptResponse200]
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
) -> Error | WithdrawOrderPaymentAttemptResponse200 | None:
    """Withdraw a payment waiting on the customer, to pay another way.

     For an unpaid order whose payment is waiting on the customer (a 3-D Secure challenge, a PayPal
    approval not yet given). Each waiting attempt is withdrawn only when its payment provider confirms
    it can no longer take money: a card payment is cancelled at the processor (never one that is
    processing, authorised or captured); a PayPal payment only while PayPal holds no approval for it.
    Any account credit it held is given back. It never charges and never starts a payment: pay again
    with `payOrder` or the order's payment options. `withdrawn` is how many attempts were withdrawn (0
    when nothing was waiting); `step` is the order's payment step afterwards. A `422` with
    `refusal.commerce.paymentWithdrawMayLand` or `refusal.commerce.paymentWithdrawCannotStop` means a
    payment may still go through, and that attempt was left as it is.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WithdrawOrderPaymentAttemptResponse200
    """

    return (
        await asyncio_detailed(
            order_id=order_id,
            client=client,
        )
    ).parsed
