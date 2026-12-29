from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.open_pay_pal_order_subscription_body import OpenPayPalOrderSubscriptionBody
from ...models.open_pay_pal_order_subscription_response_200 import OpenPayPalOrderSubscriptionResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    order_id: UUID,
    *,
    body: OpenPayPalOrderSubscriptionBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/orders/{order_id}/paypal-subscription".format(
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
) -> Error | OpenPayPalOrderSubscriptionResponse200 | None:
    if response.status_code == 200:
        response_200 = OpenPayPalOrderSubscriptionResponse200.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | OpenPayPalOrderSubscriptionResponse200]:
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
    body: OpenPayPalOrderSubscriptionBody | Unset = UNSET,
) -> Response[Error | OpenPayPalOrderSubscriptionResponse200]:
    """Pay an order with ONE PayPal approval that also renews its subscriptions.

     The one-approval checkout (V1 parity). Opens one PayPal subscription agreement for an order with
    exactly one recurring line: the one-off part of the order is the agreement's setup fee and the
    recurring part is cycle 1, so the buyer approves once and PayPal collects the whole order at
    activation and renews the recurring part after. The order is settled by the
    `BILLING.SUBSCRIPTION.ACTIVATED` webhook (once, however often PayPal redelivers it) and its
    subscriptions are created on the PayPal rail, so the engine never bills them a second time.
    Idempotent per order: a reload returns the same approval link. Account credit is not applied on this
    path, and nothing is charged by this call.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OpenPayPalOrderSubscriptionBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OpenPayPalOrderSubscriptionResponse200]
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
    body: OpenPayPalOrderSubscriptionBody | Unset = UNSET,
) -> Error | OpenPayPalOrderSubscriptionResponse200 | None:
    """Pay an order with ONE PayPal approval that also renews its subscriptions.

     The one-approval checkout (V1 parity). Opens one PayPal subscription agreement for an order with
    exactly one recurring line: the one-off part of the order is the agreement's setup fee and the
    recurring part is cycle 1, so the buyer approves once and PayPal collects the whole order at
    activation and renews the recurring part after. The order is settled by the
    `BILLING.SUBSCRIPTION.ACTIVATED` webhook (once, however often PayPal redelivers it) and its
    subscriptions are created on the PayPal rail, so the engine never bills them a second time.
    Idempotent per order: a reload returns the same approval link. Account credit is not applied on this
    path, and nothing is charged by this call.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OpenPayPalOrderSubscriptionBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OpenPayPalOrderSubscriptionResponse200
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
    body: OpenPayPalOrderSubscriptionBody | Unset = UNSET,
) -> Response[Error | OpenPayPalOrderSubscriptionResponse200]:
    """Pay an order with ONE PayPal approval that also renews its subscriptions.

     The one-approval checkout (V1 parity). Opens one PayPal subscription agreement for an order with
    exactly one recurring line: the one-off part of the order is the agreement's setup fee and the
    recurring part is cycle 1, so the buyer approves once and PayPal collects the whole order at
    activation and renews the recurring part after. The order is settled by the
    `BILLING.SUBSCRIPTION.ACTIVATED` webhook (once, however often PayPal redelivers it) and its
    subscriptions are created on the PayPal rail, so the engine never bills them a second time.
    Idempotent per order: a reload returns the same approval link. Account credit is not applied on this
    path, and nothing is charged by this call.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OpenPayPalOrderSubscriptionBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OpenPayPalOrderSubscriptionResponse200]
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
    body: OpenPayPalOrderSubscriptionBody | Unset = UNSET,
) -> Error | OpenPayPalOrderSubscriptionResponse200 | None:
    """Pay an order with ONE PayPal approval that also renews its subscriptions.

     The one-approval checkout (V1 parity). Opens one PayPal subscription agreement for an order with
    exactly one recurring line: the one-off part of the order is the agreement's setup fee and the
    recurring part is cycle 1, so the buyer approves once and PayPal collects the whole order at
    activation and renews the recurring part after. The order is settled by the
    `BILLING.SUBSCRIPTION.ACTIVATED` webhook (once, however often PayPal redelivers it) and its
    subscriptions are created on the PayPal rail, so the engine never bills them a second time.
    Idempotent per order: a reload returns the same approval link. Account credit is not applied on this
    path, and nothing is charged by this call.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OpenPayPalOrderSubscriptionBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OpenPayPalOrderSubscriptionResponse200
    """

    return (
        await asyncio_detailed(
            order_id=order_id,
            client=client,
            body=body,
        )
    ).parsed
