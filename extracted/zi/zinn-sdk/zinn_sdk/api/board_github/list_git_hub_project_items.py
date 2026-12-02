from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.git_hub_project_item_page import GitHubProjectItemPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    link_id: UUID,
    *,
    include_archived: bool | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["include_archived"] = include_archived

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/board-github/links/{link_id}/items".format(
            link_id=quote(str(link_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GitHubProjectItemPage | None:
    if response.status_code == 200:
        response_200 = GitHubProjectItemPage.from_dict(response.json())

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
) -> Response[Error | GitHubProjectItemPage]:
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
    include_archived: bool | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | GitHubProjectItemPage]:
    """The items on a connected project.

     Issues, pull requests and draft items, each with its field values already resolved to both a stored
    value and a display string, so a board can render a column without a second lookup per card.
    Archived items are excluded unless `include_archived` is set: GitHub keeps them on the project for
    ever and a board that showed them would grow without bound while looking like work in progress.

    Args:
        link_id (UUID):
        include_archived (bool | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubProjectItemPage]
    """

    kwargs = _get_kwargs(
        link_id=link_id,
        include_archived=include_archived,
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
    include_archived: bool | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | GitHubProjectItemPage | None:
    """The items on a connected project.

     Issues, pull requests and draft items, each with its field values already resolved to both a stored
    value and a display string, so a board can render a column without a second lookup per card.
    Archived items are excluded unless `include_archived` is set: GitHub keeps them on the project for
    ever and a board that showed them would grow without bound while looking like work in progress.

    Args:
        link_id (UUID):
        include_archived (bool | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubProjectItemPage
    """

    return sync_detailed(
        link_id=link_id,
        client=client,
        include_archived=include_archived,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    link_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    include_archived: bool | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | GitHubProjectItemPage]:
    """The items on a connected project.

     Issues, pull requests and draft items, each with its field values already resolved to both a stored
    value and a display string, so a board can render a column without a second lookup per card.
    Archived items are excluded unless `include_archived` is set: GitHub keeps them on the project for
    ever and a board that showed them would grow without bound while looking like work in progress.

    Args:
        link_id (UUID):
        include_archived (bool | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubProjectItemPage]
    """

    kwargs = _get_kwargs(
        link_id=link_id,
        include_archived=include_archived,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    link_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    include_archived: bool | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | GitHubProjectItemPage | None:
    """The items on a connected project.

     Issues, pull requests and draft items, each with its field values already resolved to both a stored
    value and a display string, so a board can render a column without a second lookup per card.
    Archived items are excluded unless `include_archived` is set: GitHub keeps them on the project for
    ever and a board that showed them would grow without bound while looking like work in progress.

    Args:
        link_id (UUID):
        include_archived (bool | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubProjectItemPage
    """

    return (
        await asyncio_detailed(
            link_id=link_id,
            client=client,
            include_archived=include_archived,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
