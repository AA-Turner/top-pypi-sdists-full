from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_backup_file_list import SiteBackupFileList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    backup_id: UUID,
    *,
    q: str | Unset = UNSET,
    cursor: int | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["q"] = q

    params["cursor"] = cursor

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/backups/{backup_id}/files".format(
            site_id=quote(str(site_id), safe=""),
            backup_id=quote(str(backup_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteBackupFileList | None:
    if response.status_code == 200:
        response_200 = SiteBackupFileList.from_dict(response.json())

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
) -> Response[Error | SiteBackupFileList]:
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
    q: str | Unset = UNSET,
    cursor: int | Unset = UNSET,
) -> Response[Error | SiteBackupFileList]:
    """List the files in one of a site's backups (one page).

     The files of the site's document root as this backup recorded them, read from the backup's file list
    (its manifest), never by opening the archive. `q` filters by a case-insensitive part of the path;
    `cursor` pages. A backup taken before backups kept a file list is refused with 422. Requires
    `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        backup_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        q (str | Unset):
        cursor (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBackupFileList]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        backup_id=backup_id,
        q=q,
        cursor=cursor,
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
    q: str | Unset = UNSET,
    cursor: int | Unset = UNSET,
) -> Error | SiteBackupFileList | None:
    """List the files in one of a site's backups (one page).

     The files of the site's document root as this backup recorded them, read from the backup's file list
    (its manifest), never by opening the archive. `q` filters by a case-insensitive part of the path;
    `cursor` pages. A backup taken before backups kept a file list is refused with 422. Requires
    `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        backup_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        q (str | Unset):
        cursor (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBackupFileList
    """

    return sync_detailed(
        site_id=site_id,
        backup_id=backup_id,
        client=client,
        q=q,
        cursor=cursor,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    backup_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
    cursor: int | Unset = UNSET,
) -> Response[Error | SiteBackupFileList]:
    """List the files in one of a site's backups (one page).

     The files of the site's document root as this backup recorded them, read from the backup's file list
    (its manifest), never by opening the archive. `q` filters by a case-insensitive part of the path;
    `cursor` pages. A backup taken before backups kept a file list is refused with 422. Requires
    `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        backup_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        q (str | Unset):
        cursor (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBackupFileList]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        backup_id=backup_id,
        q=q,
        cursor=cursor,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    backup_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
    cursor: int | Unset = UNSET,
) -> Error | SiteBackupFileList | None:
    """List the files in one of a site's backups (one page).

     The files of the site's document root as this backup recorded them, read from the backup's file list
    (its manifest), never by opening the archive. `q` filters by a case-insensitive part of the path;
    `cursor` pages. A backup taken before backups kept a file list is refused with 422. Requires
    `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        backup_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        q (str | Unset):
        cursor (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBackupFileList
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            backup_id=backup_id,
            client=client,
            q=q,
            cursor=cursor,
        )
    ).parsed
