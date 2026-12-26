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
        "url": "/v1/sites/{site_id}/migrations/{migration_id}/cutover".format(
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
    """Re-sync the mail that arrived during the move.

     Runs the **mail delta**, and it is the control that makes mail survive a migration. Mail keeps
    arriving at the old host while we copy, so the sequence is: full sync → the customer moves their MX
    → this. The delta asks the source only for messages above each mailbox's high-water UID, which is
    what stops a second pass duplicating an inbox.

    Only a job in `awaiting_cutover` may be cut over (422 `migration_not_awaiting_cutover` otherwise):
    running it earlier would re-read the whole estate, and running it on a finished job would reopen a
    session on a server the customer may already have cancelled. A website-only migration is **refused**
    rather than accepted as a no-op (422 `migration_has_no_mail`) — a control that reports success and
    does nothing is how a customer concludes their mail moved when it did not.

    One exception: a **completed** website-only migration whose domain still points at the old server
    because it publishes no MX record. Its email follows the web address, so we do not switch the
    address ourselves; this call does it. Requires `hosting.import.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        migration_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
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
    """Re-sync the mail that arrived during the move.

     Runs the **mail delta**, and it is the control that makes mail survive a migration. Mail keeps
    arriving at the old host while we copy, so the sequence is: full sync → the customer moves their MX
    → this. The delta asks the source only for messages above each mailbox's high-water UID, which is
    what stops a second pass duplicating an inbox.

    Only a job in `awaiting_cutover` may be cut over (422 `migration_not_awaiting_cutover` otherwise):
    running it earlier would re-read the whole estate, and running it on a finished job would reopen a
    session on a server the customer may already have cancelled. A website-only migration is **refused**
    rather than accepted as a no-op (422 `migration_has_no_mail`) — a control that reports success and
    does nothing is how a customer concludes their mail moved when it did not.

    One exception: a **completed** website-only migration whose domain still points at the old server
    because it publishes no MX record. Its email follows the web address, so we do not switch the
    address ourselves; this call does it. Requires `hosting.import.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        migration_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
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
    """Re-sync the mail that arrived during the move.

     Runs the **mail delta**, and it is the control that makes mail survive a migration. Mail keeps
    arriving at the old host while we copy, so the sequence is: full sync → the customer moves their MX
    → this. The delta asks the source only for messages above each mailbox's high-water UID, which is
    what stops a second pass duplicating an inbox.

    Only a job in `awaiting_cutover` may be cut over (422 `migration_not_awaiting_cutover` otherwise):
    running it earlier would re-read the whole estate, and running it on a finished job would reopen a
    session on a server the customer may already have cancelled. A website-only migration is **refused**
    rather than accepted as a no-op (422 `migration_has_no_mail`) — a control that reports success and
    does nothing is how a customer concludes their mail moved when it did not.

    One exception: a **completed** website-only migration whose domain still points at the old server
    because it publishes no MX record. Its email follows the web address, so we do not switch the
    address ourselves; this call does it. Requires `hosting.import.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        migration_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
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
    """Re-sync the mail that arrived during the move.

     Runs the **mail delta**, and it is the control that makes mail survive a migration. Mail keeps
    arriving at the old host while we copy, so the sequence is: full sync → the customer moves their MX
    → this. The delta asks the source only for messages above each mailbox's high-water UID, which is
    what stops a second pass duplicating an inbox.

    Only a job in `awaiting_cutover` may be cut over (422 `migration_not_awaiting_cutover` otherwise):
    running it earlier would re-read the whole estate, and running it on a finished job would reopen a
    session on a server the customer may already have cancelled. A website-only migration is **refused**
    rather than accepted as a no-op (422 `migration_has_no_mail`) — a control that reports success and
    does nothing is how a customer concludes their mail moved when it did not.

    One exception: a **completed** website-only migration whose domain still points at the old server
    because it publishes no MX record. Its email follows the web address, so we do not switch the
    address ourselves; this call does it. Requires `hosting.import.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        migration_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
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
