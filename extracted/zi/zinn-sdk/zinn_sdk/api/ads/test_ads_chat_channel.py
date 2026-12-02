from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.test_ads_chat_channel_body import TestAdsChatChannelBody
from ...models.test_ads_chat_channel_response_200 import TestAdsChatChannelResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    channel_id: UUID,
    *,
    body: TestAdsChatChannelBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/chat-channels/{channel_id}/test".format(
            channel_id=quote(str(channel_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TestAdsChatChannelResponse200 | None:
    if response.status_code == 200:
        response_200 = TestAdsChatChannelResponse200.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | TestAdsChatChannelResponse200]:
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
    body: TestAdsChatChannelBody | Unset = UNSET,
) -> Response[Error | TestAdsChatChannelResponse200]:
    """Post a test message to the channel now.

     Gated on `ads.manage`; audit action `ads.chat_channel_test`. One real post (interactive, never
    queued). A failure is a class, never the vendor's text: `channel_gone` (the webhook was removed or
    is not allowed — reconnect it), `channel_unreachable` (Slack or Teams could not be reached — try
    again), `bad_url`, `our_fault`.

    Args:
        channel_id (UUID):
        body (TestAdsChatChannelBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TestAdsChatChannelResponse200]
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
    body: TestAdsChatChannelBody | Unset = UNSET,
) -> Error | TestAdsChatChannelResponse200 | None:
    """Post a test message to the channel now.

     Gated on `ads.manage`; audit action `ads.chat_channel_test`. One real post (interactive, never
    queued). A failure is a class, never the vendor's text: `channel_gone` (the webhook was removed or
    is not allowed — reconnect it), `channel_unreachable` (Slack or Teams could not be reached — try
    again), `bad_url`, `our_fault`.

    Args:
        channel_id (UUID):
        body (TestAdsChatChannelBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TestAdsChatChannelResponse200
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
    body: TestAdsChatChannelBody | Unset = UNSET,
) -> Response[Error | TestAdsChatChannelResponse200]:
    """Post a test message to the channel now.

     Gated on `ads.manage`; audit action `ads.chat_channel_test`. One real post (interactive, never
    queued). A failure is a class, never the vendor's text: `channel_gone` (the webhook was removed or
    is not allowed — reconnect it), `channel_unreachable` (Slack or Teams could not be reached — try
    again), `bad_url`, `our_fault`.

    Args:
        channel_id (UUID):
        body (TestAdsChatChannelBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TestAdsChatChannelResponse200]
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
    body: TestAdsChatChannelBody | Unset = UNSET,
) -> Error | TestAdsChatChannelResponse200 | None:
    """Post a test message to the channel now.

     Gated on `ads.manage`; audit action `ads.chat_channel_test`. One real post (interactive, never
    queued). A failure is a class, never the vendor's text: `channel_gone` (the webhook was removed or
    is not allowed — reconnect it), `channel_unreachable` (Slack or Teams could not be reached — try
    again), `bad_url`, `our_fault`.

    Args:
        channel_id (UUID):
        body (TestAdsChatChannelBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TestAdsChatChannelResponse200
    """

    return (
        await asyncio_detailed(
            channel_id=channel_id,
            client=client,
            body=body,
        )
    ).parsed
