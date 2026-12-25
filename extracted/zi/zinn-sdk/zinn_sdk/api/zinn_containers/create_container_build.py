from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_build import ContainerBuild
from ...models.create_container_build_body import CreateContainerBuildBody
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    app_id: UUID,
    *,
    body: CreateContainerBuildBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/containers/{app_id}/builds".format(
            app_id=quote(str(app_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ContainerBuild | Error | None:
    if response.status_code == 202:
        response_202 = ContainerBuild.from_dict(response.json())

        return response_202

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 402:
        response_402 = Error.from_dict(response.json())

        return response_402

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
) -> Response[ContainerBuild | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CreateContainerBuildBody,
) -> Response[ContainerBuild | Error]:
    """Build an image from a public git repository, or from an uploaded folder.

     Gated on `hosting.deploy.manage`. Send exactly one source. `git_url`: clones a public `https` git
    repository at `git_ref` (the default branch when empty). `upload_id`: the folder archive uploaded
    through `POST /v1/containers/{app_id}/uploads` (no git, no `git_ref`; the build's `git_url` then
    reads `upload:<upload_id>`); `422` when nothing was uploaded for it. Either way it builds
    `dockerfile` in an isolated build job and pushes the image to the organisation's own registry path.
    With `deploy` true (the default) a successful build becomes a new release. `403 NOT_OPEN` while
    builds are not open for this organisation; builds over the per-organisation limit wait their turn.

    Args:
        app_id (UUID):
        body (CreateContainerBuildBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerBuild | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CreateContainerBuildBody,
) -> ContainerBuild | Error | None:
    """Build an image from a public git repository, or from an uploaded folder.

     Gated on `hosting.deploy.manage`. Send exactly one source. `git_url`: clones a public `https` git
    repository at `git_ref` (the default branch when empty). `upload_id`: the folder archive uploaded
    through `POST /v1/containers/{app_id}/uploads` (no git, no `git_ref`; the build's `git_url` then
    reads `upload:<upload_id>`); `422` when nothing was uploaded for it. Either way it builds
    `dockerfile` in an isolated build job and pushes the image to the organisation's own registry path.
    With `deploy` true (the default) a successful build becomes a new release. `403 NOT_OPEN` while
    builds are not open for this organisation; builds over the per-organisation limit wait their turn.

    Args:
        app_id (UUID):
        body (CreateContainerBuildBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerBuild | Error
    """

    return sync_detailed(
        app_id=app_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CreateContainerBuildBody,
) -> Response[ContainerBuild | Error]:
    """Build an image from a public git repository, or from an uploaded folder.

     Gated on `hosting.deploy.manage`. Send exactly one source. `git_url`: clones a public `https` git
    repository at `git_ref` (the default branch when empty). `upload_id`: the folder archive uploaded
    through `POST /v1/containers/{app_id}/uploads` (no git, no `git_ref`; the build's `git_url` then
    reads `upload:<upload_id>`); `422` when nothing was uploaded for it. Either way it builds
    `dockerfile` in an isolated build job and pushes the image to the organisation's own registry path.
    With `deploy` true (the default) a successful build becomes a new release. `403 NOT_OPEN` while
    builds are not open for this organisation; builds over the per-organisation limit wait their turn.

    Args:
        app_id (UUID):
        body (CreateContainerBuildBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerBuild | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CreateContainerBuildBody,
) -> ContainerBuild | Error | None:
    """Build an image from a public git repository, or from an uploaded folder.

     Gated on `hosting.deploy.manage`. Send exactly one source. `git_url`: clones a public `https` git
    repository at `git_ref` (the default branch when empty). `upload_id`: the folder archive uploaded
    through `POST /v1/containers/{app_id}/uploads` (no git, no `git_ref`; the build's `git_url` then
    reads `upload:<upload_id>`); `422` when nothing was uploaded for it. Either way it builds
    `dockerfile` in an isolated build job and pushes the image to the organisation's own registry path.
    With `deploy` true (the default) a successful build becomes a new release. `403 NOT_OPEN` while
    builds are not open for this organisation; builds over the per-organisation limit wait their turn.

    Args:
        app_id (UUID):
        body (CreateContainerBuildBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerBuild | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
            body=body,
        )
    ).parsed
