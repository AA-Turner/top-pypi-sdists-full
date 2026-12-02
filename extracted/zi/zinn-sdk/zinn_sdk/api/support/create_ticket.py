from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.ticket_create import TicketCreate
from ...models.ticket_detail import TicketDetail
from ...types import Response


def _get_kwargs(
    *,
    body: TicketCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/tickets",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | TicketDetail | None:
    if response.status_code == 200:
        response_200 = TicketDetail.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = TicketDetail.from_dict(response.json())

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
) -> Response[Error | TicketDetail]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TicketCreate,
) -> Response[Error | TicketDetail]:
    """Open a support ticket.

     Opens a ticket in `open` with the supplied `body` as its first message, and publishes
    `ticket.created` (which sends the customer a localized acknowledgement via the notification
    consumer). `channel` is server-decided — it is not accepted from the client. A supplied `site_id` or
    `invoice_id` must belong to the same org or the request is a `404`. Requires `tickets.reply`.

    ⭐ Spam guard (s1014 TICKETSPAM, V1's ticket limits): a request identical to one already on an open
    ticket, or a new one while the org (per client org) already has the open-ticket limit of customer
    tickets open, is **not** opened as another ticket — it is answered `200` with the existing ticket
    and a `merged` block (`duplicate`: nothing is written; `open_limit`: the request is appended to the
    newest open ticket as the customer's message). Never refused, never lost.

    ⭐ The support AI goes first (s1014 TICKETAI, owner 2026-10-27): a new ticket opens only after an AI
    attempt — `POST /v1/tickets/deflect` with `ask_ai: true` — in the same org within the last 24 hours
    that has not already become a ticket; send its `deflection_id` (without one, the org's most recent
    unused attempt from the last 30 minutes stands in). Otherwise the request is a `422` whose `details`
    carry `{"code": "ai_attempt_required"}`. An attempt that FAILED (provider outage, refused, an answer
    request that never completed) still counts — the rule is that the AI goes first, never that it
    succeeds. One attempt opens one ticket. What the AI said and what its live checks found are put on
    the ticket as a staff-only note. Exceptions: `category` `abuse` or `legal` goes straight to the team
    (owner ruling *"Abuse and legal only"* — billing goes through the AI, which can check invoices),
    chosen by the customer, not detected from the text. A spam-guard merge (above) needs no attempt.

    Args:
        body (TicketCreate): Open a ticket. `channel` is deliberately absent — it is server-
            decided, so a caller cannot claim an API request arrived by another route.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TicketDetail]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: TicketCreate,
) -> Error | TicketDetail | None:
    """Open a support ticket.

     Opens a ticket in `open` with the supplied `body` as its first message, and publishes
    `ticket.created` (which sends the customer a localized acknowledgement via the notification
    consumer). `channel` is server-decided — it is not accepted from the client. A supplied `site_id` or
    `invoice_id` must belong to the same org or the request is a `404`. Requires `tickets.reply`.

    ⭐ Spam guard (s1014 TICKETSPAM, V1's ticket limits): a request identical to one already on an open
    ticket, or a new one while the org (per client org) already has the open-ticket limit of customer
    tickets open, is **not** opened as another ticket — it is answered `200` with the existing ticket
    and a `merged` block (`duplicate`: nothing is written; `open_limit`: the request is appended to the
    newest open ticket as the customer's message). Never refused, never lost.

    ⭐ The support AI goes first (s1014 TICKETAI, owner 2026-10-27): a new ticket opens only after an AI
    attempt — `POST /v1/tickets/deflect` with `ask_ai: true` — in the same org within the last 24 hours
    that has not already become a ticket; send its `deflection_id` (without one, the org's most recent
    unused attempt from the last 30 minutes stands in). Otherwise the request is a `422` whose `details`
    carry `{"code": "ai_attempt_required"}`. An attempt that FAILED (provider outage, refused, an answer
    request that never completed) still counts — the rule is that the AI goes first, never that it
    succeeds. One attempt opens one ticket. What the AI said and what its live checks found are put on
    the ticket as a staff-only note. Exceptions: `category` `abuse` or `legal` goes straight to the team
    (owner ruling *"Abuse and legal only"* — billing goes through the AI, which can check invoices),
    chosen by the customer, not detected from the text. A spam-guard merge (above) needs no attempt.

    Args:
        body (TicketCreate): Open a ticket. `channel` is deliberately absent — it is server-
            decided, so a caller cannot claim an API request arrived by another route.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TicketDetail
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TicketCreate,
) -> Response[Error | TicketDetail]:
    """Open a support ticket.

     Opens a ticket in `open` with the supplied `body` as its first message, and publishes
    `ticket.created` (which sends the customer a localized acknowledgement via the notification
    consumer). `channel` is server-decided — it is not accepted from the client. A supplied `site_id` or
    `invoice_id` must belong to the same org or the request is a `404`. Requires `tickets.reply`.

    ⭐ Spam guard (s1014 TICKETSPAM, V1's ticket limits): a request identical to one already on an open
    ticket, or a new one while the org (per client org) already has the open-ticket limit of customer
    tickets open, is **not** opened as another ticket — it is answered `200` with the existing ticket
    and a `merged` block (`duplicate`: nothing is written; `open_limit`: the request is appended to the
    newest open ticket as the customer's message). Never refused, never lost.

    ⭐ The support AI goes first (s1014 TICKETAI, owner 2026-10-27): a new ticket opens only after an AI
    attempt — `POST /v1/tickets/deflect` with `ask_ai: true` — in the same org within the last 24 hours
    that has not already become a ticket; send its `deflection_id` (without one, the org's most recent
    unused attempt from the last 30 minutes stands in). Otherwise the request is a `422` whose `details`
    carry `{"code": "ai_attempt_required"}`. An attempt that FAILED (provider outage, refused, an answer
    request that never completed) still counts — the rule is that the AI goes first, never that it
    succeeds. One attempt opens one ticket. What the AI said and what its live checks found are put on
    the ticket as a staff-only note. Exceptions: `category` `abuse` or `legal` goes straight to the team
    (owner ruling *"Abuse and legal only"* — billing goes through the AI, which can check invoices),
    chosen by the customer, not detected from the text. A spam-guard merge (above) needs no attempt.

    Args:
        body (TicketCreate): Open a ticket. `channel` is deliberately absent — it is server-
            decided, so a caller cannot claim an API request arrived by another route.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TicketDetail]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: TicketCreate,
) -> Error | TicketDetail | None:
    """Open a support ticket.

     Opens a ticket in `open` with the supplied `body` as its first message, and publishes
    `ticket.created` (which sends the customer a localized acknowledgement via the notification
    consumer). `channel` is server-decided — it is not accepted from the client. A supplied `site_id` or
    `invoice_id` must belong to the same org or the request is a `404`. Requires `tickets.reply`.

    ⭐ Spam guard (s1014 TICKETSPAM, V1's ticket limits): a request identical to one already on an open
    ticket, or a new one while the org (per client org) already has the open-ticket limit of customer
    tickets open, is **not** opened as another ticket — it is answered `200` with the existing ticket
    and a `merged` block (`duplicate`: nothing is written; `open_limit`: the request is appended to the
    newest open ticket as the customer's message). Never refused, never lost.

    ⭐ The support AI goes first (s1014 TICKETAI, owner 2026-10-27): a new ticket opens only after an AI
    attempt — `POST /v1/tickets/deflect` with `ask_ai: true` — in the same org within the last 24 hours
    that has not already become a ticket; send its `deflection_id` (without one, the org's most recent
    unused attempt from the last 30 minutes stands in). Otherwise the request is a `422` whose `details`
    carry `{"code": "ai_attempt_required"}`. An attempt that FAILED (provider outage, refused, an answer
    request that never completed) still counts — the rule is that the AI goes first, never that it
    succeeds. One attempt opens one ticket. What the AI said and what its live checks found are put on
    the ticket as a staff-only note. Exceptions: `category` `abuse` or `legal` goes straight to the team
    (owner ruling *"Abuse and legal only"* — billing goes through the AI, which can check invoices),
    chosen by the customer, not detected from the text. A spam-guard merge (above) needs no attempt.

    Args:
        body (TicketCreate): Open a ticket. `channel` is deliberately absent — it is server-
            decided, so a caller cannot claim an API request arrived by another route.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TicketDetail
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
