from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.renew_now_order import RenewNowOrder
from ...types import Response


def _get_kwargs(
    subscription_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/subscriptions/{subscription_id}/renew-now".format(
            subscription_id=quote(str(subscription_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | RenewNowOrder | None:
    if response.status_code == 200:
        response_200 = RenewNowOrder.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = RenewNowOrder.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | RenewNowOrder]:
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
) -> Response[Error | RenewNowOrder]:
    """Get the ONE unpaid order that renews this subscription now.

     The "Renew now" button (ONEPAY-A2, owner 2026-11-19: *"we need a proper renew now button at any
    time"*). Works at any time: before the due date (pays the next period ahead), after it, and while
    the subscription is frozen (a hand-paid plan freezes on its due date with no grace; paying restores
    the same sites). ⛔⛔ **No money is taken here**: the client settles the returned order through `POST
    /v1/orders/{orderId}/pay`, which offers every rail.

    Creates **or reuses** exactly one unpaid order. The renewal order already waiting for the current
    period (the one the reminder mails link) is returned as it is; otherwise an unpaid prepayment for
    this period is returned; otherwise one is minted for the periods owed (at least one). Two clicks,
    two tabs or a retry therefore get the SAME order (`reused: true`, status `200`). The amount is
    always computed by the server, in integer minor units with its currency; the request has no body.

    Requires `billing.payment.manage` (the same authority as paying an invoice). Another organisation's
    subscription is `404`, never `403`. `422` carries a `code` in its details: `ALREADY_PAID` (this
    period is paid and is being applied), `SUBSCRIPTION_CANCELLED`, `NOT_RENEWABLE` (ended for good,
    comped, free, or a trial with no paid plan: its details then carry `checkout_url`, the checkout for
    the trialled plan), and prepay's own `RAIL_NOT_SUPPORTED` / `ORDER_IN_FLIGHT`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RenewNowOrder]
    """

    kwargs = _get_kwargs(
        subscription_id=subscription_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | RenewNowOrder | None:
    """Get the ONE unpaid order that renews this subscription now.

     The "Renew now" button (ONEPAY-A2, owner 2026-11-19: *"we need a proper renew now button at any
    time"*). Works at any time: before the due date (pays the next period ahead), after it, and while
    the subscription is frozen (a hand-paid plan freezes on its due date with no grace; paying restores
    the same sites). ⛔⛔ **No money is taken here**: the client settles the returned order through `POST
    /v1/orders/{orderId}/pay`, which offers every rail.

    Creates **or reuses** exactly one unpaid order. The renewal order already waiting for the current
    period (the one the reminder mails link) is returned as it is; otherwise an unpaid prepayment for
    this period is returned; otherwise one is minted for the periods owed (at least one). Two clicks,
    two tabs or a retry therefore get the SAME order (`reused: true`, status `200`). The amount is
    always computed by the server, in integer minor units with its currency; the request has no body.

    Requires `billing.payment.manage` (the same authority as paying an invoice). Another organisation's
    subscription is `404`, never `403`. `422` carries a `code` in its details: `ALREADY_PAID` (this
    period is paid and is being applied), `SUBSCRIPTION_CANCELLED`, `NOT_RENEWABLE` (ended for good,
    comped, free, or a trial with no paid plan: its details then carry `checkout_url`, the checkout for
    the trialled plan), and prepay's own `RAIL_NOT_SUPPORTED` / `ORDER_IN_FLIGHT`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RenewNowOrder
    """

    return sync_detailed(
        subscription_id=subscription_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | RenewNowOrder]:
    """Get the ONE unpaid order that renews this subscription now.

     The "Renew now" button (ONEPAY-A2, owner 2026-11-19: *"we need a proper renew now button at any
    time"*). Works at any time: before the due date (pays the next period ahead), after it, and while
    the subscription is frozen (a hand-paid plan freezes on its due date with no grace; paying restores
    the same sites). ⛔⛔ **No money is taken here**: the client settles the returned order through `POST
    /v1/orders/{orderId}/pay`, which offers every rail.

    Creates **or reuses** exactly one unpaid order. The renewal order already waiting for the current
    period (the one the reminder mails link) is returned as it is; otherwise an unpaid prepayment for
    this period is returned; otherwise one is minted for the periods owed (at least one). Two clicks,
    two tabs or a retry therefore get the SAME order (`reused: true`, status `200`). The amount is
    always computed by the server, in integer minor units with its currency; the request has no body.

    Requires `billing.payment.manage` (the same authority as paying an invoice). Another organisation's
    subscription is `404`, never `403`. `422` carries a `code` in its details: `ALREADY_PAID` (this
    period is paid and is being applied), `SUBSCRIPTION_CANCELLED`, `NOT_RENEWABLE` (ended for good,
    comped, free, or a trial with no paid plan: its details then carry `checkout_url`, the checkout for
    the trialled plan), and prepay's own `RAIL_NOT_SUPPORTED` / `ORDER_IN_FLIGHT`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RenewNowOrder]
    """

    kwargs = _get_kwargs(
        subscription_id=subscription_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | RenewNowOrder | None:
    """Get the ONE unpaid order that renews this subscription now.

     The "Renew now" button (ONEPAY-A2, owner 2026-11-19: *"we need a proper renew now button at any
    time"*). Works at any time: before the due date (pays the next period ahead), after it, and while
    the subscription is frozen (a hand-paid plan freezes on its due date with no grace; paying restores
    the same sites). ⛔⛔ **No money is taken here**: the client settles the returned order through `POST
    /v1/orders/{orderId}/pay`, which offers every rail.

    Creates **or reuses** exactly one unpaid order. The renewal order already waiting for the current
    period (the one the reminder mails link) is returned as it is; otherwise an unpaid prepayment for
    this period is returned; otherwise one is minted for the periods owed (at least one). Two clicks,
    two tabs or a retry therefore get the SAME order (`reused: true`, status `200`). The amount is
    always computed by the server, in integer minor units with its currency; the request has no body.

    Requires `billing.payment.manage` (the same authority as paying an invoice). Another organisation's
    subscription is `404`, never `403`. `422` carries a `code` in its details: `ALREADY_PAID` (this
    period is paid and is being applied), `SUBSCRIPTION_CANCELLED`, `NOT_RENEWABLE` (ended for good,
    comped, free, or a trial with no paid plan: its details then carry `checkout_url`, the checkout for
    the trialled plan), and prepay's own `RAIL_NOT_SUPPORTED` / `ORDER_IN_FLIGHT`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RenewNowOrder
    """

    return (
        await asyncio_detailed(
            subscription_id=subscription_id,
            client=client,
        )
    ).parsed
