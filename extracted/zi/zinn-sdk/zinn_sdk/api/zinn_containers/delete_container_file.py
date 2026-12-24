from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.delete_container_file_response_200 import DeleteContainerFileResponse200
from ...models.error import Error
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
        "method": "delete",
        "url": "/v1/containers/{app_id}/files".format(
            app_id=quote(str(app_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DeleteContainerFileResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = DeleteContainerFileResponse200.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DeleteContainerFileResponse200 | Error]:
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
) -> Response[DeleteContainerFileResponse200 | Error]:
    """Delete a file or folder (with what is in it) in a running app.

     Gated on `hosting.deploy.manage` (ZDQ-03 a). Runs with the app's own user (403 `FILES_DENIED` where
    it may not). `/` and `/data` themselves are refused. Audit-logged with the path.

    Args:
        app_id (UUID):
        path (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeleteContainerFileResponse200 | Error]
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
) -> DeleteContainerFileResponse200 | Error | None:
    """Delete a file or folder (with what is in it) in a running app.

     Gated on `hosting.deploy.manage` (ZDQ-03 a). Runs with the app's own user (403 `FILES_DENIED` where
    it may not). `/` and `/data` themselves are refused. Audit-logged with the path.

    Args:
        app_id (UUID):
        path (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeleteContainerFileResponse200 | Error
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
) -> Response[DeleteContainerFileResponse200 | Error]:
    """Delete a file or folder (with what is in it) in a running app.

     Gated on `hosting.deploy.manage` (ZDQ-03 a). Runs with the app's own user (403 `FILES_DENIED` where
    it may not). `/` and `/data` themselves are refused. Audit-logged with the path.

    Args:
        app_id (UUID):
        path (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeleteContainerFileResponse200 | Error]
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
) -> DeleteContainerFileResponse200 | Error | None:
    """Delete a file or folder (with what is in it) in a running app.

     Gated on `hosting.deploy.manage` (ZDQ-03 a). Runs with the app's own user (403 `FILES_DENIED` where
    it may not). `/` and `/data` themselves are refused. Audit-logged with the path.

    Args:
        app_id (UUID):
        path (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeleteContainerFileResponse200 | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
            path=path,
        )
    ).parsed
