from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.conflict import Conflict
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.not_found import NotFound
from ...models.precondition_failed import PreconditionFailed
from ...models.queue import Queue
from ...models.queue_replace import QueueReplace
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response, Unset


def _get_kwargs(
    id: str,
    *,
    body: QueueReplace,
    if_match: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(if_match, Unset):
        headers["If-Match"] = if_match

    _kwargs: dict[str, Any] = {
        "method": "put",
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
    | PreconditionFailed
    | Queue
    | ServerError
    | Unauthorized
    | None
):
    if response.status_code == 200:
        response_200 = Queue.from_dict(response.json())

        return response_200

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

    if response.status_code == 412:
        response_412 = PreconditionFailed.from_dict(response.json())

        return response_412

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
    | PreconditionFailed
    | Queue
    | ServerError
    | Unauthorized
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
    body: QueueReplace,
    if_match: str | Unset = UNSET,
) -> Response[
    Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | PreconditionFailed
    | Queue
    | ServerError
    | Unauthorized
]:
    """Rewrites the queue whole: reorders, edits and deletes in one write, never
    adds (`sendToQueue` does). With `If-Match`, only if the queue is still at
    that version (412 otherwise); without, the last write wins. A message no
    longer queued (steered or released meanwhile) answers 409.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        if_match (str | Unset):
        body (QueueReplace): The queue as its creator rewrites it, whole: the messages to keep, in
            their
            new order, each with its text. A queued message left out is deleted.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Conflict | Forbidden | InvalidRequest | NotFound | PreconditionFailed | Queue | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
        body=body,
        if_match=if_match,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: QueueReplace,
    if_match: str | Unset = UNSET,
) -> (
    Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | PreconditionFailed
    | Queue
    | ServerError
    | Unauthorized
    | None
):
    """Rewrites the queue whole: reorders, edits and deletes in one write, never
    adds (`sendToQueue` does). With `If-Match`, only if the queue is still at
    that version (412 otherwise); without, the last write wins. A message no
    longer queued (steered or released meanwhile) answers 409.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        if_match (str | Unset):
        body (QueueReplace): The queue as its creator rewrites it, whole: the messages to keep, in
            their
            new order, each with its text. A queued message left out is deleted.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Conflict | Forbidden | InvalidRequest | NotFound | PreconditionFailed | Queue | ServerError | Unauthorized
    """

    return sync_detailed(
        id=id,
        client=client,
        body=body,
        if_match=if_match,
    ).parsed


async def asyncio_detailed(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: QueueReplace,
    if_match: str | Unset = UNSET,
) -> Response[
    Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | PreconditionFailed
    | Queue
    | ServerError
    | Unauthorized
]:
    """Rewrites the queue whole: reorders, edits and deletes in one write, never
    adds (`sendToQueue` does). With `If-Match`, only if the queue is still at
    that version (412 otherwise); without, the last write wins. A message no
    longer queued (steered or released meanwhile) answers 409.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        if_match (str | Unset):
        body (QueueReplace): The queue as its creator rewrites it, whole: the messages to keep, in
            their
            new order, each with its text. A queued message left out is deleted.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Conflict | Forbidden | InvalidRequest | NotFound | PreconditionFailed | Queue | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
        body=body,
        if_match=if_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: QueueReplace,
    if_match: str | Unset = UNSET,
) -> (
    Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | PreconditionFailed
    | Queue
    | ServerError
    | Unauthorized
    | None
):
    """Rewrites the queue whole: reorders, edits and deletes in one write, never
    adds (`sendToQueue` does). With `If-Match`, only if the queue is still at
    that version (412 otherwise); without, the last write wins. A message no
    longer queued (steered or released meanwhile) answers 409.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        if_match (str | Unset):
        body (QueueReplace): The queue as its creator rewrites it, whole: the messages to keep, in
            their
            new order, each with its text. A queued message left out is deleted.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Conflict | Forbidden | InvalidRequest | NotFound | PreconditionFailed | Queue | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            id=id,
            client=client,
            body=body,
            if_match=if_match,
        )
    ).parsed
