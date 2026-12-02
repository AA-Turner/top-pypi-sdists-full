from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_backup_state import SiteBackupState
from ...models.site_transfer_in_request import SiteTransferInRequest
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteTransferInRequest,
    idempotency_key: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/backups/transfer-in".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteBackupState | None:
    if response.status_code == 202:
        response_202 = SiteBackupState.from_dict(response.json())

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
) -> Response[Error | SiteBackupState]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteTransferInRequest,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | SiteBackupState]:
    """Move an externally hosted site onto Zinn® hosting from a backup we hold.

     ⛔ **Destructive.** Restores a backup taken from a site hosted somewhere else onto `siteId`,
    overwriting that site's live database and files. This is what makes an external-site backup
    subscription a migration path: because we already hold the archive, moving onto our hosting is a
    restore rather than a migration.

    Both sites must belong to the same organisation, `source_site_id` must be a site we do **not** host,
    `siteId` must be an active site we do, and the backup must be a completed full backup. Anything else
    is 422. Requires `hosting.backup.manage` on the destination.

    ⭐ Nothing is sent to the origin host: it is not contacted, nothing there is deleted, and its backup
    connection keeps running. Disconnecting it is a separate, customer-initiated act, so the original
    stays a working fallback until the customer is happy with the copy.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (SiteTransferInRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBackupState]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
        idempotency_key=idempotency_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteTransferInRequest,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | SiteBackupState | None:
    """Move an externally hosted site onto Zinn® hosting from a backup we hold.

     ⛔ **Destructive.** Restores a backup taken from a site hosted somewhere else onto `siteId`,
    overwriting that site's live database and files. This is what makes an external-site backup
    subscription a migration path: because we already hold the archive, moving onto our hosting is a
    restore rather than a migration.

    Both sites must belong to the same organisation, `source_site_id` must be a site we do **not** host,
    `siteId` must be an active site we do, and the backup must be a completed full backup. Anything else
    is 422. Requires `hosting.backup.manage` on the destination.

    ⭐ Nothing is sent to the origin host: it is not contacted, nothing there is deleted, and its backup
    connection keeps running. Disconnecting it is a separate, customer-initiated act, so the original
    stays a working fallback until the customer is happy with the copy.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (SiteTransferInRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBackupState
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
        idempotency_key=idempotency_key,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteTransferInRequest,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | SiteBackupState]:
    """Move an externally hosted site onto Zinn® hosting from a backup we hold.

     ⛔ **Destructive.** Restores a backup taken from a site hosted somewhere else onto `siteId`,
    overwriting that site's live database and files. This is what makes an external-site backup
    subscription a migration path: because we already hold the archive, moving onto our hosting is a
    restore rather than a migration.

    Both sites must belong to the same organisation, `source_site_id` must be a site we do **not** host,
    `siteId` must be an active site we do, and the backup must be a completed full backup. Anything else
    is 422. Requires `hosting.backup.manage` on the destination.

    ⭐ Nothing is sent to the origin host: it is not contacted, nothing there is deleted, and its backup
    connection keeps running. Disconnecting it is a separate, customer-initiated act, so the original
    stays a working fallback until the customer is happy with the copy.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (SiteTransferInRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBackupState]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
        idempotency_key=idempotency_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteTransferInRequest,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | SiteBackupState | None:
    """Move an externally hosted site onto Zinn® hosting from a backup we hold.

     ⛔ **Destructive.** Restores a backup taken from a site hosted somewhere else onto `siteId`,
    overwriting that site's live database and files. This is what makes an external-site backup
    subscription a migration path: because we already hold the archive, moving onto our hosting is a
    restore rather than a migration.

    Both sites must belong to the same organisation, `source_site_id` must be a site we do **not** host,
    `siteId` must be an active site we do, and the backup must be a completed full backup. Anything else
    is 422. Requires `hosting.backup.manage` on the destination.

    ⭐ Nothing is sent to the origin host: it is not contacted, nothing there is deleted, and its backup
    connection keeps running. Disconnecting it is a separate, customer-initiated act, so the original
    stays a working fallback until the customer is happy with the copy.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (SiteTransferInRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBackupState
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
            idempotency_key=idempotency_key,
        )
    ).parsed
