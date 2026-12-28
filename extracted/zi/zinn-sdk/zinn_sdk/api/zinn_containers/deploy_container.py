from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.deploy_container_body import DeployContainerBody
from ...models.deploy_container_response_202 import DeployContainerResponse202
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    app_id: UUID,
    *,
    body: DeployContainerBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/containers/{app_id}/deploy".format(
            app_id=quote(str(app_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DeployContainerResponse202 | Error | None:
    if response.status_code == 202:
        response_202 = DeployContainerResponse202.from_dict(response.json())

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
) -> Response[DeployContainerResponse202 | Error]:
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
    body: DeployContainerBody,
) -> Response[DeployContainerResponse202 | Error]:
    """Deploy an image as a new release.

     Gated on `hosting.deploy.manage`. The image is pinned by digest (`name@sha256:<64 hex>`) or given as
    a tag on a known public registry (Docker Hub, ghcr.io, quay.io, gcr.io, public.ecr.aws,
    mcr.microsoft.com, registry.gitlab.com), which the engine pins to its digest at deploy time: the
    release stores `name:tag@sha256:<digest>`. The name is read as a person types it: `docker pull`,
    `https://` and a Docker Hub page address are dropped and the name is lower-cased (never the tag). A
    tag that cannot be pinned says why: `400 IMAGE_NOT_FOUND` (no public image by that name and tag),
    `400 IMAGE_REGISTRY_UNAVAILABLE` (the registry could not be asked; retry), or `400 IMAGE_NOT_PINNED`
    (not a tag on a known public registry, nor a digest). When the field holds a repository address, a
    web address, or text or code instead of an image name (or more than 500 characters), the same code
    says which and what to do instead. The official nginx image has to start as root, which no app here
    may: it answers `400 IMAGE_NEEDS_ROOT` and the message names the rootless image to use instead.
    Every release names exactly the bytes it runs and a rollback is exact. The release is applied in the
    background; `GET /v1/containers/{app_id}` shows the app become `running`.

    Args:
        app_id (UUID):
        body (DeployContainerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeployContainerResponse202 | Error]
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
    body: DeployContainerBody,
) -> DeployContainerResponse202 | Error | None:
    """Deploy an image as a new release.

     Gated on `hosting.deploy.manage`. The image is pinned by digest (`name@sha256:<64 hex>`) or given as
    a tag on a known public registry (Docker Hub, ghcr.io, quay.io, gcr.io, public.ecr.aws,
    mcr.microsoft.com, registry.gitlab.com), which the engine pins to its digest at deploy time: the
    release stores `name:tag@sha256:<digest>`. The name is read as a person types it: `docker pull`,
    `https://` and a Docker Hub page address are dropped and the name is lower-cased (never the tag). A
    tag that cannot be pinned says why: `400 IMAGE_NOT_FOUND` (no public image by that name and tag),
    `400 IMAGE_REGISTRY_UNAVAILABLE` (the registry could not be asked; retry), or `400 IMAGE_NOT_PINNED`
    (not a tag on a known public registry, nor a digest). When the field holds a repository address, a
    web address, or text or code instead of an image name (or more than 500 characters), the same code
    says which and what to do instead. The official nginx image has to start as root, which no app here
    may: it answers `400 IMAGE_NEEDS_ROOT` and the message names the rootless image to use instead.
    Every release names exactly the bytes it runs and a rollback is exact. The release is applied in the
    background; `GET /v1/containers/{app_id}` shows the app become `running`.

    Args:
        app_id (UUID):
        body (DeployContainerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeployContainerResponse202 | Error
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
    body: DeployContainerBody,
) -> Response[DeployContainerResponse202 | Error]:
    """Deploy an image as a new release.

     Gated on `hosting.deploy.manage`. The image is pinned by digest (`name@sha256:<64 hex>`) or given as
    a tag on a known public registry (Docker Hub, ghcr.io, quay.io, gcr.io, public.ecr.aws,
    mcr.microsoft.com, registry.gitlab.com), which the engine pins to its digest at deploy time: the
    release stores `name:tag@sha256:<digest>`. The name is read as a person types it: `docker pull`,
    `https://` and a Docker Hub page address are dropped and the name is lower-cased (never the tag). A
    tag that cannot be pinned says why: `400 IMAGE_NOT_FOUND` (no public image by that name and tag),
    `400 IMAGE_REGISTRY_UNAVAILABLE` (the registry could not be asked; retry), or `400 IMAGE_NOT_PINNED`
    (not a tag on a known public registry, nor a digest). When the field holds a repository address, a
    web address, or text or code instead of an image name (or more than 500 characters), the same code
    says which and what to do instead. The official nginx image has to start as root, which no app here
    may: it answers `400 IMAGE_NEEDS_ROOT` and the message names the rootless image to use instead.
    Every release names exactly the bytes it runs and a rollback is exact. The release is applied in the
    background; `GET /v1/containers/{app_id}` shows the app become `running`.

    Args:
        app_id (UUID):
        body (DeployContainerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeployContainerResponse202 | Error]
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
    body: DeployContainerBody,
) -> DeployContainerResponse202 | Error | None:
    """Deploy an image as a new release.

     Gated on `hosting.deploy.manage`. The image is pinned by digest (`name@sha256:<64 hex>`) or given as
    a tag on a known public registry (Docker Hub, ghcr.io, quay.io, gcr.io, public.ecr.aws,
    mcr.microsoft.com, registry.gitlab.com), which the engine pins to its digest at deploy time: the
    release stores `name:tag@sha256:<digest>`. The name is read as a person types it: `docker pull`,
    `https://` and a Docker Hub page address are dropped and the name is lower-cased (never the tag). A
    tag that cannot be pinned says why: `400 IMAGE_NOT_FOUND` (no public image by that name and tag),
    `400 IMAGE_REGISTRY_UNAVAILABLE` (the registry could not be asked; retry), or `400 IMAGE_NOT_PINNED`
    (not a tag on a known public registry, nor a digest). When the field holds a repository address, a
    web address, or text or code instead of an image name (or more than 500 characters), the same code
    says which and what to do instead. The official nginx image has to start as root, which no app here
    may: it answers `400 IMAGE_NEEDS_ROOT` and the message names the rootless image to use instead.
    Every release names exactly the bytes it runs and a rollback is exact. The release is applied in the
    background; `GET /v1/containers/{app_id}` shows the app become `running`.

    Args:
        app_id (UUID):
        body (DeployContainerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeployContainerResponse202 | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
            body=body,
        )
    ).parsed
