from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.not_found import NotFound
from ...models.sent_message import SentMessage
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response


def _get_kwargs(
    id: str,
    message_id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/conversations/{id}/queue/{message_id}/steer".format(
            id=quote(str(id), safe=""),
            message_id=quote(str(message_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Forbidden | InvalidRequest | NotFound | SentMessage | ServerError | Unauthorized | None:
    if response.status_code == 202:
        response_202 = SentMessage.from_dict(response.json())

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

    if response.status_code == 500:
        response_500 = ServerError.from_dict(response.json())

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Forbidden | InvalidRequest | NotFound | SentMessage | ServerError | Unauthorized]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    id: str,
    message_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Forbidden | InvalidRequest | NotFound | SentMessage | ServerError | Unauthorized]:
    """Steers a queued message: it leaves the queue for the inbox and the record
    now, keeping its ID, for the agent's running turn or the next one, even
    while the queue is paused. Steered again, it answers the message as stored;
    a message never queued answers 404.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        message_id (str): A message's ID: `msg_` and a UUIDv7.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | InvalidRequest | NotFound | SentMessage | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
        message_id=message_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    id: str,
    message_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Forbidden | InvalidRequest | NotFound | SentMessage | ServerError | Unauthorized | None:
    """Steers a queued message: it leaves the queue for the inbox and the record
    now, keeping its ID, for the agent's running turn or the next one, even
    while the queue is paused. Steered again, it answers the message as stored;
    a message never queued answers 404.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        message_id (str): A message's ID: `msg_` and a UUIDv7.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | InvalidRequest | NotFound | SentMessage | ServerError | Unauthorized
    """

    return sync_detailed(
        id=id,
        message_id=message_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    id: str,
    message_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Forbidden | InvalidRequest | NotFound | SentMessage | ServerError | Unauthorized]:
    """Steers a queued message: it leaves the queue for the inbox and the record
    now, keeping its ID, for the agent's running turn or the next one, even
    while the queue is paused. Steered again, it answers the message as stored;
    a message never queued answers 404.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        message_id (str): A message's ID: `msg_` and a UUIDv7.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | InvalidRequest | NotFound | SentMessage | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
        message_id=message_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    id: str,
    message_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Forbidden | InvalidRequest | NotFound | SentMessage | ServerError | Unauthorized | None:
    """Steers a queued message: it leaves the queue for the inbox and the record
    now, keeping its ID, for the agent's running turn or the next one, even
    while the queue is paused. Steered again, it answers the message as stored;
    a message never queued answers 404.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        message_id (str): A message's ID: `msg_` and a UUIDv7.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | InvalidRequest | NotFound | SentMessage | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            id=id,
            message_id=message_id,
            client=client,
        )
    ).parsed
