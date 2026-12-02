from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.live_stream_list import LiveStreamList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/streaming/streams",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | LiveStreamList | None:
    if response.status_code == 200:
        response_200 = LiveStreamList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | LiveStreamList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | LiveStreamList]:
    """The organisation's live streaming channels.

     Live channels on the **customer's own** streaming account (owner ruling 2026-08-28: Gcore is sold
    BYO only). Connect one at `/v1/connections/streaming_gcore` first.

    ⛔⛔ **The RTMP/SRT push URL is deliberately absent from this response and must never be added to
    it.** It is a credential, not an address: anyone holding that string can broadcast as the customer.
    The provider's own API treats it as a secret — it offers a "reset push token" call — and the driver
    strips it on every list read.

    `state` is `idle` (channel enabled, nothing arriving), `processing`, `ready` (bytes are arriving
    now) or `failed`. ⛔ *Enabled* and *live* are different questions: rendering an enabled-but-silent
    channel as live sends a customer to publish a player against a manifest with nothing behind it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LiveStreamList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | LiveStreamList | None:
    """The organisation's live streaming channels.

     Live channels on the **customer's own** streaming account (owner ruling 2026-08-28: Gcore is sold
    BYO only). Connect one at `/v1/connections/streaming_gcore` first.

    ⛔⛔ **The RTMP/SRT push URL is deliberately absent from this response and must never be added to
    it.** It is a credential, not an address: anyone holding that string can broadcast as the customer.
    The provider's own API treats it as a secret — it offers a "reset push token" call — and the driver
    strips it on every list read.

    `state` is `idle` (channel enabled, nothing arriving), `processing`, `ready` (bytes are arriving
    now) or `failed`. ⛔ *Enabled* and *live* are different questions: rendering an enabled-but-silent
    channel as live sends a customer to publish a player against a manifest with nothing behind it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LiveStreamList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | LiveStreamList]:
    """The organisation's live streaming channels.

     Live channels on the **customer's own** streaming account (owner ruling 2026-08-28: Gcore is sold
    BYO only). Connect one at `/v1/connections/streaming_gcore` first.

    ⛔⛔ **The RTMP/SRT push URL is deliberately absent from this response and must never be added to
    it.** It is a credential, not an address: anyone holding that string can broadcast as the customer.
    The provider's own API treats it as a secret — it offers a "reset push token" call — and the driver
    strips it on every list read.

    `state` is `idle` (channel enabled, nothing arriving), `processing`, `ready` (bytes are arriving
    now) or `failed`. ⛔ *Enabled* and *live* are different questions: rendering an enabled-but-silent
    channel as live sends a customer to publish a player against a manifest with nothing behind it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LiveStreamList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | LiveStreamList | None:
    """The organisation's live streaming channels.

     Live channels on the **customer's own** streaming account (owner ruling 2026-08-28: Gcore is sold
    BYO only). Connect one at `/v1/connections/streaming_gcore` first.

    ⛔⛔ **The RTMP/SRT push URL is deliberately absent from this response and must never be added to
    it.** It is a credential, not an address: anyone holding that string can broadcast as the customer.
    The provider's own API treats it as a secret — it offers a "reset push token" call — and the driver
    strips it on every list read.

    `state` is `idle` (channel enabled, nothing arriving), `processing`, `ready` (bytes are arriving
    now) or `failed`. ⛔ *Enabled* and *live* are different questions: rendering an enabled-but-silent
    channel as live sends a customer to publish a player against a manifest with nothing behind it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LiveStreamList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
