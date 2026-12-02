from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.assistant_escalation import AssistantEscalation
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    conversation_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/assistant/conversations/{conversation_id}/escalate".format(
            conversation_id=quote(str(conversation_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AssistantEscalation | Error | None:
    if response.status_code == 200:
        response_200 = AssistantEscalation.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = AssistantEscalation.from_dict(response.json())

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
) -> Response[AssistantEscalation | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AssistantEscalation | Error]:
    """Turn a conversation into a support ticket.

     ⭐ The point of `needs_human`. Opens a ticket carrying the whole transcript, so the customer does not
    start again somewhere else and the agent opens something that already contains the question and what
    the assistant could not do. **Idempotent** — a second call returns the same ticket with `200` rather
    than opening a duplicate. Requires `tickets.reply`. ⭐ Spam guard (s1014 TICKETSPAM): the support
    restriction and rate limit apply here as on `createTicket`, and past the open-ticket limit the hand-
    off joins the newest open ticket (`200` with `merged`).

    Args:
        conversation_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AssistantEscalation | Error]
    """

    kwargs = _get_kwargs(
        conversation_id=conversation_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AssistantEscalation | Error | None:
    """Turn a conversation into a support ticket.

     ⭐ The point of `needs_human`. Opens a ticket carrying the whole transcript, so the customer does not
    start again somewhere else and the agent opens something that already contains the question and what
    the assistant could not do. **Idempotent** — a second call returns the same ticket with `200` rather
    than opening a duplicate. Requires `tickets.reply`. ⭐ Spam guard (s1014 TICKETSPAM): the support
    restriction and rate limit apply here as on `createTicket`, and past the open-ticket limit the hand-
    off joins the newest open ticket (`200` with `merged`).

    Args:
        conversation_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AssistantEscalation | Error
    """

    return sync_detailed(
        conversation_id=conversation_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AssistantEscalation | Error]:
    """Turn a conversation into a support ticket.

     ⭐ The point of `needs_human`. Opens a ticket carrying the whole transcript, so the customer does not
    start again somewhere else and the agent opens something that already contains the question and what
    the assistant could not do. **Idempotent** — a second call returns the same ticket with `200` rather
    than opening a duplicate. Requires `tickets.reply`. ⭐ Spam guard (s1014 TICKETSPAM): the support
    restriction and rate limit apply here as on `createTicket`, and past the open-ticket limit the hand-
    off joins the newest open ticket (`200` with `merged`).

    Args:
        conversation_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AssistantEscalation | Error]
    """

    kwargs = _get_kwargs(
        conversation_id=conversation_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AssistantEscalation | Error | None:
    """Turn a conversation into a support ticket.

     ⭐ The point of `needs_human`. Opens a ticket carrying the whole transcript, so the customer does not
    start again somewhere else and the agent opens something that already contains the question and what
    the assistant could not do. **Idempotent** — a second call returns the same ticket with `200` rather
    than opening a duplicate. Requires `tickets.reply`. ⭐ Spam guard (s1014 TICKETSPAM): the support
    restriction and rate limit apply here as on `createTicket`, and past the open-ticket limit the hand-
    off joins the newest open ticket (`200` with `merged`).

    Args:
        conversation_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AssistantEscalation | Error
    """

    return (
        await asyncio_detailed(
            conversation_id=conversation_id,
            client=client,
        )
    ).parsed
