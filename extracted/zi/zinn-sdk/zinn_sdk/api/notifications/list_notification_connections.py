from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.list_notification_connections_response_200 import ListNotificationConnectionsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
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
        "method": "get",
        "url": "/v1/notification-connections",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ListNotificationConnectionsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListNotificationConnectionsResponse200.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ListNotificationConnectionsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[ListNotificationConnectionsResponse200]:
    """Connected destinations and the routing matrix.

     Every destination this organisation has connected - e-mail addresses, Slack channels, Telegram chats
    - with the full grid of which notification types go to each.

    The grid is returned COMPLETE rather than as the stored deviations. Only the cells a human switched
    OFF are persisted (absence means enabled), so a client that had to infer "everything not listed is
    on" would be re-implementing that default - and two implementations of one decision is how a
    customer ends up on a ladder nobody chose.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ListNotificationConnectionsResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> ListNotificationConnectionsResponse200 | None:
    """Connected destinations and the routing matrix.

     Every destination this organisation has connected - e-mail addresses, Slack channels, Telegram chats
    - with the full grid of which notification types go to each.

    The grid is returned COMPLETE rather than as the stored deviations. Only the cells a human switched
    OFF are persisted (absence means enabled), so a client that had to infer "everything not listed is
    on" would be re-implementing that default - and two implementations of one decision is how a
    customer ends up on a ladder nobody chose.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ListNotificationConnectionsResponse200
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[ListNotificationConnectionsResponse200]:
    """Connected destinations and the routing matrix.

     Every destination this organisation has connected - e-mail addresses, Slack channels, Telegram chats
    - with the full grid of which notification types go to each.

    The grid is returned COMPLETE rather than as the stored deviations. Only the cells a human switched
    OFF are persisted (absence means enabled), so a client that had to infer "everything not listed is
    on" would be re-implementing that default - and two implementations of one decision is how a
    customer ends up on a ladder nobody chose.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ListNotificationConnectionsResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> ListNotificationConnectionsResponse200 | None:
    """Connected destinations and the routing matrix.

     Every destination this organisation has connected - e-mail addresses, Slack channels, Telegram chats
    - with the full grid of which notification types go to each.

    The grid is returned COMPLETE rather than as the stored deviations. Only the cells a human switched
    OFF are persisted (absence means enabled), so a client that had to infer "everything not listed is
    on" would be re-implementing that default - and two implementations of one decision is how a
    customer ends up on a ladder nobody chose.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ListNotificationConnectionsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
