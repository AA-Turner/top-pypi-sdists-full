from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.chat_settings_document import ChatSettingsDocument
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    widget_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/chat/widgets/{widget_id}/settings-export".format(
            widget_id=quote(str(widget_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ChatSettingsDocument | Error | None:
    if response.status_code == 200:
        response_200 = ChatSettingsDocument.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ChatSettingsDocument | Error]:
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
) -> Response[ChatSettingsDocument | Error]:
    """Download this chat's portable settings as a file.

     Requires `livechat.view` or `livechat.manage`. The same set the copy moves, with the logo carried as
    its own bytes. Canonical — keys sorted, no ids, no timestamps — so an export, imported elsewhere and
    exported again, is byte-for-byte the same file. Served with `Content-Disposition: attachment`.

    Args:
        widget_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ChatSettingsDocument | Error]
    """

    kwargs = _get_kwargs(
        widget_id=widget_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    widget_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ChatSettingsDocument | Error | None:
    """Download this chat's portable settings as a file.

     Requires `livechat.view` or `livechat.manage`. The same set the copy moves, with the logo carried as
    its own bytes. Canonical — keys sorted, no ids, no timestamps — so an export, imported elsewhere and
    exported again, is byte-for-byte the same file. Served with `Content-Disposition: attachment`.

    Args:
        widget_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ChatSettingsDocument | Error
    """

    return sync_detailed(
        widget_id=widget_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    widget_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ChatSettingsDocument | Error]:
    """Download this chat's portable settings as a file.

     Requires `livechat.view` or `livechat.manage`. The same set the copy moves, with the logo carried as
    its own bytes. Canonical — keys sorted, no ids, no timestamps — so an export, imported elsewhere and
    exported again, is byte-for-byte the same file. Served with `Content-Disposition: attachment`.

    Args:
        widget_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ChatSettingsDocument | Error]
    """

    kwargs = _get_kwargs(
        widget_id=widget_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    widget_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ChatSettingsDocument | Error | None:
    """Download this chat's portable settings as a file.

     Requires `livechat.view` or `livechat.manage`. The same set the copy moves, with the logo carried as
    its own bytes. Canonical — keys sorted, no ids, no timestamps — so an export, imported elsewhere and
    exported again, is byte-for-byte the same file. Served with `Content-Disposition: attachment`.

    Args:
        widget_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ChatSettingsDocument | Error
    """

    return (
        await asyncio_detailed(
            widget_id=widget_id,
            client=client,
        )
    ).parsed
