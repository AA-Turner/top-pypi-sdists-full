from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.backup_download_grant import BackupDownloadGrant
from ...models.backup_download_preparing import BackupDownloadPreparing
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    backup_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/backups/{backup_id}/download".format(
            site_id=quote(str(site_id), safe=""),
            backup_id=quote(str(backup_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BackupDownloadGrant | BackupDownloadPreparing | Error | None:
    if response.status_code == 200:
        response_200 = BackupDownloadGrant.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = BackupDownloadPreparing.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[BackupDownloadGrant | BackupDownloadPreparing | Error]:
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
) -> Response[BackupDownloadGrant | BackupDownloadPreparing | Error]:
    """Mint a time-limited download URL for one of a site's backups.

     Returns a presigned URL the customer's browser fetches **directly from object storage**; the archive
    never passes through the control plane. A site archive is measured in gigabytes, so proxying it
    would make the customer's site size our memory ceiling and hold a request thread for the length of
    the transfer. ⛔ **`POST`, despite reading nothing.** The response body is a bearer credential for
    the whole site — database included — so a `GET` would invite it into browser history, proxy logs and
    shared caches, and the audit row this writes would be created by every prefetch. The grant expires;
    take a new one rather than storing it. A backup that never produced a stored archive is `422`
    (`backup_not_downloadable`) rather than a signature over a key that is not there, which object
    storage would reject seconds later as an opaque `404`. Requires `hosting.backup.export` — or
    `hosting.backup.manage`, which every holder of the old gate still has — and never `sites.view`:
    reading a tenant's database out is never a viewer's. A per-site *editor* holds
    `hosting.backup.export`, which is how `zinnector pull` brings the site down for local development —
    files **and** database — without being able to restore. The `site.backup.exported` audit row records
    `has_database` (three states; `null` is *not recorded*, never *no*) and whether the caller holds the
    site through a per-site grant, so a site's owner can answer *"did the developer I shared this with
    take my database?"* from their own audit log rather than by asking.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        backup_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BackupDownloadGrant | BackupDownloadPreparing | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        backup_id=backup_id,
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
) -> BackupDownloadGrant | BackupDownloadPreparing | Error | None:
    """Mint a time-limited download URL for one of a site's backups.

     Returns a presigned URL the customer's browser fetches **directly from object storage**; the archive
    never passes through the control plane. A site archive is measured in gigabytes, so proxying it
    would make the customer's site size our memory ceiling and hold a request thread for the length of
    the transfer. ⛔ **`POST`, despite reading nothing.** The response body is a bearer credential for
    the whole site — database included — so a `GET` would invite it into browser history, proxy logs and
    shared caches, and the audit row this writes would be created by every prefetch. The grant expires;
    take a new one rather than storing it. A backup that never produced a stored archive is `422`
    (`backup_not_downloadable`) rather than a signature over a key that is not there, which object
    storage would reject seconds later as an opaque `404`. Requires `hosting.backup.export` — or
    `hosting.backup.manage`, which every holder of the old gate still has — and never `sites.view`:
    reading a tenant's database out is never a viewer's. A per-site *editor* holds
    `hosting.backup.export`, which is how `zinnector pull` brings the site down for local development —
    files **and** database — without being able to restore. The `site.backup.exported` audit row records
    `has_database` (three states; `null` is *not recorded*, never *no*) and whether the caller holds the
    site through a per-site grant, so a site's owner can answer *"did the developer I shared this with
    take my database?"* from their own audit log rather than by asking.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        backup_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BackupDownloadGrant | BackupDownloadPreparing | Error
    """

    return sync_detailed(
        site_id=site_id,
        backup_id=backup_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    backup_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[BackupDownloadGrant | BackupDownloadPreparing | Error]:
    """Mint a time-limited download URL for one of a site's backups.

     Returns a presigned URL the customer's browser fetches **directly from object storage**; the archive
    never passes through the control plane. A site archive is measured in gigabytes, so proxying it
    would make the customer's site size our memory ceiling and hold a request thread for the length of
    the transfer. ⛔ **`POST`, despite reading nothing.** The response body is a bearer credential for
    the whole site — database included — so a `GET` would invite it into browser history, proxy logs and
    shared caches, and the audit row this writes would be created by every prefetch. The grant expires;
    take a new one rather than storing it. A backup that never produced a stored archive is `422`
    (`backup_not_downloadable`) rather than a signature over a key that is not there, which object
    storage would reject seconds later as an opaque `404`. Requires `hosting.backup.export` — or
    `hosting.backup.manage`, which every holder of the old gate still has — and never `sites.view`:
    reading a tenant's database out is never a viewer's. A per-site *editor* holds
    `hosting.backup.export`, which is how `zinnector pull` brings the site down for local development —
    files **and** database — without being able to restore. The `site.backup.exported` audit row records
    `has_database` (three states; `null` is *not recorded*, never *no*) and whether the caller holds the
    site through a per-site grant, so a site's owner can answer *"did the developer I shared this with
    take my database?"* from their own audit log rather than by asking.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        backup_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BackupDownloadGrant | BackupDownloadPreparing | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        backup_id=backup_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    backup_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> BackupDownloadGrant | BackupDownloadPreparing | Error | None:
    """Mint a time-limited download URL for one of a site's backups.

     Returns a presigned URL the customer's browser fetches **directly from object storage**; the archive
    never passes through the control plane. A site archive is measured in gigabytes, so proxying it
    would make the customer's site size our memory ceiling and hold a request thread for the length of
    the transfer. ⛔ **`POST`, despite reading nothing.** The response body is a bearer credential for
    the whole site — database included — so a `GET` would invite it into browser history, proxy logs and
    shared caches, and the audit row this writes would be created by every prefetch. The grant expires;
    take a new one rather than storing it. A backup that never produced a stored archive is `422`
    (`backup_not_downloadable`) rather than a signature over a key that is not there, which object
    storage would reject seconds later as an opaque `404`. Requires `hosting.backup.export` — or
    `hosting.backup.manage`, which every holder of the old gate still has — and never `sites.view`:
    reading a tenant's database out is never a viewer's. A per-site *editor* holds
    `hosting.backup.export`, which is how `zinnector pull` brings the site down for local development —
    files **and** database — without being able to restore. The `site.backup.exported` audit row records
    `has_database` (three states; `null` is *not recorded*, never *no*) and whether the caller holds the
    site through a per-site grant, so a site's owner can answer *"did the developer I shared this with
    take my database?"* from their own audit log rather than by asking.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        backup_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BackupDownloadGrant | BackupDownloadPreparing | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            backup_id=backup_id,
            client=client,
        )
    ).parsed
