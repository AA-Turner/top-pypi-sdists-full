from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.chat_settings_copy_request import ChatSettingsCopyRequest
from ...models.chat_settings_copy_response import ChatSettingsCopyResponse
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    widget_id: UUID,
    *,
    body: ChatSettingsCopyRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/chat/widgets/{widget_id}/copy-settings".format(
            widget_id=quote(str(widget_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ChatSettingsCopyResponse | Error | None:
    if response.status_code == 200:
        response_200 = ChatSettingsCopyResponse.from_dict(response.json())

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
) -> Response[ChatSettingsCopyResponse | Error]:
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
    body: ChatSettingsCopyRequest,
) -> Response[ChatSettingsCopyResponse | Error]:
    """Copy this chat's branding and settings onto other sites' chats.

     Requires `livechat.view` or `livechat.manage` on this chat and `livechat.manage` on every target.
    Copies the colour, position, team name, greeting, logo, opening hours, the "hide Zinn® Chat
    branding" choice and this chat's own saved replies (a mirror: replies the target has and this chat
    does not are removed). Never copies the public key, the allowed web addresses, the on/off switch,
    the name, the missed-chat email address, the AI switch, the tier or any conversation.

    A site with no chat gets one, created switched off with no web addresses. With `dry_run` the full
    diff is returned and nothing is written. At most 100 targets per request — a page, not a limit on
    the work: send the rest in the next request. A target outside the organisations you manage answers
    `404`, and nothing is changed.

    Args:
        widget_id (UUID):
        body (ChatSettingsCopyRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ChatSettingsCopyResponse | Error]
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
    body: ChatSettingsCopyRequest,
) -> ChatSettingsCopyResponse | Error | None:
    """Copy this chat's branding and settings onto other sites' chats.

     Requires `livechat.view` or `livechat.manage` on this chat and `livechat.manage` on every target.
    Copies the colour, position, team name, greeting, logo, opening hours, the "hide Zinn® Chat
    branding" choice and this chat's own saved replies (a mirror: replies the target has and this chat
    does not are removed). Never copies the public key, the allowed web addresses, the on/off switch,
    the name, the missed-chat email address, the AI switch, the tier or any conversation.

    A site with no chat gets one, created switched off with no web addresses. With `dry_run` the full
    diff is returned and nothing is written. At most 100 targets per request — a page, not a limit on
    the work: send the rest in the next request. A target outside the organisations you manage answers
    `404`, and nothing is changed.

    Args:
        widget_id (UUID):
        body (ChatSettingsCopyRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ChatSettingsCopyResponse | Error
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
    body: ChatSettingsCopyRequest,
) -> Response[ChatSettingsCopyResponse | Error]:
    """Copy this chat's branding and settings onto other sites' chats.

     Requires `livechat.view` or `livechat.manage` on this chat and `livechat.manage` on every target.
    Copies the colour, position, team name, greeting, logo, opening hours, the "hide Zinn® Chat
    branding" choice and this chat's own saved replies (a mirror: replies the target has and this chat
    does not are removed). Never copies the public key, the allowed web addresses, the on/off switch,
    the name, the missed-chat email address, the AI switch, the tier or any conversation.

    A site with no chat gets one, created switched off with no web addresses. With `dry_run` the full
    diff is returned and nothing is written. At most 100 targets per request — a page, not a limit on
    the work: send the rest in the next request. A target outside the organisations you manage answers
    `404`, and nothing is changed.

    Args:
        widget_id (UUID):
        body (ChatSettingsCopyRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ChatSettingsCopyResponse | Error]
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
    body: ChatSettingsCopyRequest,
) -> ChatSettingsCopyResponse | Error | None:
    """Copy this chat's branding and settings onto other sites' chats.

     Requires `livechat.view` or `livechat.manage` on this chat and `livechat.manage` on every target.
    Copies the colour, position, team name, greeting, logo, opening hours, the "hide Zinn® Chat
    branding" choice and this chat's own saved replies (a mirror: replies the target has and this chat
    does not are removed). Never copies the public key, the allowed web addresses, the on/off switch,
    the name, the missed-chat email address, the AI switch, the tier or any conversation.

    A site with no chat gets one, created switched off with no web addresses. With `dry_run` the full
    diff is returned and nothing is written. At most 100 targets per request — a page, not a limit on
    the work: send the rest in the next request. A target outside the organisations you manage answers
    `404`, and nothing is changed.

    Args:
        widget_id (UUID):
        body (ChatSettingsCopyRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ChatSettingsCopyResponse | Error
    """

    return (
        await asyncio_detailed(
            widget_id=widget_id,
            client=client,
            body=body,
        )
    ).parsed
