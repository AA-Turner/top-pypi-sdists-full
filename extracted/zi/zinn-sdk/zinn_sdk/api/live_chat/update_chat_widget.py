from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.chat_widget import ChatWidget
from ...models.chat_widget_update import ChatWidgetUpdate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    widget_id: UUID,
    *,
    body: ChatWidgetUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/chat/widgets/{widget_id}".format(
            widget_id=quote(str(widget_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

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
    body: ChatWidgetUpdate,
) -> Response[ChatWidget | Error]:
    """Change a chat's settings, or switch it on.

     Requires `livechat.manage`. Switching a widget on with no `allowedOrigins` is refused with `422`
    rather than accepted: the widget only answers pages on origins the customer listed, so an empty list
    would leave the chat live, looking configured, and invisible on every page with nothing saying why.

    Args:
        widget_id (UUID):
        body (ChatWidgetUpdate):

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
    body: ChatWidgetUpdate,
) -> ChatWidget | Error | None:
    """Change a chat's settings, or switch it on.

     Requires `livechat.manage`. Switching a widget on with no `allowedOrigins` is refused with `422`
    rather than accepted: the widget only answers pages on origins the customer listed, so an empty list
    would leave the chat live, looking configured, and invisible on every page with nothing saying why.

    Args:
        widget_id (UUID):
        body (ChatWidgetUpdate):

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
    body: ChatWidgetUpdate,
) -> Response[ChatWidget | Error]:
    """Change a chat's settings, or switch it on.

     Requires `livechat.manage`. Switching a widget on with no `allowedOrigins` is refused with `422`
    rather than accepted: the widget only answers pages on origins the customer listed, so an empty list
    would leave the chat live, looking configured, and invisible on every page with nothing saying why.

    Args:
        widget_id (UUID):
        body (ChatWidgetUpdate):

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
    body: ChatWidgetUpdate,
) -> ChatWidget | Error | None:
    """Change a chat's settings, or switch it on.

     Requires `livechat.manage`. Switching a widget on with no `allowedOrigins` is refused with `422`
    rather than accepted: the widget only answers pages on origins the customer listed, so an empty list
    would leave the chat live, looking configured, and invisible on every page with nothing saying why.

    Args:
        widget_id (UUID):
        body (ChatWidgetUpdate):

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
