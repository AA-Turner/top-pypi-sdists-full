from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_backup import ContainerBackup
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    app_id: UUID,
    backup_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/containers/{app_id}/backups/{backup_id}/restore".format(
            app_id=quote(str(app_id), safe=""),
            backup_id=quote(str(backup_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ContainerBackup | Error | None:
    if response.status_code == 202:
        response_202 = ContainerBackup.from_dict(response.json())

        return response_202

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ContainerBackup | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    app_id: UUID,
    backup_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ContainerBackup | Error]:
    """Put a backup back on a container app's storage disk.

     Gated on `hosting.deploy.manage`. The app is stopped, the backup is downloaded and checked, and only
    then is `/data` emptied and the backup unpacked; the app is then started again. The backup shows
    `restoring` until it finishes (`restored_at` set) or fails (`error` set, the app started again
    unchanged). Refused (409) for a backup that is not `done` (`BACKUP_NOT_READY`) or while another
    backup or restore runs.

    Args:
        app_id (UUID):
        backup_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerBackup | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        backup_id=backup_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    app_id: UUID,
    backup_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ContainerBackup | Error | None:
    """Put a backup back on a container app's storage disk.

     Gated on `hosting.deploy.manage`. The app is stopped, the backup is downloaded and checked, and only
    then is `/data` emptied and the backup unpacked; the app is then started again. The backup shows
    `restoring` until it finishes (`restored_at` set) or fails (`error` set, the app started again
    unchanged). Refused (409) for a backup that is not `done` (`BACKUP_NOT_READY`) or while another
    backup or restore runs.

    Args:
        app_id (UUID):
        backup_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerBackup | Error
    """

    return sync_detailed(
        app_id=app_id,
        backup_id=backup_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    backup_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ContainerBackup | Error]:
    """Put a backup back on a container app's storage disk.

     Gated on `hosting.deploy.manage`. The app is stopped, the backup is downloaded and checked, and only
    then is `/data` emptied and the backup unpacked; the app is then started again. The backup shows
    `restoring` until it finishes (`restored_at` set) or fails (`error` set, the app started again
    unchanged). Refused (409) for a backup that is not `done` (`BACKUP_NOT_READY`) or while another
    backup or restore runs.

    Args:
        app_id (UUID):
        backup_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerBackup | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        backup_id=backup_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    app_id: UUID,
    backup_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ContainerBackup | Error | None:
    """Put a backup back on a container app's storage disk.

     Gated on `hosting.deploy.manage`. The app is stopped, the backup is downloaded and checked, and only
    then is `/data` emptied and the backup unpacked; the app is then started again. The backup shows
    `restoring` until it finishes (`restored_at` set) or fails (`error` set, the app started again
    unchanged). Refused (409) for a backup that is not `done` (`BACKUP_NOT_READY`) or while another
    backup or restore runs.

    Args:
        app_id (UUID):
        backup_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerBackup | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            backup_id=backup_id,
            client=client,
        )
    ).parsed
