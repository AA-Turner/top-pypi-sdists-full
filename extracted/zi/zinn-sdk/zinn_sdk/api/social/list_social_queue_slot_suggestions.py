from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.social_queue_slot_suggestions import SocialQueueSlotSuggestions
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    connection_id: UUID,
    timezone: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_connection_id = str(connection_id)
    params["connection_id"] = json_connection_id

    params["timezone"] = timezone

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/social/queue-slots/suggestions",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SocialQueueSlotSuggestions | None:
    if response.status_code == 200:
        response_200 = SocialQueueSlotSuggestions.from_dict(response.json())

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
) -> Response[Error | SocialQueueSlotSuggestions]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    connection_id: UUID,
    timezone: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SocialQueueSlotSuggestions]:
    """Suggested best times to post on one channel, as weekly slots to add.

     Weekly slots in the caller's time zone, by day then time. While the channel has no
    engagement history of its own, every suggestion is the network's default
    (`source = network_default`, row 4). A slot the channel already has is
    marked `already_added`. Nothing is created: the dashboard adds the ones the customer
    picks with createSocialQueueSlot.

    Args:
        connection_id (UUID):
        timezone (str | Unset):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialQueueSlotSuggestions]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        timezone=timezone,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    connection_id: UUID,
    timezone: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | SocialQueueSlotSuggestions | None:
    """Suggested best times to post on one channel, as weekly slots to add.

     Weekly slots in the caller's time zone, by day then time. While the channel has no
    engagement history of its own, every suggestion is the network's default
    (`source = network_default`, row 4). A slot the channel already has is
    marked `already_added`. Nothing is created: the dashboard adds the ones the customer
    picks with createSocialQueueSlot.

    Args:
        connection_id (UUID):
        timezone (str | Unset):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialQueueSlotSuggestions
    """

    return sync_detailed(
        client=client,
        connection_id=connection_id,
        timezone=timezone,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    connection_id: UUID,
    timezone: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SocialQueueSlotSuggestions]:
    """Suggested best times to post on one channel, as weekly slots to add.

     Weekly slots in the caller's time zone, by day then time. While the channel has no
    engagement history of its own, every suggestion is the network's default
    (`source = network_default`, row 4). A slot the channel already has is
    marked `already_added`. Nothing is created: the dashboard adds the ones the customer
    picks with createSocialQueueSlot.

    Args:
        connection_id (UUID):
        timezone (str | Unset):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialQueueSlotSuggestions]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        timezone=timezone,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    connection_id: UUID,
    timezone: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | SocialQueueSlotSuggestions | None:
    """Suggested best times to post on one channel, as weekly slots to add.

     Weekly slots in the caller's time zone, by day then time. While the channel has no
    engagement history of its own, every suggestion is the network's default
    (`source = network_default`, row 4). A slot the channel already has is
    marked `already_added`. Nothing is created: the dashboard adds the ones the customer
    picks with createSocialQueueSlot.

    Args:
        connection_id (UUID):
        timezone (str | Unset):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialQueueSlotSuggestions
    """

    return (
        await asyncio_detailed(
            client=client,
            connection_id=connection_id,
            timezone=timezone,
            org_id=org_id,
        )
    ).parsed
