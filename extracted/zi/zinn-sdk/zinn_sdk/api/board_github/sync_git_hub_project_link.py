from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.git_hub_project_sync_result import GitHubProjectSyncResult
from ...types import Response


def _get_kwargs(
    link_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/board-github/links/{link_id}/sync".format(
            link_id=quote(str(link_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GitHubProjectSyncResult | None:
    if response.status_code == 200:
        response_200 = GitHubProjectSyncResult.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GitHubProjectSyncResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    link_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GitHubProjectSyncResult]:
    """Refresh one connection from GitHub now.

     The Temporal sweep does this every five minutes and the webhook does it in seconds; this is the
    button for somebody who does not want to wait.

    Both cursors come back. `last_attempted_at` moves for every attempt and `last_synced_at` only on
    success — so *"last synced 4 minutes ago"* beside *"last attempted 10 seconds ago"* is how a
    customer sees that we are trying and GitHub is refusing. One timestamp cannot say that.

    Args:
        link_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubProjectSyncResult]
    """

    kwargs = _get_kwargs(
        link_id=link_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    link_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GitHubProjectSyncResult | None:
    """Refresh one connection from GitHub now.

     The Temporal sweep does this every five minutes and the webhook does it in seconds; this is the
    button for somebody who does not want to wait.

    Both cursors come back. `last_attempted_at` moves for every attempt and `last_synced_at` only on
    success — so *"last synced 4 minutes ago"* beside *"last attempted 10 seconds ago"* is how a
    customer sees that we are trying and GitHub is refusing. One timestamp cannot say that.

    Args:
        link_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubProjectSyncResult
    """

    return sync_detailed(
        link_id=link_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    link_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GitHubProjectSyncResult]:
    """Refresh one connection from GitHub now.

     The Temporal sweep does this every five minutes and the webhook does it in seconds; this is the
    button for somebody who does not want to wait.

    Both cursors come back. `last_attempted_at` moves for every attempt and `last_synced_at` only on
    success — so *"last synced 4 minutes ago"* beside *"last attempted 10 seconds ago"* is how a
    customer sees that we are trying and GitHub is refusing. One timestamp cannot say that.

    Args:
        link_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubProjectSyncResult]
    """

    kwargs = _get_kwargs(
        link_id=link_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    link_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GitHubProjectSyncResult | None:
    """Refresh one connection from GitHub now.

     The Temporal sweep does this every five minutes and the webhook does it in seconds; this is the
    button for somebody who does not want to wait.

    Both cursors come back. `last_attempted_at` moves for every attempt and `last_synced_at` only on
    success — so *"last synced 4 minutes ago"* beside *"last attempted 10 seconds ago"* is how a
    customer sees that we are trying and GitHub is refusing. One timestamp cannot say that.

    Args:
        link_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubProjectSyncResult
    """

    return (
        await asyncio_detailed(
            link_id=link_id,
            client=client,
        )
    ).parsed
