from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.ticket_detail import TicketDetail
from ...models.ticket_reply_create import TicketReplyCreate
from ...types import Response


def _get_kwargs(
    ticket_id: UUID,
    *,
    body: TicketReplyCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/tickets/{ticket_id}/messages".format(
            ticket_id=quote(str(ticket_id), safe=""),
        ),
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
    ticket_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TicketReplyCreate,
) -> Response[Error | TicketDetail]:
    """Reply to a support ticket.

     Appends a customer message and returns the thread to `open`. Replying to a `solved` ticket reopens
    it. A **closed** ticket is rejected with a `422` whose error code is the stable `TICKET_CLOSED`, so
    a client can offer "reopen" without string-matching a translated message. Requires `tickets.reply`.

    ⭐ Spam guard (s1014 TICKETSPAM): the same message as the customer's previous, still-unanswered one
    is kept once (`200`, nothing written). After the unanswered-reply limit the customer waits for an
    answer — `429` with `details[0].code` = `replies_waiting` (V1's follow-up limit), which the
    dashboard renders translated.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (TicketReplyCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TicketDetail]
    """

    kwargs = _get_kwargs(
        ticket_id=ticket_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    ticket_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TicketReplyCreate,
) -> Error | TicketDetail | None:
    """Reply to a support ticket.

     Appends a customer message and returns the thread to `open`. Replying to a `solved` ticket reopens
    it. A **closed** ticket is rejected with a `422` whose error code is the stable `TICKET_CLOSED`, so
    a client can offer "reopen" without string-matching a translated message. Requires `tickets.reply`.

    ⭐ Spam guard (s1014 TICKETSPAM): the same message as the customer's previous, still-unanswered one
    is kept once (`200`, nothing written). After the unanswered-reply limit the customer waits for an
    answer — `429` with `details[0].code` = `replies_waiting` (V1's follow-up limit), which the
    dashboard renders translated.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (TicketReplyCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TicketDetail
    """

    return sync_detailed(
        ticket_id=ticket_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    ticket_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TicketReplyCreate,
) -> Response[Error | TicketDetail]:
    """Reply to a support ticket.

     Appends a customer message and returns the thread to `open`. Replying to a `solved` ticket reopens
    it. A **closed** ticket is rejected with a `422` whose error code is the stable `TICKET_CLOSED`, so
    a client can offer "reopen" without string-matching a translated message. Requires `tickets.reply`.

    ⭐ Spam guard (s1014 TICKETSPAM): the same message as the customer's previous, still-unanswered one
    is kept once (`200`, nothing written). After the unanswered-reply limit the customer waits for an
    answer — `429` with `details[0].code` = `replies_waiting` (V1's follow-up limit), which the
    dashboard renders translated.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (TicketReplyCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TicketDetail]
    """

    kwargs = _get_kwargs(
        ticket_id=ticket_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    ticket_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TicketReplyCreate,
) -> Error | TicketDetail | None:
    """Reply to a support ticket.

     Appends a customer message and returns the thread to `open`. Replying to a `solved` ticket reopens
    it. A **closed** ticket is rejected with a `422` whose error code is the stable `TICKET_CLOSED`, so
    a client can offer "reopen" without string-matching a translated message. Requires `tickets.reply`.

    ⭐ Spam guard (s1014 TICKETSPAM): the same message as the customer's previous, still-unanswered one
    is kept once (`200`, nothing written). After the unanswered-reply limit the customer waits for an
    answer — `429` with `details[0].code` = `replies_waiting` (V1's follow-up limit), which the
    dashboard renders translated.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (TicketReplyCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TicketDetail
    """

    return (
        await asyncio_detailed(
            ticket_id=ticket_id,
            client=client,
            body=body,
        )
    ).parsed
