from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.update_ads_chat_channel_body import UpdateAdsChatChannelBody
from ...models.update_ads_chat_channel_response_200 import UpdateAdsChatChannelResponse200
from ...types import Response


def _get_kwargs(
    channel_id: UUID,
    *,
    body: UpdateAdsChatChannelBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/ads/chat-channels/{channel_id}".format(
            channel_id=quote(str(channel_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UpdateAdsChatChannelResponse200 | None:
    if response.status_code == 200:
        response_200 = UpdateAdsChatChannelResponse200.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | UpdateAdsChatChannelResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    channel_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateAdsChatChannelBody,
) -> Response[Error | UpdateAdsChatChannelResponse200]:
    """Rename a chat channel, choose its alerts, switch it on or off, or replace its URL.

     Gated on `ads.manage`; audit action `ads.chat_channel_update`.

    Args:
        channel_id (UUID):
        body (UpdateAdsChatChannelBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateAdsChatChannelResponse200]
    """

    kwargs = _get_kwargs(
        channel_id=channel_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    channel_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateAdsChatChannelBody,
) -> Error | UpdateAdsChatChannelResponse200 | None:
    """Rename a chat channel, choose its alerts, switch it on or off, or replace its URL.

     Gated on `ads.manage`; audit action `ads.chat_channel_update`.

    Args:
        channel_id (UUID):
        body (UpdateAdsChatChannelBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateAdsChatChannelResponse200
    """

    return sync_detailed(
        channel_id=channel_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    channel_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateAdsChatChannelBody,
) -> Response[Error | UpdateAdsChatChannelResponse200]:
    """Rename a chat channel, choose its alerts, switch it on or off, or replace its URL.

     Gated on `ads.manage`; audit action `ads.chat_channel_update`.

    Args:
        channel_id (UUID):
        body (UpdateAdsChatChannelBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateAdsChatChannelResponse200]
    """

    kwargs = _get_kwargs(
        channel_id=channel_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    channel_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateAdsChatChannelBody,
) -> Error | UpdateAdsChatChannelResponse200 | None:
    """Rename a chat channel, choose its alerts, switch it on or off, or replace its URL.

     Gated on `ads.manage`; audit action `ads.chat_channel_update`.

    Args:
        channel_id (UUID):
        body (UpdateAdsChatChannelBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateAdsChatChannelResponse200
    """

    return (
        await asyncio_detailed(
            channel_id=channel_id,
            client=client,
            body=body,
        )
    ).parsed
