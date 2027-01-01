from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.not_found import NotFound
from ...models.precondition_failed import PreconditionFailed
from ...models.project import Project
from ...models.project_changes import ProjectChanges
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response, Unset


def _get_kwargs(
    id: str,
    *,
    body: ProjectChanges,
    if_match: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(if_match, Unset):
        headers["If-Match"] = if_match

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/graph/projects/{id}".format(
            id=quote(str(id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> (
    Forbidden
    | InvalidRequest
    | NotFound
    | PreconditionFailed
    | Project
    | ServerError
    | Unauthorized
    | None
):
    if response.status_code == 200:
        response_200 = Project.from_dict(response.json())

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

    if response.status_code == 412:
        response_412 = PreconditionFailed.from_dict(response.json())

        return response_412

    if response.status_code == 500:
        response_500 = ServerError.from_dict(response.json())

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[
    Forbidden
    | InvalidRequest
    | NotFound
    | PreconditionFailed
    | Project
    | ServerError
    | Unauthorized
]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: ProjectChanges,
    if_match: str | Unset = UNSET,
) -> Response[
    Forbidden
    | InvalidRequest
    | NotFound
    | PreconditionFailed
    | Project
    | ServerError
    | Unauthorized
]:
    """Renames a project, or moves it, with everything under it, under another
    project or to another place among its siblings (its owner stays): never
    the root project nor a private root (400), never a team space's move nor
    a move under the root, never under itself or a project under it, never
    before a project that is not a child of its parent (400). Its owner is
    changed by a transfer only (`ownerId` here is a 400). With `If-Match`, only if it is still at that
    version (412
    otherwise); without, the last change wins.

    Args:
        id (str): A project's ID: `prj_` and a UUIDv7, which orders IDs by creation.
        if_match (str | Unset):
        body (ProjectChanges): Changes to a project: its name, and its place: a new `parentId`
            moves
            it, with everything under it, and `before` places it among its parent's
            children (the new one's, or its own).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | InvalidRequest | NotFound | PreconditionFailed | Project | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
        body=body,
        if_match=if_match,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: ProjectChanges,
    if_match: str | Unset = UNSET,
) -> (
    Forbidden
    | InvalidRequest
    | NotFound
    | PreconditionFailed
    | Project
    | ServerError
    | Unauthorized
    | None
):
    """Renames a project, or moves it, with everything under it, under another
    project or to another place among its siblings (its owner stays): never
    the root project nor a private root (400), never a team space's move nor
    a move under the root, never under itself or a project under it, never
    before a project that is not a child of its parent (400). Its owner is
    changed by a transfer only (`ownerId` here is a 400). With `If-Match`, only if it is still at that
    version (412
    otherwise); without, the last change wins.

    Args:
        id (str): A project's ID: `prj_` and a UUIDv7, which orders IDs by creation.
        if_match (str | Unset):
        body (ProjectChanges): Changes to a project: its name, and its place: a new `parentId`
            moves
            it, with everything under it, and `before` places it among its parent's
            children (the new one's, or its own).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | InvalidRequest | NotFound | PreconditionFailed | Project | ServerError | Unauthorized
    """

    return sync_detailed(
        id=id,
        client=client,
        body=body,
        if_match=if_match,
    ).parsed


async def asyncio_detailed(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: ProjectChanges,
    if_match: str | Unset = UNSET,
) -> Response[
    Forbidden
    | InvalidRequest
    | NotFound
    | PreconditionFailed
    | Project
    | ServerError
    | Unauthorized
]:
    """Renames a project, or moves it, with everything under it, under another
    project or to another place among its siblings (its owner stays): never
    the root project nor a private root (400), never a team space's move nor
    a move under the root, never under itself or a project under it, never
    before a project that is not a child of its parent (400). Its owner is
    changed by a transfer only (`ownerId` here is a 400). With `If-Match`, only if it is still at that
    version (412
    otherwise); without, the last change wins.

    Args:
        id (str): A project's ID: `prj_` and a UUIDv7, which orders IDs by creation.
        if_match (str | Unset):
        body (ProjectChanges): Changes to a project: its name, and its place: a new `parentId`
            moves
            it, with everything under it, and `before` places it among its parent's
            children (the new one's, or its own).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | InvalidRequest | NotFound | PreconditionFailed | Project | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
        body=body,
        if_match=if_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: ProjectChanges,
    if_match: str | Unset = UNSET,
) -> (
    Forbidden
    | InvalidRequest
    | NotFound
    | PreconditionFailed
    | Project
    | ServerError
    | Unauthorized
    | None
):
    """Renames a project, or moves it, with everything under it, under another
    project or to another place among its siblings (its owner stays): never
    the root project nor a private root (400), never a team space's move nor
    a move under the root, never under itself or a project under it, never
    before a project that is not a child of its parent (400). Its owner is
    changed by a transfer only (`ownerId` here is a 400). With `If-Match`, only if it is still at that
    version (412
    otherwise); without, the last change wins.

    Args:
        id (str): A project's ID: `prj_` and a UUIDv7, which orders IDs by creation.
        if_match (str | Unset):
        body (ProjectChanges): Changes to a project: its name, and its place: a new `parentId`
            moves
            it, with everything under it, and `before` places it among its parent's
            children (the new one's, or its own).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | InvalidRequest | NotFound | PreconditionFailed | Project | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            id=id,
            client=client,
            body=body,
            if_match=if_match,
        )
    ).parsed
