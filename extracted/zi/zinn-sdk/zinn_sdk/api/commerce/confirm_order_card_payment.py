from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.confirm_order_card_payment_body import ConfirmOrderCardPaymentBody
from ...models.error import Error
from ...models.order_card_payment_result import OrderCardPaymentResult
from ...types import Response


def _get_kwargs(
    order_id: UUID,
    *,
    body: ConfirmOrderCardPaymentBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/orders/{order_id}/card-payment/confirm".format(
            order_id=quote(str(order_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | OrderCardPaymentResult | None:
    if response.status_code == 200:
        response_200 = OrderCardPaymentResult.from_dict(response.json())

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
) -> Response[Error | OrderCardPaymentResult]:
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
    body: ConfirmOrderCardPaymentBody,
) -> Response[Error | OrderCardPaymentResult]:
    """Settle the order from the card payment the browser confirmed.

     ⛔ **The browser is not believed.** The engine re-reads the payment from the processor and settles
    only when it succeeded, for this order's remainder, in its currency, with this order and
    organisation in its metadata. The processor's webhook is the second path to the same single
    settlement, so a closed tab still pays the order.

    A declined card or a failed 3-D Secure challenge answers 200 with `payment_failed`, the class of
    failure and the other rails; nothing was taken and the order is payable again.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ConfirmOrderCardPaymentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrderCardPaymentResult]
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
    body: ConfirmOrderCardPaymentBody,
) -> Error | OrderCardPaymentResult | None:
    """Settle the order from the card payment the browser confirmed.

     ⛔ **The browser is not believed.** The engine re-reads the payment from the processor and settles
    only when it succeeded, for this order's remainder, in its currency, with this order and
    organisation in its metadata. The processor's webhook is the second path to the same single
    settlement, so a closed tab still pays the order.

    A declined card or a failed 3-D Secure challenge answers 200 with `payment_failed`, the class of
    failure and the other rails; nothing was taken and the order is payable again.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ConfirmOrderCardPaymentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrderCardPaymentResult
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
    body: ConfirmOrderCardPaymentBody,
) -> Response[Error | OrderCardPaymentResult]:
    """Settle the order from the card payment the browser confirmed.

     ⛔ **The browser is not believed.** The engine re-reads the payment from the processor and settles
    only when it succeeded, for this order's remainder, in its currency, with this order and
    organisation in its metadata. The processor's webhook is the second path to the same single
    settlement, so a closed tab still pays the order.

    A declined card or a failed 3-D Secure challenge answers 200 with `payment_failed`, the class of
    failure and the other rails; nothing was taken and the order is payable again.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ConfirmOrderCardPaymentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrderCardPaymentResult]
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
    body: ConfirmOrderCardPaymentBody,
) -> Error | OrderCardPaymentResult | None:
    """Settle the order from the card payment the browser confirmed.

     ⛔ **The browser is not believed.** The engine re-reads the payment from the processor and settles
    only when it succeeded, for this order's remainder, in its currency, with this order and
    organisation in its metadata. The processor's webhook is the second path to the same single
    settlement, so a closed tab still pays the order.

    A declined card or a failed 3-D Secure challenge answers 200 with `payment_failed`, the class of
    failure and the other rails; nothing was taken and the order is payable again.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ConfirmOrderCardPaymentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrderCardPaymentResult
    """

    return (
        await asyncio_detailed(
            order_id=order_id,
            client=client,
            body=body,
        )
    ).parsed
