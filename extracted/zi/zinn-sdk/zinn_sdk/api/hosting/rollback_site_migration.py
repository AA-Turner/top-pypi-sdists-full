from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_migration import SiteMigration
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    migration_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/migrations/{migration_id}/rollback".format(
            site_id=quote(str(site_id), safe=""),
            migration_id=quote(str(migration_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteMigration | None:
    if response.status_code == 202:
        response_202 = SiteMigration.from_dict(response.json())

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
) -> Response[Error | SiteMigration]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    migration_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteMigration]:
    """Put the site back to how it was before this migration.

     Restores the backup taken in the seconds before the migration replaced the site. ⛔ **This overwrites
    the site's live files and database** — with the version from before the migration, which is the
    point, but overwriting all the same: anything the customer has done since is inside the window the
    restore covers.

    Its own route rather than a flag on the detail endpoint, and it does not re-implement the restore —
    it starts the same `SiteRestoreWorkflow` the Backups screen uses, which the weekly restore drill
    already exercises.

    Refused with 422 and a machine `code` when the migration replaced nothing (`nothing_was_replaced`),
    has already been rolled back (`already_rolled_back`), is still running (`migration_not_finished` —
    the answer there is to cancel it), has no usable archive (`no_safety_backup:<state>`,
    `safety_backup_gone`) or is past its 30 days (`window_expired`).

    Requires `hosting.backup.manage` — **not** `hosting.import.manage`. Starting a migration and
    destroying what is on a site now are different powers, and this is the same permission `POST
    /v1/sites/{siteId}/backups/restore` requires for the identical act.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        migration_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMigration]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        migration_id=migration_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    migration_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteMigration | None:
    """Put the site back to how it was before this migration.

     Restores the backup taken in the seconds before the migration replaced the site. ⛔ **This overwrites
    the site's live files and database** — with the version from before the migration, which is the
    point, but overwriting all the same: anything the customer has done since is inside the window the
    restore covers.

    Its own route rather than a flag on the detail endpoint, and it does not re-implement the restore —
    it starts the same `SiteRestoreWorkflow` the Backups screen uses, which the weekly restore drill
    already exercises.

    Refused with 422 and a machine `code` when the migration replaced nothing (`nothing_was_replaced`),
    has already been rolled back (`already_rolled_back`), is still running (`migration_not_finished` —
    the answer there is to cancel it), has no usable archive (`no_safety_backup:<state>`,
    `safety_backup_gone`) or is past its 30 days (`window_expired`).

    Requires `hosting.backup.manage` — **not** `hosting.import.manage`. Starting a migration and
    destroying what is on a site now are different powers, and this is the same permission `POST
    /v1/sites/{siteId}/backups/restore` requires for the identical act.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        migration_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMigration
    """

    return sync_detailed(
        site_id=site_id,
        migration_id=migration_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    migration_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteMigration]:
    """Put the site back to how it was before this migration.

     Restores the backup taken in the seconds before the migration replaced the site. ⛔ **This overwrites
    the site's live files and database** — with the version from before the migration, which is the
    point, but overwriting all the same: anything the customer has done since is inside the window the
    restore covers.

    Its own route rather than a flag on the detail endpoint, and it does not re-implement the restore —
    it starts the same `SiteRestoreWorkflow` the Backups screen uses, which the weekly restore drill
    already exercises.

    Refused with 422 and a machine `code` when the migration replaced nothing (`nothing_was_replaced`),
    has already been rolled back (`already_rolled_back`), is still running (`migration_not_finished` —
    the answer there is to cancel it), has no usable archive (`no_safety_backup:<state>`,
    `safety_backup_gone`) or is past its 30 days (`window_expired`).

    Requires `hosting.backup.manage` — **not** `hosting.import.manage`. Starting a migration and
    destroying what is on a site now are different powers, and this is the same permission `POST
    /v1/sites/{siteId}/backups/restore` requires for the identical act.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        migration_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMigration]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        migration_id=migration_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    migration_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteMigration | None:
    """Put the site back to how it was before this migration.

     Restores the backup taken in the seconds before the migration replaced the site. ⛔ **This overwrites
    the site's live files and database** — with the version from before the migration, which is the
    point, but overwriting all the same: anything the customer has done since is inside the window the
    restore covers.

    Its own route rather than a flag on the detail endpoint, and it does not re-implement the restore —
    it starts the same `SiteRestoreWorkflow` the Backups screen uses, which the weekly restore drill
    already exercises.

    Refused with 422 and a machine `code` when the migration replaced nothing (`nothing_was_replaced`),
    has already been rolled back (`already_rolled_back`), is still running (`migration_not_finished` —
    the answer there is to cancel it), has no usable archive (`no_safety_backup:<state>`,
    `safety_backup_gone`) or is past its 30 days (`window_expired`).

    Requires `hosting.backup.manage` — **not** `hosting.import.manage`. Starting a migration and
    destroying what is on a site now are different powers, and this is the same permission `POST
    /v1/sites/{siteId}/backups/restore` requires for the identical act.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        migration_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMigration
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            migration_id=migration_id,
            client=client,
        )
    ).parsed
