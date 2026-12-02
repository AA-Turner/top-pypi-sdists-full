from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_payout_mark_sent import MarketplacePayoutMarkSent
from ...models.marketplace_payout_queue_row import MarketplacePayoutQueueRow
from ...types import Response


def _get_kwargs(
    payout_id: UUID,
    *,
    body: MarketplacePayoutMarkSent,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/marketplace/payout-queue/{payout_id}/mark-sent".format(
            payout_id=quote(str(payout_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplacePayoutQueueRow | None:
    if response.status_code == 200:
        response_200 = MarketplacePayoutQueueRow.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarketplacePayoutQueueRow]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    payout_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplacePayoutMarkSent,
) -> Response[Error | MarketplacePayoutQueueRow]:
    """Record that an operator sent a held payout by hand.

     ⛔⛔ **This records a transfer that has ALREADY happened outside the platform.** It moves no money and
    can move none — the rails it exists for are precisely the ones with no registered driver, which is
    why the payout was held. It closes the loop: settles the ledger, stamps the reference, and leaves an
    audit row naming the human who says they sent it.

    Takes `marketplace.manage` — the permission the CRITICAL payout alert names. Asserting "this money
    left" is a money authority, not a read.

    `external_ref` is REQUIRED. There is no provider callback behind a hand-sent payout to reconcile
    against later, so this row is the only record that the money left, and "I sent it" with nothing to
    point at is unauditable.

    Refused with 422 — never 404 — when the payout is not held for a hand-send, naming the state it is
    actually in: two operators working the same queue must be told "already paid" rather than "no such
    payout", which reads as a broken screen and invites sending the money twice. Also refused when the
    destination is not a verified, out-of-hold row belonging to the vendor (docs/82 §7c), which the
    database enforces independently.

    Args:
        payout_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MarketplacePayoutMarkSent):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePayoutQueueRow]
    """

    kwargs = _get_kwargs(
        payout_id=payout_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    payout_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplacePayoutMarkSent,
) -> Error | MarketplacePayoutQueueRow | None:
    """Record that an operator sent a held payout by hand.

     ⛔⛔ **This records a transfer that has ALREADY happened outside the platform.** It moves no money and
    can move none — the rails it exists for are precisely the ones with no registered driver, which is
    why the payout was held. It closes the loop: settles the ledger, stamps the reference, and leaves an
    audit row naming the human who says they sent it.

    Takes `marketplace.manage` — the permission the CRITICAL payout alert names. Asserting "this money
    left" is a money authority, not a read.

    `external_ref` is REQUIRED. There is no provider callback behind a hand-sent payout to reconcile
    against later, so this row is the only record that the money left, and "I sent it" with nothing to
    point at is unauditable.

    Refused with 422 — never 404 — when the payout is not held for a hand-send, naming the state it is
    actually in: two operators working the same queue must be told "already paid" rather than "no such
    payout", which reads as a broken screen and invites sending the money twice. Also refused when the
    destination is not a verified, out-of-hold row belonging to the vendor (docs/82 §7c), which the
    database enforces independently.

    Args:
        payout_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MarketplacePayoutMarkSent):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePayoutQueueRow
    """

    return sync_detailed(
        payout_id=payout_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    payout_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplacePayoutMarkSent,
) -> Response[Error | MarketplacePayoutQueueRow]:
    """Record that an operator sent a held payout by hand.

     ⛔⛔ **This records a transfer that has ALREADY happened outside the platform.** It moves no money and
    can move none — the rails it exists for are precisely the ones with no registered driver, which is
    why the payout was held. It closes the loop: settles the ledger, stamps the reference, and leaves an
    audit row naming the human who says they sent it.

    Takes `marketplace.manage` — the permission the CRITICAL payout alert names. Asserting "this money
    left" is a money authority, not a read.

    `external_ref` is REQUIRED. There is no provider callback behind a hand-sent payout to reconcile
    against later, so this row is the only record that the money left, and "I sent it" with nothing to
    point at is unauditable.

    Refused with 422 — never 404 — when the payout is not held for a hand-send, naming the state it is
    actually in: two operators working the same queue must be told "already paid" rather than "no such
    payout", which reads as a broken screen and invites sending the money twice. Also refused when the
    destination is not a verified, out-of-hold row belonging to the vendor (docs/82 §7c), which the
    database enforces independently.

    Args:
        payout_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MarketplacePayoutMarkSent):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePayoutQueueRow]
    """

    kwargs = _get_kwargs(
        payout_id=payout_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    payout_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplacePayoutMarkSent,
) -> Error | MarketplacePayoutQueueRow | None:
    """Record that an operator sent a held payout by hand.

     ⛔⛔ **This records a transfer that has ALREADY happened outside the platform.** It moves no money and
    can move none — the rails it exists for are precisely the ones with no registered driver, which is
    why the payout was held. It closes the loop: settles the ledger, stamps the reference, and leaves an
    audit row naming the human who says they sent it.

    Takes `marketplace.manage` — the permission the CRITICAL payout alert names. Asserting "this money
    left" is a money authority, not a read.

    `external_ref` is REQUIRED. There is no provider callback behind a hand-sent payout to reconcile
    against later, so this row is the only record that the money left, and "I sent it" with nothing to
    point at is unauditable.

    Refused with 422 — never 404 — when the payout is not held for a hand-send, naming the state it is
    actually in: two operators working the same queue must be told "already paid" rather than "no such
    payout", which reads as a broken screen and invites sending the money twice. Also refused when the
    destination is not a verified, out-of-hold row belonging to the vendor (docs/82 §7c), which the
    database enforces independently.

    Args:
        payout_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MarketplacePayoutMarkSent):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePayoutQueueRow
    """

    return (
        await asyncio_detailed(
            payout_id=payout_id,
            client=client,
            body=body,
        )
    ).parsed
