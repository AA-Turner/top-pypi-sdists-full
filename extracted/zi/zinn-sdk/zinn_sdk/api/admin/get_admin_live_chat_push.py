from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_admin_live_chat_push_response_200 import GetAdminLiveChatPushResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/live-chat/push",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetAdminLiveChatPushResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAdminLiveChatPushResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetAdminLiveChatPushResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetAdminLiveChatPushResponse200]:
    """The VAPID public key and how many of my devices get chat notifications.

     Staff only (`tickets.view`). The V2 staff phone app is the admin live-chat screen installed as an
    app with Web Push (the V1 equivalent is an Android app with FCM): a new chat waiting for a person,
    and every visitor reply in it, is pushed to each subscribed device. `public_key` is `null` when
    pushes are not configured.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdminLiveChatPushResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetAdminLiveChatPushResponse200 | None:
    """The VAPID public key and how many of my devices get chat notifications.

     Staff only (`tickets.view`). The V2 staff phone app is the admin live-chat screen installed as an
    app with Web Push (the V1 equivalent is an Android app with FCM): a new chat waiting for a person,
    and every visitor reply in it, is pushed to each subscribed device. `public_key` is `null` when
    pushes are not configured.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdminLiveChatPushResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetAdminLiveChatPushResponse200]:
    """The VAPID public key and how many of my devices get chat notifications.

     Staff only (`tickets.view`). The V2 staff phone app is the admin live-chat screen installed as an
    app with Web Push (the V1 equivalent is an Android app with FCM): a new chat waiting for a person,
    and every visitor reply in it, is pushed to each subscribed device. `public_key` is `null` when
    pushes are not configured.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdminLiveChatPushResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetAdminLiveChatPushResponse200 | None:
    """The VAPID public key and how many of my devices get chat notifications.

     Staff only (`tickets.view`). The V2 staff phone app is the admin live-chat screen installed as an
    app with Web Push (the V1 equivalent is an Android app with FCM): a new chat waiting for a person,
    and every visitor reply in it, is pushed to each subscribed device. `public_key` is `null` when
    pushes are not configured.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdminLiveChatPushResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
