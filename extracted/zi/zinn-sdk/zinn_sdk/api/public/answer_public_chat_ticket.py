from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.answer_public_chat_ticket_body import AnswerPublicChatTicketBody
from ...models.error import Error
from ...models.public_support_answer import PublicSupportAnswer
from ...types import Response


def _get_kwargs(
    public_key: str,
    conversation_id: UUID,
    *,
    body: AnswerPublicChatTicketBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/chat/{public_key}/conversations/{conversation_id}/ticket/answer".format(
            public_key=quote(str(public_key), safe=""),
            conversation_id=quote(str(conversation_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PublicSupportAnswer | None:
    if response.status_code == 200:
        response_200 = PublicSupportAnswer.from_dict(response.json())

        return response_200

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
) -> Response[Error | PublicSupportAnswer]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    public_key: str,
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AnswerPublicChatTicketBody,
) -> Response[Error | PublicSupportAnswer]:
    """The AI answer shown before the chat's ticket is filed (our own websites only).

     **Anonymous**, authorised by `X-Zinn-Chat-Token` (s1014 L39). Only OUR OWN chat widget has this
    route; every customer's widget answers `404`. The same grounded answer as `POST
    /v1/public/support/deflect` (surface `chat`); pass its `deflection_id` to the ticket route when the
    visitor still wants the ticket. Never blocks the ticket.

    Args:
        public_key (str):
        conversation_id (UUID):
        body (AnswerPublicChatTicketBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicSupportAnswer]
    """

    kwargs = _get_kwargs(
        public_key=public_key,
        conversation_id=conversation_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    public_key: str,
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AnswerPublicChatTicketBody,
) -> Error | PublicSupportAnswer | None:
    """The AI answer shown before the chat's ticket is filed (our own websites only).

     **Anonymous**, authorised by `X-Zinn-Chat-Token` (s1014 L39). Only OUR OWN chat widget has this
    route; every customer's widget answers `404`. The same grounded answer as `POST
    /v1/public/support/deflect` (surface `chat`); pass its `deflection_id` to the ticket route when the
    visitor still wants the ticket. Never blocks the ticket.

    Args:
        public_key (str):
        conversation_id (UUID):
        body (AnswerPublicChatTicketBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicSupportAnswer
    """

    return sync_detailed(
        public_key=public_key,
        conversation_id=conversation_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    public_key: str,
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AnswerPublicChatTicketBody,
) -> Response[Error | PublicSupportAnswer]:
    """The AI answer shown before the chat's ticket is filed (our own websites only).

     **Anonymous**, authorised by `X-Zinn-Chat-Token` (s1014 L39). Only OUR OWN chat widget has this
    route; every customer's widget answers `404`. The same grounded answer as `POST
    /v1/public/support/deflect` (surface `chat`); pass its `deflection_id` to the ticket route when the
    visitor still wants the ticket. Never blocks the ticket.

    Args:
        public_key (str):
        conversation_id (UUID):
        body (AnswerPublicChatTicketBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicSupportAnswer]
    """

    kwargs = _get_kwargs(
        public_key=public_key,
        conversation_id=conversation_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    public_key: str,
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AnswerPublicChatTicketBody,
) -> Error | PublicSupportAnswer | None:
    """The AI answer shown before the chat's ticket is filed (our own websites only).

     **Anonymous**, authorised by `X-Zinn-Chat-Token` (s1014 L39). Only OUR OWN chat widget has this
    route; every customer's widget answers `404`. The same grounded answer as `POST
    /v1/public/support/deflect` (surface `chat`); pass its `deflection_id` to the ticket route when the
    visitor still wants the ticket. Never blocks the ticket.

    Args:
        public_key (str):
        conversation_id (UUID):
        body (AnswerPublicChatTicketBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicSupportAnswer
    """

    return (
        await asyncio_detailed(
            public_key=public_key,
            conversation_id=conversation_id,
            client=client,
            body=body,
        )
    ).parsed
