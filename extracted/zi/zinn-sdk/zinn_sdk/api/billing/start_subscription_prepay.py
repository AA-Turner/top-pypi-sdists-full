from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.prepay_order import PrepayOrder
from ...models.prepay_request import PrepayRequest
from ...types import Response


def _get_kwargs(
    subscription_id: UUID,
    *,
    body: PrepayRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/subscriptions/{subscription_id}/prepay".format(
            subscription_id=quote(str(subscription_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PrepayOrder | None:
    if response.status_code == 201:
        response_201 = PrepayOrder.from_dict(response.json())

        return response_201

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | PrepayOrder]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PrepayRequest,
) -> Response[Error | PrepayOrder]:
    """Create the order to pay for several billing periods at once.

     Mints an **unpaid** order for N whole billing periods. ⛔⛔ **No money is taken here.** The client
    then settles that order through `POST /v1/orders/{orderId}/pay`, which already knows how to pay from
    account balance, from a gateway, or from both.

    That separation is the point rather than an implementation detail: it is what lets a customer with
    **no chargeable mandate** use this at all — somebody paying in crypto, or in a market whose
    regulator forbids an off-session charge. They top up once and pay six months from their balance,
    with no card anywhere in the flow.

    Replaying the same request returns the **same** order rather than a second one, so a double-clicked
    button cannot bill twice. Asking for a *different* number of periods supersedes the earlier unpaid
    prepay order and mints a fresh one — a customer changing their mind is not a collision. An unpaid
    order against this subscription that is **not** a prepayment (a plan change, say) is refused with
    `ORDER_IN_FLIGHT` instead, and is never cancelled on the customer's behalf.

    Requires `billing.payment.manage`. `422` carries a `code` in its details: `TOO_FEW` / `TOO_MANY`
    (outside the allowed range), `NOT_PREPAYABLE` (ended, comped or free), `RAIL_NOT_SUPPORTED` (billed
    by PayPal and PayPal cannot be reached to cancel the agreement; P1-085: when it can, the paid
    prepayment cancels the agreement first and the plan then renews by invoice), `ORDER_IN_FLIGHT`, or
    `ARREARS_OUTSTANDING` — the subscription owes missed periods (`Subscription.periods_owed` > 0) and
    fewer periods than that were asked for: a payment that leaves the service paused is not sold here
    (W43-107; s1014 R40). Asking for `periods >= periods_owed` is the **pay everything owed** order: it
    extends from the date the subscription is paid through, so it covers every missed period first,
    brings the service back, and cancels the unpaid renewal order(s) it paid for so the same month is
    never chased twice.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PrepayRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PrepayOrder]
    """

    kwargs = _get_kwargs(
        subscription_id=subscription_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PrepayRequest,
) -> Error | PrepayOrder | None:
    """Create the order to pay for several billing periods at once.

     Mints an **unpaid** order for N whole billing periods. ⛔⛔ **No money is taken here.** The client
    then settles that order through `POST /v1/orders/{orderId}/pay`, which already knows how to pay from
    account balance, from a gateway, or from both.

    That separation is the point rather than an implementation detail: it is what lets a customer with
    **no chargeable mandate** use this at all — somebody paying in crypto, or in a market whose
    regulator forbids an off-session charge. They top up once and pay six months from their balance,
    with no card anywhere in the flow.

    Replaying the same request returns the **same** order rather than a second one, so a double-clicked
    button cannot bill twice. Asking for a *different* number of periods supersedes the earlier unpaid
    prepay order and mints a fresh one — a customer changing their mind is not a collision. An unpaid
    order against this subscription that is **not** a prepayment (a plan change, say) is refused with
    `ORDER_IN_FLIGHT` instead, and is never cancelled on the customer's behalf.

    Requires `billing.payment.manage`. `422` carries a `code` in its details: `TOO_FEW` / `TOO_MANY`
    (outside the allowed range), `NOT_PREPAYABLE` (ended, comped or free), `RAIL_NOT_SUPPORTED` (billed
    by PayPal and PayPal cannot be reached to cancel the agreement; P1-085: when it can, the paid
    prepayment cancels the agreement first and the plan then renews by invoice), `ORDER_IN_FLIGHT`, or
    `ARREARS_OUTSTANDING` — the subscription owes missed periods (`Subscription.periods_owed` > 0) and
    fewer periods than that were asked for: a payment that leaves the service paused is not sold here
    (W43-107; s1014 R40). Asking for `periods >= periods_owed` is the **pay everything owed** order: it
    extends from the date the subscription is paid through, so it covers every missed period first,
    brings the service back, and cancels the unpaid renewal order(s) it paid for so the same month is
    never chased twice.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PrepayRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PrepayOrder
    """

    return sync_detailed(
        subscription_id=subscription_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PrepayRequest,
) -> Response[Error | PrepayOrder]:
    """Create the order to pay for several billing periods at once.

     Mints an **unpaid** order for N whole billing periods. ⛔⛔ **No money is taken here.** The client
    then settles that order through `POST /v1/orders/{orderId}/pay`, which already knows how to pay from
    account balance, from a gateway, or from both.

    That separation is the point rather than an implementation detail: it is what lets a customer with
    **no chargeable mandate** use this at all — somebody paying in crypto, or in a market whose
    regulator forbids an off-session charge. They top up once and pay six months from their balance,
    with no card anywhere in the flow.

    Replaying the same request returns the **same** order rather than a second one, so a double-clicked
    button cannot bill twice. Asking for a *different* number of periods supersedes the earlier unpaid
    prepay order and mints a fresh one — a customer changing their mind is not a collision. An unpaid
    order against this subscription that is **not** a prepayment (a plan change, say) is refused with
    `ORDER_IN_FLIGHT` instead, and is never cancelled on the customer's behalf.

    Requires `billing.payment.manage`. `422` carries a `code` in its details: `TOO_FEW` / `TOO_MANY`
    (outside the allowed range), `NOT_PREPAYABLE` (ended, comped or free), `RAIL_NOT_SUPPORTED` (billed
    by PayPal and PayPal cannot be reached to cancel the agreement; P1-085: when it can, the paid
    prepayment cancels the agreement first and the plan then renews by invoice), `ORDER_IN_FLIGHT`, or
    `ARREARS_OUTSTANDING` — the subscription owes missed periods (`Subscription.periods_owed` > 0) and
    fewer periods than that were asked for: a payment that leaves the service paused is not sold here
    (W43-107; s1014 R40). Asking for `periods >= periods_owed` is the **pay everything owed** order: it
    extends from the date the subscription is paid through, so it covers every missed period first,
    brings the service back, and cancels the unpaid renewal order(s) it paid for so the same month is
    never chased twice.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PrepayRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PrepayOrder]
    """

    kwargs = _get_kwargs(
        subscription_id=subscription_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PrepayRequest,
) -> Error | PrepayOrder | None:
    """Create the order to pay for several billing periods at once.

     Mints an **unpaid** order for N whole billing periods. ⛔⛔ **No money is taken here.** The client
    then settles that order through `POST /v1/orders/{orderId}/pay`, which already knows how to pay from
    account balance, from a gateway, or from both.

    That separation is the point rather than an implementation detail: it is what lets a customer with
    **no chargeable mandate** use this at all — somebody paying in crypto, or in a market whose
    regulator forbids an off-session charge. They top up once and pay six months from their balance,
    with no card anywhere in the flow.

    Replaying the same request returns the **same** order rather than a second one, so a double-clicked
    button cannot bill twice. Asking for a *different* number of periods supersedes the earlier unpaid
    prepay order and mints a fresh one — a customer changing their mind is not a collision. An unpaid
    order against this subscription that is **not** a prepayment (a plan change, say) is refused with
    `ORDER_IN_FLIGHT` instead, and is never cancelled on the customer's behalf.

    Requires `billing.payment.manage`. `422` carries a `code` in its details: `TOO_FEW` / `TOO_MANY`
    (outside the allowed range), `NOT_PREPAYABLE` (ended, comped or free), `RAIL_NOT_SUPPORTED` (billed
    by PayPal and PayPal cannot be reached to cancel the agreement; P1-085: when it can, the paid
    prepayment cancels the agreement first and the plan then renews by invoice), `ORDER_IN_FLIGHT`, or
    `ARREARS_OUTSTANDING` — the subscription owes missed periods (`Subscription.periods_owed` > 0) and
    fewer periods than that were asked for: a payment that leaves the service paused is not sold here
    (W43-107; s1014 R40). Asking for `periods >= periods_owed` is the **pay everything owed** order: it
    extends from the date the subscription is paid through, so it covers every missed period first,
    brings the service back, and cancels the unpaid renewal order(s) it paid for so the same month is
    never chased twice.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PrepayRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PrepayOrder
    """

    return (
        await asyncio_detailed(
            subscription_id=subscription_id,
            client=client,
            body=body,
        )
    ).parsed
