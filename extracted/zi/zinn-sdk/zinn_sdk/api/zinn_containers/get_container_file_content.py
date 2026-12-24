from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_container_file_content_response_200 import GetContainerFileContentResponse200
from ...types import UNSET, Response


def _get_kwargs(
    app_id: UUID,
    *,
    path: str,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["path"] = path

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/containers/{app_id}/files/content".format(
            app_id=quote(str(app_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetContainerFileContentResponse200 | None:
    if response.status_code == 200:
        response_200 = GetContainerFileContentResponse200.from_dict(response.json())

        return response_200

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 413:
        response_413 = Error.from_dict(response.json())

        return response_413

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetContainerFileContentResponse200]:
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
    path: str,
) -> Response[Error | GetContainerFileContentResponse200]:
    """One file of a running app (text, or base64 when it is not text).

     Gated on `hosting.deploy.manage` (ZDQ-03 a). Up to 1 MiB (413 `FILES_TOO_LARGE`). `encoding` is
    `utf-8` for text and `base64` otherwise (a download).

    Args:
        app_id (UUID):
        path (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetContainerFileContentResponse200]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        path=path,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    path: str,
) -> Error | GetContainerFileContentResponse200 | None:
    """One file of a running app (text, or base64 when it is not text).

     Gated on `hosting.deploy.manage` (ZDQ-03 a). Up to 1 MiB (413 `FILES_TOO_LARGE`). `encoding` is
    `utf-8` for text and `base64` otherwise (a download).

    Args:
        app_id (UUID):
        path (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetContainerFileContentResponse200
    """

    return sync_detailed(
        app_id=app_id,
        client=client,
        path=path,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    path: str,
) -> Response[Error | GetContainerFileContentResponse200]:
    """One file of a running app (text, or base64 when it is not text).

     Gated on `hosting.deploy.manage` (ZDQ-03 a). Up to 1 MiB (413 `FILES_TOO_LARGE`). `encoding` is
    `utf-8` for text and `base64` otherwise (a download).

    Args:
        app_id (UUID):
        path (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetContainerFileContentResponse200]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        path=path,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    path: str,
) -> Error | GetContainerFileContentResponse200 | None:
    """One file of a running app (text, or base64 when it is not text).

     Gated on `hosting.deploy.manage` (ZDQ-03 a). Up to 1 MiB (413 `FILES_TOO_LARGE`). `encoding` is
    `utf-8` for text and `base64` otherwise (a download).

    Args:
        app_id (UUID):
        path (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetContainerFileContentResponse200
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
            path=path,
        )
    ).parsed
