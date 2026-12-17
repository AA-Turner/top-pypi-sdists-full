import datetime
from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_social_inbox_status import ListSocialInboxStatus
from ...models.social_inbox_page import SocialInboxPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    status: ListSocialInboxStatus | Unset = ListSocialInboxStatus.OPEN,
    connection_id: UUID | Unset = UNSET,
    before: datetime.datetime | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    json_connection_id: str | Unset = UNSET
    if not isinstance(connection_id, Unset):
        json_connection_id = str(connection_id)
    params["connection_id"] = json_connection_id

    json_before: str | Unset = UNSET
    if not isinstance(before, Unset):
        json_before = before.isoformat()
    params["before"] = json_before

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/social/inbox",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SocialInboxPage | None:
    if response.status_code == 200:
        response_200 = SocialInboxPage.from_dict(response.json())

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
) -> Response[Error | SocialInboxPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: ListSocialInboxStatus | Unset = ListSocialInboxStatus.OPEN,
    connection_id: UUID | Unset = UNSET,
    before: datetime.datetime | Unset = UNSET,
) -> Response[Error | SocialInboxPage]:
    """The Zinn® Social unified inbox (mentions, replies, quotes and direct messages received by the
    workspace's connected accounts), newest first, 50 at a time.

     Every connected account is listed in `sources` with `covered` (whether its network's inbox is read
    here: Mastodon and Bluesky) and when it was last read; a network that is not covered is said, never
    shown as an empty inbox. Accounts are read every 15 minutes. `allowed` is false on a plan without
    the inbox (items collected before stay listed).

    Args:
        status (ListSocialInboxStatus | Unset):  Default: ListSocialInboxStatus.OPEN.
        connection_id (UUID | Unset):
        before (datetime.datetime | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialInboxPage]
    """

    kwargs = _get_kwargs(
        status=status,
        connection_id=connection_id,
        before=before,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    status: ListSocialInboxStatus | Unset = ListSocialInboxStatus.OPEN,
    connection_id: UUID | Unset = UNSET,
    before: datetime.datetime | Unset = UNSET,
) -> Error | SocialInboxPage | None:
    """The Zinn® Social unified inbox (mentions, replies, quotes and direct messages received by the
    workspace's connected accounts), newest first, 50 at a time.

     Every connected account is listed in `sources` with `covered` (whether its network's inbox is read
    here: Mastodon and Bluesky) and when it was last read; a network that is not covered is said, never
    shown as an empty inbox. Accounts are read every 15 minutes. `allowed` is false on a plan without
    the inbox (items collected before stay listed).

    Args:
        status (ListSocialInboxStatus | Unset):  Default: ListSocialInboxStatus.OPEN.
        connection_id (UUID | Unset):
        before (datetime.datetime | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialInboxPage
    """

    return sync_detailed(
        client=client,
        status=status,
        connection_id=connection_id,
        before=before,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: ListSocialInboxStatus | Unset = ListSocialInboxStatus.OPEN,
    connection_id: UUID | Unset = UNSET,
    before: datetime.datetime | Unset = UNSET,
) -> Response[Error | SocialInboxPage]:
    """The Zinn® Social unified inbox (mentions, replies, quotes and direct messages received by the
    workspace's connected accounts), newest first, 50 at a time.

     Every connected account is listed in `sources` with `covered` (whether its network's inbox is read
    here: Mastodon and Bluesky) and when it was last read; a network that is not covered is said, never
    shown as an empty inbox. Accounts are read every 15 minutes. `allowed` is false on a plan without
    the inbox (items collected before stay listed).

    Args:
        status (ListSocialInboxStatus | Unset):  Default: ListSocialInboxStatus.OPEN.
        connection_id (UUID | Unset):
        before (datetime.datetime | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialInboxPage]
    """

    kwargs = _get_kwargs(
        status=status,
        connection_id=connection_id,
        before=before,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    status: ListSocialInboxStatus | Unset = ListSocialInboxStatus.OPEN,
    connection_id: UUID | Unset = UNSET,
    before: datetime.datetime | Unset = UNSET,
) -> Error | SocialInboxPage | None:
    """The Zinn® Social unified inbox (mentions, replies, quotes and direct messages received by the
    workspace's connected accounts), newest first, 50 at a time.

     Every connected account is listed in `sources` with `covered` (whether its network's inbox is read
    here: Mastodon and Bluesky) and when it was last read; a network that is not covered is said, never
    shown as an empty inbox. Accounts are read every 15 minutes. `allowed` is false on a plan without
    the inbox (items collected before stay listed).

    Args:
        status (ListSocialInboxStatus | Unset):  Default: ListSocialInboxStatus.OPEN.
        connection_id (UUID | Unset):
        before (datetime.datetime | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialInboxPage
    """

    return (
        await asyncio_detailed(
            client=client,
            status=status,
            connection_id=connection_id,
            before=before,
        )
    ).parsed
