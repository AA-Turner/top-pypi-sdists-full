from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_notification_connection_body import CreateNotificationConnectionBody
from ...models.error import Error
from ...models.notification_connection import NotificationConnection
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: CreateNotificationConnectionBody,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/notification-connections",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | NotificationConnection | None:
    if response.status_code == 201:
        response_201 = NotificationConnection.from_dict(response.json())

        return response_201

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | NotificationConnection]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateNotificationConnectionBody,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | NotificationConnection]:
    """Connect a destination.

     Adds a destination. Many of the same kind are supported and expected - two Telegram chats, three
    Slack channels, an accountant's e-mail that belongs to no platform user.

    A new connection is NOT usable until it has been verified: it must send a real test message first. A
    destination that has only been typed correctly has not been shown to work, and this whole surface
    exists because two channels sat configured and silent.

    A destination for the whole organisation needs `org.update`. A member without it can add a personal
    one. An API key belongs to nobody, so it cannot add a personal one.

    Args:
        org_id (UUID | Unset):
        body (CreateNotificationConnectionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | NotificationConnection]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: CreateNotificationConnectionBody,
    org_id: UUID | Unset = UNSET,
) -> Error | NotificationConnection | None:
    """Connect a destination.

     Adds a destination. Many of the same kind are supported and expected - two Telegram chats, three
    Slack channels, an accountant's e-mail that belongs to no platform user.

    A new connection is NOT usable until it has been verified: it must send a real test message first. A
    destination that has only been typed correctly has not been shown to work, and this whole surface
    exists because two channels sat configured and silent.

    A destination for the whole organisation needs `org.update`. A member without it can add a personal
    one. An API key belongs to nobody, so it cannot add a personal one.

    Args:
        org_id (UUID | Unset):
        body (CreateNotificationConnectionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | NotificationConnection
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateNotificationConnectionBody,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | NotificationConnection]:
    """Connect a destination.

     Adds a destination. Many of the same kind are supported and expected - two Telegram chats, three
    Slack channels, an accountant's e-mail that belongs to no platform user.

    A new connection is NOT usable until it has been verified: it must send a real test message first. A
    destination that has only been typed correctly has not been shown to work, and this whole surface
    exists because two channels sat configured and silent.

    A destination for the whole organisation needs `org.update`. A member without it can add a personal
    one. An API key belongs to nobody, so it cannot add a personal one.

    Args:
        org_id (UUID | Unset):
        body (CreateNotificationConnectionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | NotificationConnection]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: CreateNotificationConnectionBody,
    org_id: UUID | Unset = UNSET,
) -> Error | NotificationConnection | None:
    """Connect a destination.

     Adds a destination. Many of the same kind are supported and expected - two Telegram chats, three
    Slack channels, an accountant's e-mail that belongs to no platform user.

    A new connection is NOT usable until it has been verified: it must send a real test message first. A
    destination that has only been typed correctly has not been shown to work, and this whole surface
    exists because two channels sat configured and silent.

    A destination for the whole organisation needs `org.update`. A member without it can add a personal
    one. An API key belongs to nobody, so it cannot add a personal one.

    Args:
        org_id (UUID | Unset):
        body (CreateNotificationConnectionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | NotificationConnection
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
