from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.chat_settings_document import ChatSettingsDocument
from ...models.chat_settings_transfer_result import ChatSettingsTransferResult
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    widget_id: UUID,
    *,
    body: ChatSettingsDocument,
    dry_run: bool | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    params["dry_run"] = dry_run

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/chat/widgets/{widget_id}/settings-import".format(
            widget_id=quote(str(widget_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ChatSettingsTransferResult | Error | None:
    if response.status_code == 200:
        response_200 = ChatSettingsTransferResult.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ChatSettingsTransferResult | Error]:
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
    body: ChatSettingsDocument,
    dry_run: bool | Unset = UNSET,
) -> Response[ChatSettingsTransferResult | Error]:
    """Apply a settings file to this chat.

     Requires `livechat.manage`. The file is validated in full — an unknown format, a newer version, a
    missing key, a malformed colour or opening hours, a duplicate saved reply or a logo that does not
    match its fingerprint answers `422` and changes nothing. With `dry_run=true` the diff is returned
    and nothing is written.

    Args:
        widget_id (UUID):
        dry_run (bool | Unset):
        body (ChatSettingsDocument):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ChatSettingsTransferResult | Error]
    """

    kwargs = _get_kwargs(
        widget_id=widget_id,
        body=body,
        dry_run=dry_run,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    widget_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ChatSettingsDocument,
    dry_run: bool | Unset = UNSET,
) -> ChatSettingsTransferResult | Error | None:
    """Apply a settings file to this chat.

     Requires `livechat.manage`. The file is validated in full — an unknown format, a newer version, a
    missing key, a malformed colour or opening hours, a duplicate saved reply or a logo that does not
    match its fingerprint answers `422` and changes nothing. With `dry_run=true` the diff is returned
    and nothing is written.

    Args:
        widget_id (UUID):
        dry_run (bool | Unset):
        body (ChatSettingsDocument):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ChatSettingsTransferResult | Error
    """

    return sync_detailed(
        widget_id=widget_id,
        client=client,
        body=body,
        dry_run=dry_run,
    ).parsed


async def asyncio_detailed(
    widget_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ChatSettingsDocument,
    dry_run: bool | Unset = UNSET,
) -> Response[ChatSettingsTransferResult | Error]:
    """Apply a settings file to this chat.

     Requires `livechat.manage`. The file is validated in full — an unknown format, a newer version, a
    missing key, a malformed colour or opening hours, a duplicate saved reply or a logo that does not
    match its fingerprint answers `422` and changes nothing. With `dry_run=true` the diff is returned
    and nothing is written.

    Args:
        widget_id (UUID):
        dry_run (bool | Unset):
        body (ChatSettingsDocument):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ChatSettingsTransferResult | Error]
    """

    kwargs = _get_kwargs(
        widget_id=widget_id,
        body=body,
        dry_run=dry_run,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    widget_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ChatSettingsDocument,
    dry_run: bool | Unset = UNSET,
) -> ChatSettingsTransferResult | Error | None:
    """Apply a settings file to this chat.

     Requires `livechat.manage`. The file is validated in full — an unknown format, a newer version, a
    missing key, a malformed colour or opening hours, a duplicate saved reply or a logo that does not
    match its fingerprint answers `422` and changes nothing. With `dry_run=true` the diff is returned
    and nothing is written.

    Args:
        widget_id (UUID):
        dry_run (bool | Unset):
        body (ChatSettingsDocument):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ChatSettingsTransferResult | Error
    """

    return (
        await asyncio_detailed(
            widget_id=widget_id,
            client=client,
            body=body,
            dry_run=dry_run,
        )
    ).parsed
