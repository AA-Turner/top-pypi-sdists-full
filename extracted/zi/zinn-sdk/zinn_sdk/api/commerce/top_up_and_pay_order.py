from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.top_up_and_pay_request import TopUpAndPayRequest
from ...models.top_up_and_pay_result import TopUpAndPayResult
from ...types import Response


def _get_kwargs(
    order_id: UUID,
    *,
    body: TopUpAndPayRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/orders/{order_id}/top-up-and-pay".format(
            order_id=quote(str(order_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TopUpAndPayResult | None:
    if response.status_code == 200:
        response_200 = TopUpAndPayResult.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = TopUpAndPayResult.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 402:
        response_402 = TopUpAndPayResult.from_dict(response.json())

        return response_402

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | TopUpAndPayResult]:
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
    body: TopUpAndPayRequest,
) -> Response[Error | TopUpAndPayResult]:
    """Add account credit with a saved card, then pay the whole order from credit.

     DAY-0842 (docs/544 §"Top up inside checkout"). When account credit covers part of an order, the
    customer may buy the missing credit instead of paying the remainder by card. ONE card charge happens
    here, the credit top-up (an untaxed voucher, like `POST /v1/wallet/top-ups`), idempotent on
    `idempotency_key`: a repeated key never charges again. Once the top-up is captured the order is paid
    from credit with `payOrder`'s `credit_only` path in the same request (the order was taxed when it
    was placed). Offered only when `getOrderPaymentOptions.top_up_and_pay` is not null; `amount_minor`
    must be at least its `amount_minor`. When the bank asks for 3-D Secure the answer is `202` with the
    top-up's `client_secret` and `publishable_key`: run Stripe's `handleNextAction`, then send the SAME
    request again (same key) to pay.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (TopUpAndPayRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TopUpAndPayResult]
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
    body: TopUpAndPayRequest,
) -> Error | TopUpAndPayResult | None:
    """Add account credit with a saved card, then pay the whole order from credit.

     DAY-0842 (docs/544 §"Top up inside checkout"). When account credit covers part of an order, the
    customer may buy the missing credit instead of paying the remainder by card. ONE card charge happens
    here, the credit top-up (an untaxed voucher, like `POST /v1/wallet/top-ups`), idempotent on
    `idempotency_key`: a repeated key never charges again. Once the top-up is captured the order is paid
    from credit with `payOrder`'s `credit_only` path in the same request (the order was taxed when it
    was placed). Offered only when `getOrderPaymentOptions.top_up_and_pay` is not null; `amount_minor`
    must be at least its `amount_minor`. When the bank asks for 3-D Secure the answer is `202` with the
    top-up's `client_secret` and `publishable_key`: run Stripe's `handleNextAction`, then send the SAME
    request again (same key) to pay.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (TopUpAndPayRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TopUpAndPayResult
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
    body: TopUpAndPayRequest,
) -> Response[Error | TopUpAndPayResult]:
    """Add account credit with a saved card, then pay the whole order from credit.

     DAY-0842 (docs/544 §"Top up inside checkout"). When account credit covers part of an order, the
    customer may buy the missing credit instead of paying the remainder by card. ONE card charge happens
    here, the credit top-up (an untaxed voucher, like `POST /v1/wallet/top-ups`), idempotent on
    `idempotency_key`: a repeated key never charges again. Once the top-up is captured the order is paid
    from credit with `payOrder`'s `credit_only` path in the same request (the order was taxed when it
    was placed). Offered only when `getOrderPaymentOptions.top_up_and_pay` is not null; `amount_minor`
    must be at least its `amount_minor`. When the bank asks for 3-D Secure the answer is `202` with the
    top-up's `client_secret` and `publishable_key`: run Stripe's `handleNextAction`, then send the SAME
    request again (same key) to pay.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (TopUpAndPayRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TopUpAndPayResult]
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
    body: TopUpAndPayRequest,
) -> Error | TopUpAndPayResult | None:
    """Add account credit with a saved card, then pay the whole order from credit.

     DAY-0842 (docs/544 §"Top up inside checkout"). When account credit covers part of an order, the
    customer may buy the missing credit instead of paying the remainder by card. ONE card charge happens
    here, the credit top-up (an untaxed voucher, like `POST /v1/wallet/top-ups`), idempotent on
    `idempotency_key`: a repeated key never charges again. Once the top-up is captured the order is paid
    from credit with `payOrder`'s `credit_only` path in the same request (the order was taxed when it
    was placed). Offered only when `getOrderPaymentOptions.top_up_and_pay` is not null; `amount_minor`
    must be at least its `amount_minor`. When the bank asks for 3-D Secure the answer is `202` with the
    top-up's `client_secret` and `publishable_key`: run Stripe's `handleNextAction`, then send the SAME
    request again (same key) to pay.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (TopUpAndPayRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TopUpAndPayResult
    """

    return (
        await asyncio_detailed(
            order_id=order_id,
            client=client,
            body=body,
        )
    ).parsed
