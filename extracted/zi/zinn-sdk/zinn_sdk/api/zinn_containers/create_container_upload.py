from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_container_upload_body import CreateContainerUploadBody
from ...models.create_container_upload_response_201 import CreateContainerUploadResponse201
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    app_id: UUID,
    *,
    body: CreateContainerUploadBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/containers/{app_id}/uploads".format(
            app_id=quote(str(app_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CreateContainerUploadResponse201 | Error | None:
    if response.status_code == 201:
        response_201 = CreateContainerUploadResponse201.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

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
) -> Response[CreateContainerUploadResponse201 | Error]:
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
    body: CreateContainerUploadBody,
) -> Response[CreateContainerUploadResponse201 | Error]:
    """Get a one-time upload URL for a folder to deploy without git.

     Gated on `hosting.deploy.manage`. The first of three calls behind `zinnector apps deploy .`: ask for
    an upload of exactly `size` bytes (a `.tar.gz` of the folder, at most `max_bytes`), send the archive
    with `method` to `upload_url` together with every header in `headers` (the size is signed into the
    URL: any other body is refused by the store), then `POST /v1/containers/{app_id}/builds` with the
    `upload_id`. The archive goes straight to storage, never through the API. `upload_url` is a
    credential until `expires_at`: never log it. Only the archive of the app's latest upload build is
    kept; older ones are deleted when a newer upload build finishes.

    Args:
        app_id (UUID):
        body (CreateContainerUploadBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateContainerUploadResponse201 | Error]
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
    body: CreateContainerUploadBody,
) -> CreateContainerUploadResponse201 | Error | None:
    """Get a one-time upload URL for a folder to deploy without git.

     Gated on `hosting.deploy.manage`. The first of three calls behind `zinnector apps deploy .`: ask for
    an upload of exactly `size` bytes (a `.tar.gz` of the folder, at most `max_bytes`), send the archive
    with `method` to `upload_url` together with every header in `headers` (the size is signed into the
    URL: any other body is refused by the store), then `POST /v1/containers/{app_id}/builds` with the
    `upload_id`. The archive goes straight to storage, never through the API. `upload_url` is a
    credential until `expires_at`: never log it. Only the archive of the app's latest upload build is
    kept; older ones are deleted when a newer upload build finishes.

    Args:
        app_id (UUID):
        body (CreateContainerUploadBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateContainerUploadResponse201 | Error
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
    body: CreateContainerUploadBody,
) -> Response[CreateContainerUploadResponse201 | Error]:
    """Get a one-time upload URL for a folder to deploy without git.

     Gated on `hosting.deploy.manage`. The first of three calls behind `zinnector apps deploy .`: ask for
    an upload of exactly `size` bytes (a `.tar.gz` of the folder, at most `max_bytes`), send the archive
    with `method` to `upload_url` together with every header in `headers` (the size is signed into the
    URL: any other body is refused by the store), then `POST /v1/containers/{app_id}/builds` with the
    `upload_id`. The archive goes straight to storage, never through the API. `upload_url` is a
    credential until `expires_at`: never log it. Only the archive of the app's latest upload build is
    kept; older ones are deleted when a newer upload build finishes.

    Args:
        app_id (UUID):
        body (CreateContainerUploadBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateContainerUploadResponse201 | Error]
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
    body: CreateContainerUploadBody,
) -> CreateContainerUploadResponse201 | Error | None:
    """Get a one-time upload URL for a folder to deploy without git.

     Gated on `hosting.deploy.manage`. The first of three calls behind `zinnector apps deploy .`: ask for
    an upload of exactly `size` bytes (a `.tar.gz` of the folder, at most `max_bytes`), send the archive
    with `method` to `upload_url` together with every header in `headers` (the size is signed into the
    URL: any other body is refused by the store), then `POST /v1/containers/{app_id}/builds` with the
    `upload_id`. The archive goes straight to storage, never through the API. `upload_url` is a
    credential until `expires_at`: never log it. Only the archive of the app's latest upload build is
    kept; older ones are deleted when a newer upload build finishes.

    Args:
        app_id (UUID):
        body (CreateContainerUploadBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateContainerUploadResponse201 | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
            body=body,
        )
    ).parsed
