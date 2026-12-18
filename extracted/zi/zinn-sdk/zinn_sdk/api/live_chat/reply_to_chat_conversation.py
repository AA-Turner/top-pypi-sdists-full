from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.chat_reply_create import ChatReplyCreate
from ...models.chat_reply_result import ChatReplyResult
from ...models.error import Error
from ...models.reply_to_chat_conversation_files_body import ReplyToChatConversationFilesBody
from ...types import UNSET, Response


def _get_kwargs(
    conversation_id: UUID,
    *,
    body: ChatReplyCreate | ReplyToChatConversationFilesBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/chat/conversations/{conversation_id}/messages".format(
            conversation_id=quote(str(conversation_id), safe=""),
        ),
    }

    if isinstance(body, ChatReplyCreate):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/json"
    if isinstance(body, ReplyToChatConversationFilesBody):
        _kwargs["files"] = body.to_multipart()

        headers["Content-Type"] = "multipart/form-data; boundary=+++"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ChatReplyResult | Error | None:
    if response.status_code == 201:
        response_201 = ChatReplyResult.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ChatReplyResult | Error]:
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
    body: ChatReplyCreate | ReplyToChatConversationFilesBody | Unset = UNSET,
) -> Response[ChatReplyResult | Error]:
    """An operator answers a visitor.

     Requires `livechat.reply`. Claims the conversation for the caller if nobody has it yet, so the
    assistant stops answering over the top of a person. Send multipart with a `file` (and an optional
    `message`) to send a file: it is scanned on our platform like a visitor's file (10 MB, allow-listed
    types); an infected file is refused (422) and its bytes deleted.

    Args:
        conversation_id (UUID):
        body (ChatReplyCreate):
        body (ReplyToChatConversationFilesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ChatReplyResult | Error]
    """

    kwargs = _get_kwargs(
        conversation_id=conversation_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ChatReplyCreate | ReplyToChatConversationFilesBody | Unset = UNSET,
) -> ChatReplyResult | Error | None:
    """An operator answers a visitor.

     Requires `livechat.reply`. Claims the conversation for the caller if nobody has it yet, so the
    assistant stops answering over the top of a person. Send multipart with a `file` (and an optional
    `message`) to send a file: it is scanned on our platform like a visitor's file (10 MB, allow-listed
    types); an infected file is refused (422) and its bytes deleted.

    Args:
        conversation_id (UUID):
        body (ChatReplyCreate):
        body (ReplyToChatConversationFilesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ChatReplyResult | Error
    """

    return sync_detailed(
        conversation_id=conversation_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ChatReplyCreate | ReplyToChatConversationFilesBody | Unset = UNSET,
) -> Response[ChatReplyResult | Error]:
    """An operator answers a visitor.

     Requires `livechat.reply`. Claims the conversation for the caller if nobody has it yet, so the
    assistant stops answering over the top of a person. Send multipart with a `file` (and an optional
    `message`) to send a file: it is scanned on our platform like a visitor's file (10 MB, allow-listed
    types); an infected file is refused (422) and its bytes deleted.

    Args:
        conversation_id (UUID):
        body (ChatReplyCreate):
        body (ReplyToChatConversationFilesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ChatReplyResult | Error]
    """

    kwargs = _get_kwargs(
        conversation_id=conversation_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ChatReplyCreate | ReplyToChatConversationFilesBody | Unset = UNSET,
) -> ChatReplyResult | Error | None:
    """An operator answers a visitor.

     Requires `livechat.reply`. Claims the conversation for the caller if nobody has it yet, so the
    assistant stops answering over the top of a person. Send multipart with a `file` (and an optional
    `message`) to send a file: it is scanned on our platform like a visitor's file (10 MB, allow-listed
    types); an infected file is refused (422) and its bytes deleted.

    Args:
        conversation_id (UUID):
        body (ChatReplyCreate):
        body (ReplyToChatConversationFilesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ChatReplyResult | Error
    """

    return (
        await asyncio_detailed(
            conversation_id=conversation_id,
            client=client,
            body=body,
        )
    ).parsed
