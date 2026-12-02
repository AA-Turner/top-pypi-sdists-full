from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_migration import SiteMigration
from ...models.site_migration_create import SiteMigrationCreate
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteMigrationCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/migrations".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
    *,
    client: AuthenticatedClient | Client,
    body: SiteMigrationCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | SiteMigration]:
    """Migrate a site in from another host.

     Probes the source, records the job and its per-item rows, then starts a durable workflow that
    resumes rather than restarts — a 5,000-file or 40-mailbox job survives a worker being replaced,
    which matters because a restart would mean a second full read of a stranger's live server. Returns
    `202` with the **new job state**, never a bare acknowledgement.

    Refused up front, while the customer still has their old account, if the source cannot give us the
    mail they asked for (`source_cannot_migrate_mail`) or if any mailbox has no password
    (`mailbox_passwords_required`, with the count in the detail rows) — a migration that moves a website
    and silently loses the mailboxes is worse for the customer than no migration at all. Other refusals
    are 422 with a machine `code`; a site that already has a migration running is 409; a site mid-move
    between our own fleet workers is also 409. If the workflow service or the secret store is
    unavailable the answer is 503 and **no job is written** — an acceptance we cannot honour would leave
    the customer watching a progress bar for ever.

    Requires `hosting.import.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (SiteMigrationCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMigration]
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
    body: SiteMigrationCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | SiteMigration | None:
    """Migrate a site in from another host.

     Probes the source, records the job and its per-item rows, then starts a durable workflow that
    resumes rather than restarts — a 5,000-file or 40-mailbox job survives a worker being replaced,
    which matters because a restart would mean a second full read of a stranger's live server. Returns
    `202` with the **new job state**, never a bare acknowledgement.

    Refused up front, while the customer still has their old account, if the source cannot give us the
    mail they asked for (`source_cannot_migrate_mail`) or if any mailbox has no password
    (`mailbox_passwords_required`, with the count in the detail rows) — a migration that moves a website
    and silently loses the mailboxes is worse for the customer than no migration at all. Other refusals
    are 422 with a machine `code`; a site that already has a migration running is 409; a site mid-move
    between our own fleet workers is also 409. If the workflow service or the secret store is
    unavailable the answer is 503 and **no job is written** — an acceptance we cannot honour would leave
    the customer watching a progress bar for ever.

    Requires `hosting.import.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (SiteMigrationCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMigration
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
    body: SiteMigrationCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | SiteMigration]:
    """Migrate a site in from another host.

     Probes the source, records the job and its per-item rows, then starts a durable workflow that
    resumes rather than restarts — a 5,000-file or 40-mailbox job survives a worker being replaced,
    which matters because a restart would mean a second full read of a stranger's live server. Returns
    `202` with the **new job state**, never a bare acknowledgement.

    Refused up front, while the customer still has their old account, if the source cannot give us the
    mail they asked for (`source_cannot_migrate_mail`) or if any mailbox has no password
    (`mailbox_passwords_required`, with the count in the detail rows) — a migration that moves a website
    and silently loses the mailboxes is worse for the customer than no migration at all. Other refusals
    are 422 with a machine `code`; a site that already has a migration running is 409; a site mid-move
    between our own fleet workers is also 409. If the workflow service or the secret store is
    unavailable the answer is 503 and **no job is written** — an acceptance we cannot honour would leave
    the customer watching a progress bar for ever.

    Requires `hosting.import.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (SiteMigrationCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMigration]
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
    body: SiteMigrationCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | SiteMigration | None:
    """Migrate a site in from another host.

     Probes the source, records the job and its per-item rows, then starts a durable workflow that
    resumes rather than restarts — a 5,000-file or 40-mailbox job survives a worker being replaced,
    which matters because a restart would mean a second full read of a stranger's live server. Returns
    `202` with the **new job state**, never a bare acknowledgement.

    Refused up front, while the customer still has their old account, if the source cannot give us the
    mail they asked for (`source_cannot_migrate_mail`) or if any mailbox has no password
    (`mailbox_passwords_required`, with the count in the detail rows) — a migration that moves a website
    and silently loses the mailboxes is worse for the customer than no migration at all. Other refusals
    are 422 with a machine `code`; a site that already has a migration running is 409; a site mid-move
    between our own fleet workers is also 409. If the workflow service or the secret store is
    unavailable the answer is 503 and **no job is written** — an acceptance we cannot honour would leave
    the customer watching a progress bar for ever.

    Requires `hosting.import.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (SiteMigrationCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMigration
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
            idempotency_key=idempotency_key,
        )
    ).parsed
