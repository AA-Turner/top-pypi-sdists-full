from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.list_projects_view import ListProjectsView
from ...models.not_found import NotFound
from ...models.project_page import ProjectPage
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
    parent: str | Unset = UNSET,
    under: str | Unset = UNSET,
    depth: int | Unset = UNSET,
    view: ListProjectsView | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["limit"] = limit

    params["cursor"] = cursor

    params["parent"] = parent

    params["under"] = under

    params["depth"] = depth

    json_view: str | Unset = UNSET
    if not isinstance(view, Unset):
        json_view = view.value

    params["view"] = json_view

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/graph/projects",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Forbidden | InvalidRequest | NotFound | ProjectPage | ServerError | Unauthorized | None:
    if response.status_code == 200:
        response_200 = ProjectPage.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = InvalidRequest.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Unauthorized.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Forbidden.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = NotFound.from_dict(response.json())

        return response_404

    if response.status_code == 500:
        response_500 = ServerError.from_dict(response.json())

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Forbidden | InvalidRequest | NotFound | ProjectPage | ServerError | Unauthorized]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
    parent: str | Unset = UNSET,
    under: str | Unset = UNSET,
    depth: int | Unset = UNSET,
    view: ListProjectsView | Unset = UNSET,
) -> Response[Forbidden | InvalidRequest | NotFound | ProjectPage | ServerError | Unauthorized]:
    """Lists the projects the caller sees, a page at a time: ask for the next
    one with `nextCursor`, until it is absent. Without a parameter, the
    root's children it sees: its private root first, then its team spaces.
    `parent` lists a project's children, `under` its subtree (404 for a
    project it does not see), never the project itself. Children
    (`parent`, or `depth=1`) come in their rank order; any deeper list
    newest first (a client building the tree sorts each project's children
    by `rank`). `view=shared`: the projects it reaches whose parent it does
    not see (shared with it, transferred from it), newest first, with none
    of the others.

    Args:
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):
        parent (str | Unset): A project's ID: `prj_` and a UUIDv7, which orders IDs by creation.
        under (str | Unset): A project's ID: `prj_` and a UUIDv7, which orders IDs by creation.
        depth (int | Unset):
        view (ListProjectsView | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | InvalidRequest | NotFound | ProjectPage | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        limit=limit,
        cursor=cursor,
        parent=parent,
        under=under,
        depth=depth,
        view=view,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
    parent: str | Unset = UNSET,
    under: str | Unset = UNSET,
    depth: int | Unset = UNSET,
    view: ListProjectsView | Unset = UNSET,
) -> Forbidden | InvalidRequest | NotFound | ProjectPage | ServerError | Unauthorized | None:
    """Lists the projects the caller sees, a page at a time: ask for the next
    one with `nextCursor`, until it is absent. Without a parameter, the
    root's children it sees: its private root first, then its team spaces.
    `parent` lists a project's children, `under` its subtree (404 for a
    project it does not see), never the project itself. Children
    (`parent`, or `depth=1`) come in their rank order; any deeper list
    newest first (a client building the tree sorts each project's children
    by `rank`). `view=shared`: the projects it reaches whose parent it does
    not see (shared with it, transferred from it), newest first, with none
    of the others.

    Args:
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):
        parent (str | Unset): A project's ID: `prj_` and a UUIDv7, which orders IDs by creation.
        under (str | Unset): A project's ID: `prj_` and a UUIDv7, which orders IDs by creation.
        depth (int | Unset):
        view (ListProjectsView | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | InvalidRequest | NotFound | ProjectPage | ServerError | Unauthorized
    """

    return sync_detailed(
        client=client,
        limit=limit,
        cursor=cursor,
        parent=parent,
        under=under,
        depth=depth,
        view=view,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
    parent: str | Unset = UNSET,
    under: str | Unset = UNSET,
    depth: int | Unset = UNSET,
    view: ListProjectsView | Unset = UNSET,
) -> Response[Forbidden | InvalidRequest | NotFound | ProjectPage | ServerError | Unauthorized]:
    """Lists the projects the caller sees, a page at a time: ask for the next
    one with `nextCursor`, until it is absent. Without a parameter, the
    root's children it sees: its private root first, then its team spaces.
    `parent` lists a project's children, `under` its subtree (404 for a
    project it does not see), never the project itself. Children
    (`parent`, or `depth=1`) come in their rank order; any deeper list
    newest first (a client building the tree sorts each project's children
    by `rank`). `view=shared`: the projects it reaches whose parent it does
    not see (shared with it, transferred from it), newest first, with none
    of the others.

    Args:
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):
        parent (str | Unset): A project's ID: `prj_` and a UUIDv7, which orders IDs by creation.
        under (str | Unset): A project's ID: `prj_` and a UUIDv7, which orders IDs by creation.
        depth (int | Unset):
        view (ListProjectsView | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | InvalidRequest | NotFound | ProjectPage | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        limit=limit,
        cursor=cursor,
        parent=parent,
        under=under,
        depth=depth,
        view=view,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
    parent: str | Unset = UNSET,
    under: str | Unset = UNSET,
    depth: int | Unset = UNSET,
    view: ListProjectsView | Unset = UNSET,
) -> Forbidden | InvalidRequest | NotFound | ProjectPage | ServerError | Unauthorized | None:
    """Lists the projects the caller sees, a page at a time: ask for the next
    one with `nextCursor`, until it is absent. Without a parameter, the
    root's children it sees: its private root first, then its team spaces.
    `parent` lists a project's children, `under` its subtree (404 for a
    project it does not see), never the project itself. Children
    (`parent`, or `depth=1`) come in their rank order; any deeper list
    newest first (a client building the tree sorts each project's children
    by `rank`). `view=shared`: the projects it reaches whose parent it does
    not see (shared with it, transferred from it), newest first, with none
    of the others.

    Args:
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):
        parent (str | Unset): A project's ID: `prj_` and a UUIDv7, which orders IDs by creation.
        under (str | Unset): A project's ID: `prj_` and a UUIDv7, which orders IDs by creation.
        depth (int | Unset):
        view (ListProjectsView | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | InvalidRequest | NotFound | ProjectPage | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            client=client,
            limit=limit,
            cursor=cursor,
            parent=parent,
            under=under,
            depth=depth,
            view=view,
        )
    ).parsed
