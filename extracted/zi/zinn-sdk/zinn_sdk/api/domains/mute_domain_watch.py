from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.domain_watch import DomainWatch
from ...models.domain_watch_mute import DomainWatchMute
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    watch_id: UUID,
    *,
    body: DomainWatchMute,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/domain-watches/{watch_id}/mute".format(
            watch_id=quote(str(watch_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> DomainWatch | Error | None:
    if response.status_code == 200:
        response_200 = DomainWatch.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[DomainWatch | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    watch_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DomainWatchMute,
) -> Response[DomainWatch | Error]:
    """Silence a watched domain's alerts without removing it.

     ⚖️ Owner 2026-08-30: *"can be removed at anytime or silenced at least."*

    ⛔ A muted watch is **still checked** and its history still recorded — only its notifications are
    suppressed. Skipping the read would leave a hole, so un-muting would produce a burst of "changes"
    that are simply everything that happened while nobody was listening.

    Send `until: null` to un-mute.

    Args:
        watch_id (UUID):
        body (DomainWatchMute):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainWatch | Error]
    """

    kwargs = _get_kwargs(
        watch_id=watch_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    watch_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DomainWatchMute,
) -> DomainWatch | Error | None:
    """Silence a watched domain's alerts without removing it.

     ⚖️ Owner 2026-08-30: *"can be removed at anytime or silenced at least."*

    ⛔ A muted watch is **still checked** and its history still recorded — only its notifications are
    suppressed. Skipping the read would leave a hole, so un-muting would produce a burst of "changes"
    that are simply everything that happened while nobody was listening.

    Send `until: null` to un-mute.

    Args:
        watch_id (UUID):
        body (DomainWatchMute):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainWatch | Error
    """

    return sync_detailed(
        watch_id=watch_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    watch_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DomainWatchMute,
) -> Response[DomainWatch | Error]:
    """Silence a watched domain's alerts without removing it.

     ⚖️ Owner 2026-08-30: *"can be removed at anytime or silenced at least."*

    ⛔ A muted watch is **still checked** and its history still recorded — only its notifications are
    suppressed. Skipping the read would leave a hole, so un-muting would produce a burst of "changes"
    that are simply everything that happened while nobody was listening.

    Send `until: null` to un-mute.

    Args:
        watch_id (UUID):
        body (DomainWatchMute):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainWatch | Error]
    """

    kwargs = _get_kwargs(
        watch_id=watch_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    watch_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DomainWatchMute,
) -> DomainWatch | Error | None:
    """Silence a watched domain's alerts without removing it.

     ⚖️ Owner 2026-08-30: *"can be removed at anytime or silenced at least."*

    ⛔ A muted watch is **still checked** and its history still recorded — only its notifications are
    suppressed. Skipping the read would leave a hole, so un-muting would produce a burst of "changes"
    that are simply everything that happened while nobody was listening.

    Send `until: null` to un-mute.

    Args:
        watch_id (UUID):
        body (DomainWatchMute):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainWatch | Error
    """

    return (
        await asyncio_detailed(
            watch_id=watch_id,
            client=client,
            body=body,
        )
    ).parsed
