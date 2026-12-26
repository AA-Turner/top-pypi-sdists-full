from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_container_files_response_200 import ListContainerFilesResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    app_id: UUID,
    *,
    path: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["path"] = path

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/containers/{app_id}/files".format(
            app_id=quote(str(app_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListContainerFilesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListContainerFilesResponse200.from_dict(response.json())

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
) -> Response[Error | ListContainerFilesResponse200]:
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
    path: str | Unset = UNSET,
) -> Response[Error | ListContainerFilesResponse200]:
    """One folder of a running app's files (file manager).

     Gated on `hosting.deploy.manage` (ZDQ-03 a). The app's own view of its filesystem, read with the
    app's own user, so the answer shows exactly what the app can see. With no `path` it opens `/data`
    (an app with a volume) or the app's working folder. `persistent` says whether the folder survives a
    deploy (only under `/data`). `/proc`, `/sys`, `/dev` and paths through a symbolic link are refused
    (400 `FILES_PATH`). 409 `FILES_NOT_RUNNING`: the app is not running. 409 `FILES_NOT_READY`: the app
    is running but no pod of its newest release is ready yet (the refusal names the app's port and
    points to Live output; r268). At most 2000 entries (`truncated`).

    Args:
        app_id (UUID):
        path (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListContainerFilesResponse200]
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
    path: str | Unset = UNSET,
) -> Error | ListContainerFilesResponse200 | None:
    """One folder of a running app's files (file manager).

     Gated on `hosting.deploy.manage` (ZDQ-03 a). The app's own view of its filesystem, read with the
    app's own user, so the answer shows exactly what the app can see. With no `path` it opens `/data`
    (an app with a volume) or the app's working folder. `persistent` says whether the folder survives a
    deploy (only under `/data`). `/proc`, `/sys`, `/dev` and paths through a symbolic link are refused
    (400 `FILES_PATH`). 409 `FILES_NOT_RUNNING`: the app is not running. 409 `FILES_NOT_READY`: the app
    is running but no pod of its newest release is ready yet (the refusal names the app's port and
    points to Live output; r268). At most 2000 entries (`truncated`).

    Args:
        app_id (UUID):
        path (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListContainerFilesResponse200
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
    path: str | Unset = UNSET,
) -> Response[Error | ListContainerFilesResponse200]:
    """One folder of a running app's files (file manager).

     Gated on `hosting.deploy.manage` (ZDQ-03 a). The app's own view of its filesystem, read with the
    app's own user, so the answer shows exactly what the app can see. With no `path` it opens `/data`
    (an app with a volume) or the app's working folder. `persistent` says whether the folder survives a
    deploy (only under `/data`). `/proc`, `/sys`, `/dev` and paths through a symbolic link are refused
    (400 `FILES_PATH`). 409 `FILES_NOT_RUNNING`: the app is not running. 409 `FILES_NOT_READY`: the app
    is running but no pod of its newest release is ready yet (the refusal names the app's port and
    points to Live output; r268). At most 2000 entries (`truncated`).

    Args:
        app_id (UUID):
        path (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListContainerFilesResponse200]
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
    path: str | Unset = UNSET,
) -> Error | ListContainerFilesResponse200 | None:
    """One folder of a running app's files (file manager).

     Gated on `hosting.deploy.manage` (ZDQ-03 a). The app's own view of its filesystem, read with the
    app's own user, so the answer shows exactly what the app can see. With no `path` it opens `/data`
    (an app with a volume) or the app's working folder. `persistent` says whether the folder survives a
    deploy (only under `/data`). `/proc`, `/sys`, `/dev` and paths through a symbolic link are refused
    (400 `FILES_PATH`). 409 `FILES_NOT_RUNNING`: the app is not running. 409 `FILES_NOT_READY`: the app
    is running but no pod of its newest release is ready yet (the refusal names the app's port and
    points to Live output; r268). At most 2000 entries (`truncated`).

    Args:
        app_id (UUID):
        path (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListContainerFilesResponse200
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
            path=path,
        )
    ).parsed
