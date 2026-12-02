from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.notification_phone_state import NotificationPhoneState
from ...models.revoke_notification_phone_channel import RevokeNotificationPhoneChannel
from ...types import UNSET, Response, Unset


def _get_kwargs(
    channel: RevokeNotificationPhoneChannel,
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/notification-phone/{channel}".format(
            channel=quote(str(channel), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | NotificationPhoneState | None:
    if response.status_code == 200:
        response_200 = NotificationPhoneState.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | NotificationPhoneState]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    channel: RevokeNotificationPhoneChannel,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | NotificationPhoneState]:
    """Stop alert texts on one channel.

     Removes my connection on this channel and records my consent as withdrawn (the consent record itself
    is kept, as proof of when it was given and withdrawn).

    Args:
        channel (RevokeNotificationPhoneChannel):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | NotificationPhoneState]
    """

    kwargs = _get_kwargs(
        channel=channel,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    channel: RevokeNotificationPhoneChannel,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | NotificationPhoneState | None:
    """Stop alert texts on one channel.

     Removes my connection on this channel and records my consent as withdrawn (the consent record itself
    is kept, as proof of when it was given and withdrawn).

    Args:
        channel (RevokeNotificationPhoneChannel):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | NotificationPhoneState
    """

    return sync_detailed(
        channel=channel,
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    channel: RevokeNotificationPhoneChannel,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | NotificationPhoneState]:
    """Stop alert texts on one channel.

     Removes my connection on this channel and records my consent as withdrawn (the consent record itself
    is kept, as proof of when it was given and withdrawn).

    Args:
        channel (RevokeNotificationPhoneChannel):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | NotificationPhoneState]
    """

    kwargs = _get_kwargs(
        channel=channel,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    channel: RevokeNotificationPhoneChannel,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | NotificationPhoneState | None:
    """Stop alert texts on one channel.

     Removes my connection on this channel and records my consent as withdrawn (the consent record itself
    is kept, as proof of when it was given and withdrawn).

    Args:
        channel (RevokeNotificationPhoneChannel):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | NotificationPhoneState
    """

    return (
        await asyncio_detailed(
            channel=channel,
            client=client,
            org_id=org_id,
        )
    ).parsed
