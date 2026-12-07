from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_backup_file_restore import SiteBackupFileRestore
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    backup_id: UUID,
    restore_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/backups/{backup_id}/restore-file/{restore_id}".format(
            site_id=quote(str(site_id), safe=""),
            backup_id=quote(str(backup_id), safe=""),
            restore_id=quote(str(restore_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteBackupFileRestore | None:
    if response.status_code == 200:
        response_200 = SiteBackupFileRestore.from_dict(response.json())

        return response_200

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
    restore_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteBackupFileRestore]:
    """The status of one single-file restore.

     `running` until it settles `succeeded` (with the live file's SHA-256) or `failed` (with the reason).
    Kept for seven days. Requires `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        backup_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        restore_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBackupFileRestore]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        backup_id=backup_id,
        restore_id=restore_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    backup_id: UUID,
    restore_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteBackupFileRestore | None:
    """The status of one single-file restore.

     `running` until it settles `succeeded` (with the live file's SHA-256) or `failed` (with the reason).
    Kept for seven days. Requires `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        backup_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        restore_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBackupFileRestore
    """

    return sync_detailed(
        site_id=site_id,
        backup_id=backup_id,
        restore_id=restore_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    backup_id: UUID,
    restore_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteBackupFileRestore]:
    """The status of one single-file restore.

     `running` until it settles `succeeded` (with the live file's SHA-256) or `failed` (with the reason).
    Kept for seven days. Requires `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        backup_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        restore_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBackupFileRestore]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        backup_id=backup_id,
        restore_id=restore_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    backup_id: UUID,
    restore_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteBackupFileRestore | None:
    """The status of one single-file restore.

     `running` until it settles `succeeded` (with the live file's SHA-256) or `failed` (with the reason).
    Kept for seven days. Requires `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        backup_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        restore_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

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
            restore_id=restore_id,
            client=client,
        )
    ).parsed
