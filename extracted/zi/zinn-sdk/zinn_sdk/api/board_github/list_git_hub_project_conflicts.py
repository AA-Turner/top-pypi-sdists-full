from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.git_hub_project_conflict_page import GitHubProjectConflictPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    link_id: UUID,
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/board-github/links/{link_id}/conflicts".format(
            link_id=quote(str(link_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GitHubProjectConflictPage | None:
    if response.status_code == 200:
        response_200 = GitHubProjectConflictPage.from_dict(response.json())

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
) -> Response[Error | GitHubProjectConflictPage]:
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
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | GitHubProjectConflictPage]:
    """Every field whose value was overwritten by the sync.

     Conflicts resolve **last-writer-wins with no banner** (owner ruling, 2026-09-03), so nothing
    interrupts anyone. This endpoint is where somebody who asks *"what happened to my change"* gets both
    values and both timestamps. A resolution rule that kept no record of what it discarded would be data
    loss with a policy attached.

    Args:
        link_id (UUID):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubProjectConflictPage]
    """

    kwargs = _get_kwargs(
        link_id=link_id,
        cursor=cursor,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    link_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | GitHubProjectConflictPage | None:
    """Every field whose value was overwritten by the sync.

     Conflicts resolve **last-writer-wins with no banner** (owner ruling, 2026-09-03), so nothing
    interrupts anyone. This endpoint is where somebody who asks *"what happened to my change"* gets both
    values and both timestamps. A resolution rule that kept no record of what it discarded would be data
    loss with a policy attached.

    Args:
        link_id (UUID):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubProjectConflictPage
    """

    return sync_detailed(
        link_id=link_id,
        client=client,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    link_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | GitHubProjectConflictPage]:
    """Every field whose value was overwritten by the sync.

     Conflicts resolve **last-writer-wins with no banner** (owner ruling, 2026-09-03), so nothing
    interrupts anyone. This endpoint is where somebody who asks *"what happened to my change"* gets both
    values and both timestamps. A resolution rule that kept no record of what it discarded would be data
    loss with a policy attached.

    Args:
        link_id (UUID):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubProjectConflictPage]
    """

    kwargs = _get_kwargs(
        link_id=link_id,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    link_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | GitHubProjectConflictPage | None:
    """Every field whose value was overwritten by the sync.

     Conflicts resolve **last-writer-wins with no banner** (owner ruling, 2026-09-03), so nothing
    interrupts anyone. This endpoint is where somebody who asks *"what happened to my change"* gets both
    values and both timestamps. A resolution rule that kept no record of what it discarded would be data
    loss with a policy attached.

    Args:
        link_id (UUID):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubProjectConflictPage
    """

    return (
        await asyncio_detailed(
            link_id=link_id,
            client=client,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
