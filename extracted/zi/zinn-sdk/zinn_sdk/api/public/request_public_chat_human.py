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
        "method": "post",
        "url": "/v1/public/chat/{public_key}/conversations/{conversation_id}/human".format(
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
    """The visitor asks for a person.

     **Anonymous**, authorised by `X-Zinn-Chat-Token`. Moves the conversation into the operator queue.
    Idempotent — asking twice is the same as asking once.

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
    """The visitor asks for a person.

     **Anonymous**, authorised by `X-Zinn-Chat-Token`. Moves the conversation into the operator queue.
    Idempotent — asking twice is the same as asking once.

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
    """The visitor asks for a person.

     **Anonymous**, authorised by `X-Zinn-Chat-Token`. Moves the conversation into the operator queue.
    Idempotent — asking twice is the same as asking once.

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
    """The visitor asks for a person.

     **Anonymous**, authorised by `X-Zinn-Chat-Token`. Moves the conversation into the operator queue.
    Idempotent — asking twice is the same as asking once.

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
