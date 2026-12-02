from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.stored_video_list import StoredVideoList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/streaming/videos",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StoredVideoList | None:
    if response.status_code == 200:
        response_200 = StoredVideoList.from_dict(response.json())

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
) -> Response[Error | StoredVideoList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | StoredVideoList]:
    """The organisation's stored, transcoded video.

     Video assets on the customer's own streaming account.

    ⛔ `duration_seconds` is `null`, never `0`, while the provider has not finished measuring it. A UI
    that renders a missing duration as `0:00` tells the customer their upload is broken when it is
    merely still transcoding.

    `state` is `ready` once at least one quality is playable.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StoredVideoList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | StoredVideoList | None:
    """The organisation's stored, transcoded video.

     Video assets on the customer's own streaming account.

    ⛔ `duration_seconds` is `null`, never `0`, while the provider has not finished measuring it. A UI
    that renders a missing duration as `0:00` tells the customer their upload is broken when it is
    merely still transcoding.

    `state` is `ready` once at least one quality is playable.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StoredVideoList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | StoredVideoList]:
    """The organisation's stored, transcoded video.

     Video assets on the customer's own streaming account.

    ⛔ `duration_seconds` is `null`, never `0`, while the provider has not finished measuring it. A UI
    that renders a missing duration as `0:00` tells the customer their upload is broken when it is
    merely still transcoding.

    `state` is `ready` once at least one quality is playable.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StoredVideoList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | StoredVideoList | None:
    """The organisation's stored, transcoded video.

     Video assets on the customer's own streaming account.

    ⛔ `duration_seconds` is `null`, never `0`, while the provider has not finished measuring it. A UI
    that renders a missing duration as `0:00` tells the customer their upload is broken when it is
    merely still transcoding.

    `state` is `ready` once at least one quality is playable.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StoredVideoList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
