from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.chat_widget import ChatWidget
from ...models.error import Error
from ...models.upload_chat_widget_logo_body import UploadChatWidgetLogoBody
from ...types import Response


def _get_kwargs(
    widget_id: UUID,
    *,
    body: UploadChatWidgetLogoBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/chat/widgets/{widget_id}/logo".format(
            widget_id=quote(str(widget_id), safe=""),
        ),
    }

    _kwargs["files"] = body.to_multipart()

    headers["Content-Type"] = "multipart/form-data; boundary=+++"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ChatWidget | Error | None:
    if response.status_code == 200:
        response_200 = ChatWidget.from_dict(response.json())

        return response_200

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[ChatWidget | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    widget_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadChatWidgetLogoBody,
) -> Response[ChatWidget | Error]:
    """Upload the logo shown in this chat window's header.

     Requires `livechat.manage`. PNG, JPEG, WebP or GIF, up to 256 KB and 4000 px a side; SVG is refused
    because it can carry scripts. Stored on any tier and shown to visitors only when the chat is on
    Premium, the same gate as hiding the Zinn® Chat mark.

    Args:
        widget_id (UUID):
        body (UploadChatWidgetLogoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ChatWidget | Error]
    """

    kwargs = _get_kwargs(
        widget_id=widget_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    widget_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadChatWidgetLogoBody,
) -> ChatWidget | Error | None:
    """Upload the logo shown in this chat window's header.

     Requires `livechat.manage`. PNG, JPEG, WebP or GIF, up to 256 KB and 4000 px a side; SVG is refused
    because it can carry scripts. Stored on any tier and shown to visitors only when the chat is on
    Premium, the same gate as hiding the Zinn® Chat mark.

    Args:
        widget_id (UUID):
        body (UploadChatWidgetLogoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ChatWidget | Error
    """

    return sync_detailed(
        widget_id=widget_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    widget_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadChatWidgetLogoBody,
) -> Response[ChatWidget | Error]:
    """Upload the logo shown in this chat window's header.

     Requires `livechat.manage`. PNG, JPEG, WebP or GIF, up to 256 KB and 4000 px a side; SVG is refused
    because it can carry scripts. Stored on any tier and shown to visitors only when the chat is on
    Premium, the same gate as hiding the Zinn® Chat mark.

    Args:
        widget_id (UUID):
        body (UploadChatWidgetLogoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ChatWidget | Error]
    """

    kwargs = _get_kwargs(
        widget_id=widget_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    widget_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadChatWidgetLogoBody,
) -> ChatWidget | Error | None:
    """Upload the logo shown in this chat window's header.

     Requires `livechat.manage`. PNG, JPEG, WebP or GIF, up to 256 KB and 4000 px a side; SVG is refused
    because it can carry scripts. Stored on any tier and shown to visitors only when the chat is on
    Premium, the same gate as hiding the Zinn® Chat mark.

    Args:
        widget_id (UUID):
        body (UploadChatWidgetLogoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ChatWidget | Error
    """

    return (
        await asyncio_detailed(
            widget_id=widget_id,
            client=client,
            body=body,
        )
    ).parsed
