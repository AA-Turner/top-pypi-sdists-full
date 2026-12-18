from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.public_chat_thread import PublicChatThread
from ...models.send_public_chat_attachment_body import SendPublicChatAttachmentBody
from ...types import Response


def _get_kwargs(
    public_key: str,
    conversation_id: UUID,
    *,
    body: SendPublicChatAttachmentBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/chat/{public_key}/conversations/{conversation_id}/attachments".format(
            public_key=quote(str(public_key), safe=""),
            conversation_id=quote(str(conversation_id), safe=""),
        ),
    }

    _kwargs["files"] = body.to_multipart()

    headers["Content-Type"] = "multipart/form-data; boundary=+++"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PublicChatThread | None:
    if response.status_code == 201:
        response_201 = PublicChatThread.from_dict(response.json())

        return response_201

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
    body: SendPublicChatAttachmentBody,
) -> Response[Error | PublicChatThread]:
    """The visitor sends one file.

     **Anonymous**, authorised by `X-Zinn-Chat-Token`, inside the visitor's send budget. Multipart field
    `file`, 10 MB at most, allow-listed types checked by their bytes. The file is scanned for malware on
    our platform at once: a clean file shows as `ready`, an infected one is refused (422) and its bytes
    deleted, and while the scanner cannot answer the file is `held` and never served.

    Args:
        public_key (str):
        conversation_id (UUID):
        body (SendPublicChatAttachmentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicChatThread]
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
    body: SendPublicChatAttachmentBody,
) -> Error | PublicChatThread | None:
    """The visitor sends one file.

     **Anonymous**, authorised by `X-Zinn-Chat-Token`, inside the visitor's send budget. Multipart field
    `file`, 10 MB at most, allow-listed types checked by their bytes. The file is scanned for malware on
    our platform at once: a clean file shows as `ready`, an infected one is refused (422) and its bytes
    deleted, and while the scanner cannot answer the file is `held` and never served.

    Args:
        public_key (str):
        conversation_id (UUID):
        body (SendPublicChatAttachmentBody):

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
        body=body,
    ).parsed


async def asyncio_detailed(
    public_key: str,
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SendPublicChatAttachmentBody,
) -> Response[Error | PublicChatThread]:
    """The visitor sends one file.

     **Anonymous**, authorised by `X-Zinn-Chat-Token`, inside the visitor's send budget. Multipart field
    `file`, 10 MB at most, allow-listed types checked by their bytes. The file is scanned for malware on
    our platform at once: a clean file shows as `ready`, an infected one is refused (422) and its bytes
    deleted, and while the scanner cannot answer the file is `held` and never served.

    Args:
        public_key (str):
        conversation_id (UUID):
        body (SendPublicChatAttachmentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicChatThread]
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
    body: SendPublicChatAttachmentBody,
) -> Error | PublicChatThread | None:
    """The visitor sends one file.

     **Anonymous**, authorised by `X-Zinn-Chat-Token`, inside the visitor's send budget. Multipart field
    `file`, 10 MB at most, allow-listed types checked by their bytes. The file is scanned for malware on
    our platform at once: a clean file shows as `ready`, an infected one is refused (422) and its bytes
    deleted, and while the scanner cannot answer the file is `held` and never served.

    Args:
        public_key (str):
        conversation_id (UUID):
        body (SendPublicChatAttachmentBody):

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
            body=body,
        )
    ).parsed
