from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.conflict import Conflict
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.new_message import NewMessage
from ...models.not_found import NotFound
from ...models.payload_too_large import PayloadTooLarge
from ...models.queued_id import QueuedId
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...models.unsupported_media_type import UnsupportedMediaType
from ...types import UNSET, Response


def _get_kwargs(
    id: str,
    *,
    body: NewMessage,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/conversations/{id}/queue".format(
            id=quote(str(id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> (
    Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | PayloadTooLarge
    | QueuedId
    | ServerError
    | Unauthorized
    | UnsupportedMediaType
    | None
):
    if response.status_code == 202:
        response_202 = QueuedId.from_dict(response.json())

        return response_202

    if response.status_code == 400:
        response_400 = InvalidRequest.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Unauthorized.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Forbidden.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = NotFound.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Conflict.from_dict(response.json())

        return response_409

    if response.status_code == 413:
        response_413 = PayloadTooLarge.from_dict(response.json())

        return response_413

    if response.status_code == 415:
        response_415 = UnsupportedMediaType.from_dict(response.json())

        return response_415

    if response.status_code == 500:
        response_500 = ServerError.from_dict(response.json())

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[
    Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | PayloadTooLarge
    | QueuedId
    | ServerError
    | Unauthorized
    | UnsupportedMediaType
]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: NewMessage,
) -> Response[
    Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | PayloadTooLarge
    | QueuedId
    | ServerError
    | Unauthorized
    | UnsupportedMediaType
]:
    """Queues a message for after the running turn, at the end of the queue.
    Answered once stored, with the queue's new version; sent again with the same
    `idempotencyKey`, it answers the message already stored, queued or already
    in the inbox. A queue of 100 messages answers 409.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        body (NewMessage): A message to send to the conversation's agent: its text, its files, or
            both (400 with neither). At most 10 files and 40 MB of them; the agent
            finds each in the conversation's sandbox, and the message lists where.
            Each instance its text mentions (`Mention`) must be one its sender sees
            (400 otherwise, and for an unknown kind), and is opened in the
            conversation, `read`, once the agent reads the message. Each file its text
            mentions must be one of `listAttachments` (400 otherwise); the message
            lists where it is as it does its own files, with which it counts in the
            limits above.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Conflict | Forbidden | InvalidRequest | NotFound | PayloadTooLarge | QueuedId | ServerError | Unauthorized | UnsupportedMediaType]
    """

    kwargs = _get_kwargs(
        id=id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: NewMessage,
) -> (
    Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | PayloadTooLarge
    | QueuedId
    | ServerError
    | Unauthorized
    | UnsupportedMediaType
    | None
):
    """Queues a message for after the running turn, at the end of the queue.
    Answered once stored, with the queue's new version; sent again with the same
    `idempotencyKey`, it answers the message already stored, queued or already
    in the inbox. A queue of 100 messages answers 409.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        body (NewMessage): A message to send to the conversation's agent: its text, its files, or
            both (400 with neither). At most 10 files and 40 MB of them; the agent
            finds each in the conversation's sandbox, and the message lists where.
            Each instance its text mentions (`Mention`) must be one its sender sees
            (400 otherwise, and for an unknown kind), and is opened in the
            conversation, `read`, once the agent reads the message. Each file its text
            mentions must be one of `listAttachments` (400 otherwise); the message
            lists where it is as it does its own files, with which it counts in the
            limits above.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Conflict | Forbidden | InvalidRequest | NotFound | PayloadTooLarge | QueuedId | ServerError | Unauthorized | UnsupportedMediaType
    """

    return sync_detailed(
        id=id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: NewMessage,
) -> Response[
    Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | PayloadTooLarge
    | QueuedId
    | ServerError
    | Unauthorized
    | UnsupportedMediaType
]:
    """Queues a message for after the running turn, at the end of the queue.
    Answered once stored, with the queue's new version; sent again with the same
    `idempotencyKey`, it answers the message already stored, queued or already
    in the inbox. A queue of 100 messages answers 409.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        body (NewMessage): A message to send to the conversation's agent: its text, its files, or
            both (400 with neither). At most 10 files and 40 MB of them; the agent
            finds each in the conversation's sandbox, and the message lists where.
            Each instance its text mentions (`Mention`) must be one its sender sees
            (400 otherwise, and for an unknown kind), and is opened in the
            conversation, `read`, once the agent reads the message. Each file its text
            mentions must be one of `listAttachments` (400 otherwise); the message
            lists where it is as it does its own files, with which it counts in the
            limits above.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Conflict | Forbidden | InvalidRequest | NotFound | PayloadTooLarge | QueuedId | ServerError | Unauthorized | UnsupportedMediaType]
    """

    kwargs = _get_kwargs(
        id=id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: NewMessage,
) -> (
    Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | PayloadTooLarge
    | QueuedId
    | ServerError
    | Unauthorized
    | UnsupportedMediaType
    | None
):
    """Queues a message for after the running turn, at the end of the queue.
    Answered once stored, with the queue's new version; sent again with the same
    `idempotencyKey`, it answers the message already stored, queued or already
    in the inbox. A queue of 100 messages answers 409.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        body (NewMessage): A message to send to the conversation's agent: its text, its files, or
            both (400 with neither). At most 10 files and 40 MB of them; the agent
            finds each in the conversation's sandbox, and the message lists where.
            Each instance its text mentions (`Mention`) must be one its sender sees
            (400 otherwise, and for an unknown kind), and is opened in the
            conversation, `read`, once the agent reads the message. Each file its text
            mentions must be one of `listAttachments` (400 otherwise); the message
            lists where it is as it does its own files, with which it counts in the
            limits above.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Conflict | Forbidden | InvalidRequest | NotFound | PayloadTooLarge | QueuedId | ServerError | Unauthorized | UnsupportedMediaType
    """

    return (
        await asyncio_detailed(
            id=id,
            client=client,
            body=body,
        )
    ).parsed
