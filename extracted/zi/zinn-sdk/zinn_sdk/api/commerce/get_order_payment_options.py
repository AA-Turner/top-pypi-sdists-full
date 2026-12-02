from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.payment_options import PaymentOptions
from ...types import Response


def _get_kwargs(
    order_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/orders/{order_id}/payment-options".format(
            order_id=quote(str(order_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PaymentOptions | None:
    if response.status_code == 200:
        response_200 = PaymentOptions.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PaymentOptions]:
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
) -> Response[Error | PaymentOptions]:
    """The payment gateways this order may be settled on.

     What the pay screen offers the customer, so an overdue bill can be settled through whichever enabled
    gateway they pick rather than only the one the subscription was created with.

    The answer is **per order, not per platform**. A reseller's client always receives exactly one entry
    — their reseller's connected gateway — whatever the platform has enabled, because that is the only
    merchant account their money may land in. `payOrder` refuses any `gateway` that is not in this list.

    Answers for a settled order too, with the same list: the question "what could pay this?" is
    meaningful for a receipt, and refusing would make the screen depend on a race with the webhook that
    settled it.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PaymentOptions]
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
) -> Error | PaymentOptions | None:
    """The payment gateways this order may be settled on.

     What the pay screen offers the customer, so an overdue bill can be settled through whichever enabled
    gateway they pick rather than only the one the subscription was created with.

    The answer is **per order, not per platform**. A reseller's client always receives exactly one entry
    — their reseller's connected gateway — whatever the platform has enabled, because that is the only
    merchant account their money may land in. `payOrder` refuses any `gateway` that is not in this list.

    Answers for a settled order too, with the same list: the question "what could pay this?" is
    meaningful for a receipt, and refusing would make the screen depend on a race with the webhook that
    settled it.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PaymentOptions
    """

    return sync_detailed(
        order_id=order_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PaymentOptions]:
    """The payment gateways this order may be settled on.

     What the pay screen offers the customer, so an overdue bill can be settled through whichever enabled
    gateway they pick rather than only the one the subscription was created with.

    The answer is **per order, not per platform**. A reseller's client always receives exactly one entry
    — their reseller's connected gateway — whatever the platform has enabled, because that is the only
    merchant account their money may land in. `payOrder` refuses any `gateway` that is not in this list.

    Answers for a settled order too, with the same list: the question "what could pay this?" is
    meaningful for a receipt, and refusing would make the screen depend on a race with the webhook that
    settled it.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PaymentOptions]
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
) -> Error | PaymentOptions | None:
    """The payment gateways this order may be settled on.

     What the pay screen offers the customer, so an overdue bill can be settled through whichever enabled
    gateway they pick rather than only the one the subscription was created with.

    The answer is **per order, not per platform**. A reseller's client always receives exactly one entry
    — their reseller's connected gateway — whatever the platform has enabled, because that is the only
    merchant account their money may land in. `payOrder` refuses any `gateway` that is not in this list.

    Answers for a settled order too, with the same list: the question "what could pay this?" is
    meaningful for a receipt, and refusing would make the screen depend on a race with the webhook that
    settled it.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PaymentOptions
    """

    return (
        await asyncio_detailed(
            order_id=order_id,
            client=client,
        )
    ).parsed
