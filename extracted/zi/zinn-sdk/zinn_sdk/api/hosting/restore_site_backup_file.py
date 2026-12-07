from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_backup_file_restore import SiteBackupFileRestore
from ...models.site_backup_file_restore_request import SiteBackupFileRestoreRequest
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    backup_id: UUID,
    *,
    body: SiteBackupFileRestoreRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/backups/{backup_id}/restore-file".format(
            site_id=quote(str(site_id), safe=""),
            backup_id=quote(str(backup_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteBackupFileRestore | None:
    if response.status_code == 202:
        response_202 = SiteBackupFileRestore.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteBackupFileRestore]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    backup_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteBackupFileRestoreRequest,
) -> Response[Error | SiteBackupFileRestore]:
    """Restore ONE file of a site from one of its backups.

     ⛔ **Overwrites one live file.** A restore point (a backup of the site as it is now) is taken first
    and the restore is refused if it cannot be; then the file is taken from the backup, checked against
    the backup's SHA-256 and written back. Nothing else on the site changes and nothing is deleted. The
    path must be one the backup's file list contains; `wp-config.php` is never restored (it holds the
    site's database login). Runs in the background: poll the returned status. Requires
    `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        backup_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteBackupFileRestoreRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBackupFileRestore]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        backup_id=backup_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    backup_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteBackupFileRestoreRequest,
) -> Error | SiteBackupFileRestore | None:
    """Restore ONE file of a site from one of its backups.

     ⛔ **Overwrites one live file.** A restore point (a backup of the site as it is now) is taken first
    and the restore is refused if it cannot be; then the file is taken from the backup, checked against
    the backup's SHA-256 and written back. Nothing else on the site changes and nothing is deleted. The
    path must be one the backup's file list contains; `wp-config.php` is never restored (it holds the
    site's database login). Runs in the background: poll the returned status. Requires
    `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        backup_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteBackupFileRestoreRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBackupFileRestore
    """

    return sync_detailed(
        site_id=site_id,
        backup_id=backup_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    backup_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteBackupFileRestoreRequest,
) -> Response[Error | SiteBackupFileRestore]:
    """Restore ONE file of a site from one of its backups.

     ⛔ **Overwrites one live file.** A restore point (a backup of the site as it is now) is taken first
    and the restore is refused if it cannot be; then the file is taken from the backup, checked against
    the backup's SHA-256 and written back. Nothing else on the site changes and nothing is deleted. The
    path must be one the backup's file list contains; `wp-config.php` is never restored (it holds the
    site's database login). Runs in the background: poll the returned status. Requires
    `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        backup_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteBackupFileRestoreRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBackupFileRestore]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        backup_id=backup_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    backup_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteBackupFileRestoreRequest,
) -> Error | SiteBackupFileRestore | None:
    """Restore ONE file of a site from one of its backups.

     ⛔ **Overwrites one live file.** A restore point (a backup of the site as it is now) is taken first
    and the restore is refused if it cannot be; then the file is taken from the backup, checked against
    the backup's SHA-256 and written back. Nothing else on the site changes and nothing is deleted. The
    path must be one the backup's file list contains; `wp-config.php` is never restored (it holds the
    site's database login). Runs in the background: poll the returned status. Requires
    `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        backup_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteBackupFileRestoreRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBackupFileRestore
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            backup_id=backup_id,
            client=client,
            body=body,
        )
    ).parsed
