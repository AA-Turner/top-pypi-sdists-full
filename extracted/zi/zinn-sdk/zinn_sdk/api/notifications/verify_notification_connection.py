from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.verify_notification_connection_response_200 import VerifyNotificationConnectionResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    connection_id: UUID,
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
        "method": "post",
        "url": "/v1/notification-connections/{connection_id}/verify".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | VerifyNotificationConnectionResponse200 | None:
    if response.status_code == 200:
        response_200 = VerifyNotificationConnectionResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | VerifyNotificationConnectionResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | VerifyNotificationConnectionResponse200]:
    """Send a real test message to a destination.

     Sends an actual message and records what happened. It does not check that the destination looks
    plausible; nothing may be routed to a connection until this has succeeded. Testing a destination of
    the whole organisation needs `org.update`.

    Args:
        connection_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VerifyNotificationConnectionResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | VerifyNotificationConnectionResponse200 | None:
    """Send a real test message to a destination.

     Sends an actual message and records what happened. It does not check that the destination looks
    plausible; nothing may be routed to a connection until this has succeeded. Testing a destination of
    the whole organisation needs `org.update`.

    Args:
        connection_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VerifyNotificationConnectionResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | VerifyNotificationConnectionResponse200]:
    """Send a real test message to a destination.

     Sends an actual message and records what happened. It does not check that the destination looks
    plausible; nothing may be routed to a connection until this has succeeded. Testing a destination of
    the whole organisation needs `org.update`.

    Args:
        connection_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VerifyNotificationConnectionResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | VerifyNotificationConnectionResponse200 | None:
    """Send a real test message to a destination.

     Sends an actual message and records what happened. It does not check that the destination looks
    plausible; nothing may be routed to a connection until this has succeeded. Testing a destination of
    the whole organisation needs `org.update`.

    Args:
        connection_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VerifyNotificationConnectionResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            org_id=org_id,
        )
    ).parsed
