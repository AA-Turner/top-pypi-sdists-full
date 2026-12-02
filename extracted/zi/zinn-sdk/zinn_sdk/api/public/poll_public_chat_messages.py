from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.public_chat_thread import PublicChatThread
from ...types import UNSET, Response, Unset


def _get_kwargs(
    public_key: str,
    conversation_id: UUID,
    *,
    after: int | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["after"] = after

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/chat/{public_key}/conversations/{conversation_id}/messages".format(
            public_key=quote(str(public_key), safe=""),
            conversation_id=quote(str(conversation_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PublicChatThread | None:
    if response.status_code == 200:
        response_200 = PublicChatThread.from_dict(response.json())

        return response_200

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
) -> Response[Error | PublicChatThread]:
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
    after: int | Unset = UNSET,
) -> Response[Error | PublicChatThread]:
    """Anything said since the visitor's cursor.

     **Anonymous**, authorised by `X-Zinn-Chat-Token`. Returns immediately — empty if there is nothing —
    and tells the caller when to ask again in `pollAfterMs`.

    ⛔ This endpoint does **not** hold the connection open, and no future version of it should. The
    engine is WSGI with a small fixed number of concurrent request slots, so a long-poll or an SSE
    stream here would consume a share of the entire platform's capacity per open chat. When concurrency
    outgrows short-polling, chat moves to its own ASGI service — it does not become a socket on this
    one.

    ⭐ `pollAfterMs` is decided by the server, never by the widget. A cadence baked into a JavaScript
    file is cached on somebody else's site behind somebody else's CDN, so the one number governing
    fleet-wide load would be the one number we could not change.

    Args:
        public_key (str):
        conversation_id (UUID):
        after (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicChatThread]
    """

    kwargs = _get_kwargs(
        public_key=public_key,
        conversation_id=conversation_id,
        after=after,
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
    after: int | Unset = UNSET,
) -> Error | PublicChatThread | None:
    """Anything said since the visitor's cursor.

     **Anonymous**, authorised by `X-Zinn-Chat-Token`. Returns immediately — empty if there is nothing —
    and tells the caller when to ask again in `pollAfterMs`.

    ⛔ This endpoint does **not** hold the connection open, and no future version of it should. The
    engine is WSGI with a small fixed number of concurrent request slots, so a long-poll or an SSE
    stream here would consume a share of the entire platform's capacity per open chat. When concurrency
    outgrows short-polling, chat moves to its own ASGI service — it does not become a socket on this
    one.

    ⭐ `pollAfterMs` is decided by the server, never by the widget. A cadence baked into a JavaScript
    file is cached on somebody else's site behind somebody else's CDN, so the one number governing
    fleet-wide load would be the one number we could not change.

    Args:
        public_key (str):
        conversation_id (UUID):
        after (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicChatThread
    """

    return sync_detailed(
        public_key=public_key,
        conversation_id=conversation_id,
        client=client,
        after=after,
    ).parsed


async def asyncio_detailed(
    public_key: str,
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    after: int | Unset = UNSET,
) -> Response[Error | PublicChatThread]:
    """Anything said since the visitor's cursor.

     **Anonymous**, authorised by `X-Zinn-Chat-Token`. Returns immediately — empty if there is nothing —
    and tells the caller when to ask again in `pollAfterMs`.

    ⛔ This endpoint does **not** hold the connection open, and no future version of it should. The
    engine is WSGI with a small fixed number of concurrent request slots, so a long-poll or an SSE
    stream here would consume a share of the entire platform's capacity per open chat. When concurrency
    outgrows short-polling, chat moves to its own ASGI service — it does not become a socket on this
    one.

    ⭐ `pollAfterMs` is decided by the server, never by the widget. A cadence baked into a JavaScript
    file is cached on somebody else's site behind somebody else's CDN, so the one number governing
    fleet-wide load would be the one number we could not change.

    Args:
        public_key (str):
        conversation_id (UUID):
        after (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicChatThread]
    """

    kwargs = _get_kwargs(
        public_key=public_key,
        conversation_id=conversation_id,
        after=after,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    public_key: str,
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    after: int | Unset = UNSET,
) -> Error | PublicChatThread | None:
    """Anything said since the visitor's cursor.

     **Anonymous**, authorised by `X-Zinn-Chat-Token`. Returns immediately — empty if there is nothing —
    and tells the caller when to ask again in `pollAfterMs`.

    ⛔ This endpoint does **not** hold the connection open, and no future version of it should. The
    engine is WSGI with a small fixed number of concurrent request slots, so a long-poll or an SSE
    stream here would consume a share of the entire platform's capacity per open chat. When concurrency
    outgrows short-polling, chat moves to its own ASGI service — it does not become a socket on this
    one.

    ⭐ `pollAfterMs` is decided by the server, never by the widget. A cadence baked into a JavaScript
    file is cached on somebody else's site behind somebody else's CDN, so the one number governing
    fleet-wide load would be the one number we could not change.

    Args:
        public_key (str):
        conversation_id (UUID):
        after (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicChatThread
    """

    return (
        await asyncio_detailed(
            public_key=public_key,
            conversation_id=conversation_id,
            client=client,
            after=after,
        )
    ).parsed
