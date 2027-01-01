from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.attachment_content import AttachmentContent
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.not_found import NotFound
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response


def _get_kwargs(
    id: str,
    attachment_id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/conversations/{id}/attachments/{attachment_id}".format(
            id=quote(str(id), safe=""),
            attachment_id=quote(str(attachment_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> AttachmentContent | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    if response.status_code == 200:
        response_200 = AttachmentContent.from_dict(response.json())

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
    AttachmentContent | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    id: str,
    attachment_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[
    AttachmentContent | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
]:
    """One file a person sent in the conversation, with its bytes: the
    conversation's creator's alone. `attachmentId` is the file's `id` in
    `listAttachments` and in its message's `files`. It is kept as sent, for as
    long as its conversation.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        attachment_id (str): A file's ID: `fil_` and a UUIDv7, its folder in the conversation's
            sandbox, `/mnt/attachments/<id>/<name>`, which the agent can only read.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AttachmentContent | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
        attachment_id=attachment_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    id: str,
    attachment_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> AttachmentContent | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    """One file a person sent in the conversation, with its bytes: the
    conversation's creator's alone. `attachmentId` is the file's `id` in
    `listAttachments` and in its message's `files`. It is kept as sent, for as
    long as its conversation.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        attachment_id (str): A file's ID: `fil_` and a UUIDv7, its folder in the conversation's
            sandbox, `/mnt/attachments/<id>/<name>`, which the agent can only read.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AttachmentContent | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
    """

    return sync_detailed(
        id=id,
        attachment_id=attachment_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    id: str,
    attachment_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[
    AttachmentContent | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
]:
    """One file a person sent in the conversation, with its bytes: the
    conversation's creator's alone. `attachmentId` is the file's `id` in
    `listAttachments` and in its message's `files`. It is kept as sent, for as
    long as its conversation.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        attachment_id (str): A file's ID: `fil_` and a UUIDv7, its folder in the conversation's
            sandbox, `/mnt/attachments/<id>/<name>`, which the agent can only read.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AttachmentContent | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
        attachment_id=attachment_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    id: str,
    attachment_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> AttachmentContent | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    """One file a person sent in the conversation, with its bytes: the
    conversation's creator's alone. `attachmentId` is the file's `id` in
    `listAttachments` and in its message's `files`. It is kept as sent, for as
    long as its conversation.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        attachment_id (str): A file's ID: `fil_` and a UUIDv7, its folder in the conversation's
            sandbox, `/mnt/attachments/<id>/<name>`, which the agent can only read.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AttachmentContent | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            id=id,
            attachment_id=attachment_id,
            client=client,
        )
    ).parsed
