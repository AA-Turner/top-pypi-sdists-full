from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.extra_purchase import ExtraPurchase
from ...models.managed_migration_request import ManagedMigrationRequest
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    body: ManagedMigrationRequest | Unset = UNSET,
    idempotency_key: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/migrations/managed-request".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | ExtraPurchase | None:
    if response.status_code == 201:
        response_201 = ExtraPurchase.from_dict(response.json())

        return response_201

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
) -> Response[Error | ExtraPurchase]:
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
    body: ManagedMigrationRequest | Unset = UNSET,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | ExtraPurchase]:
    """Ask our team to migrate this site for you — free, no limit.

     Books a **free** manual migration: our staff move the site for the customer. Migrations are free for
    every customer with no limits, and self-service (`createSiteMigration`, the zinn-migrate plugin
    archive import, cPanel, Plesk, DirectAdmin, FTP/SFTP and SSH sources) is the main, fastest route;
    this is the route when the customer would rather we did it, or a source cannot be automated.

    It records an **`ExtraPurchase`** of the `managed_migration` service at a price of 0 (waived for
    every organization, whatever the catalogue row says), not a migration job: the fulfilment workflow
    raises it to the staff Extras queue, staff are alerted by e-mail and Telegram, and the 72-hour SLA
    clock starts. Returns the purchase, so the client can show its status and SLA due time. There is no
    per-site or per-account limit — a second request is a second job. An environment whose catalogue has
    never been seeded answers 503 rather than 404, because the service exists and is advertised. The
    staff note travels on the purchase.

    ⚠️ Retired for new requests: the one done-for-you offer is now **AI Move** (`requestAiMove`), also
    free. The `managed_migration` catalogue row is kept for history but is not public, so this operation
    answers **503** on live; point a customer at `requestAiMove`. There is no paid ($49) migration
    anywhere: our decision (free, no limits) superseded the 2026-08-10 price.

    ⛔ Send **no credentials** here — the body has nowhere to put them, and staff collect them out of
    band from a human they can verify. Requires `hosting.import.manage`, the same authority as a self-
    service migration: nothing is charged.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (ManagedMigrationRequest | Unset): ⛔ Carries **no credentials, by design**. A staff-
            run migration collects them out of band, from a human who can verify who they are talking
            to; accepting them here would put a stranger's root password into a purchase record that
            outlives the job.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ExtraPurchase]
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
    body: ManagedMigrationRequest | Unset = UNSET,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | ExtraPurchase | None:
    """Ask our team to migrate this site for you — free, no limit.

     Books a **free** manual migration: our staff move the site for the customer. Migrations are free for
    every customer with no limits, and self-service (`createSiteMigration`, the zinn-migrate plugin
    archive import, cPanel, Plesk, DirectAdmin, FTP/SFTP and SSH sources) is the main, fastest route;
    this is the route when the customer would rather we did it, or a source cannot be automated.

    It records an **`ExtraPurchase`** of the `managed_migration` service at a price of 0 (waived for
    every organization, whatever the catalogue row says), not a migration job: the fulfilment workflow
    raises it to the staff Extras queue, staff are alerted by e-mail and Telegram, and the 72-hour SLA
    clock starts. Returns the purchase, so the client can show its status and SLA due time. There is no
    per-site or per-account limit — a second request is a second job. An environment whose catalogue has
    never been seeded answers 503 rather than 404, because the service exists and is advertised. The
    staff note travels on the purchase.

    ⚠️ Retired for new requests: the one done-for-you offer is now **AI Move** (`requestAiMove`), also
    free. The `managed_migration` catalogue row is kept for history but is not public, so this operation
    answers **503** on live; point a customer at `requestAiMove`. There is no paid ($49) migration
    anywhere: our decision (free, no limits) superseded the 2026-08-10 price.

    ⛔ Send **no credentials** here — the body has nowhere to put them, and staff collect them out of
    band from a human they can verify. Requires `hosting.import.manage`, the same authority as a self-
    service migration: nothing is charged.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (ManagedMigrationRequest | Unset): ⛔ Carries **no credentials, by design**. A staff-
            run migration collects them out of band, from a human who can verify who they are talking
            to; accepting them here would put a stranger's root password into a purchase record that
            outlives the job.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ExtraPurchase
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
    body: ManagedMigrationRequest | Unset = UNSET,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | ExtraPurchase]:
    """Ask our team to migrate this site for you — free, no limit.

     Books a **free** manual migration: our staff move the site for the customer. Migrations are free for
    every customer with no limits, and self-service (`createSiteMigration`, the zinn-migrate plugin
    archive import, cPanel, Plesk, DirectAdmin, FTP/SFTP and SSH sources) is the main, fastest route;
    this is the route when the customer would rather we did it, or a source cannot be automated.

    It records an **`ExtraPurchase`** of the `managed_migration` service at a price of 0 (waived for
    every organization, whatever the catalogue row says), not a migration job: the fulfilment workflow
    raises it to the staff Extras queue, staff are alerted by e-mail and Telegram, and the 72-hour SLA
    clock starts. Returns the purchase, so the client can show its status and SLA due time. There is no
    per-site or per-account limit — a second request is a second job. An environment whose catalogue has
    never been seeded answers 503 rather than 404, because the service exists and is advertised. The
    staff note travels on the purchase.

    ⚠️ Retired for new requests: the one done-for-you offer is now **AI Move** (`requestAiMove`), also
    free. The `managed_migration` catalogue row is kept for history but is not public, so this operation
    answers **503** on live; point a customer at `requestAiMove`. There is no paid ($49) migration
    anywhere: our decision (free, no limits) superseded the 2026-08-10 price.

    ⛔ Send **no credentials** here — the body has nowhere to put them, and staff collect them out of
    band from a human they can verify. Requires `hosting.import.manage`, the same authority as a self-
    service migration: nothing is charged.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (ManagedMigrationRequest | Unset): ⛔ Carries **no credentials, by design**. A staff-
            run migration collects them out of band, from a human who can verify who they are talking
            to; accepting them here would put a stranger's root password into a purchase record that
            outlives the job.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ExtraPurchase]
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
    body: ManagedMigrationRequest | Unset = UNSET,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | ExtraPurchase | None:
    """Ask our team to migrate this site for you — free, no limit.

     Books a **free** manual migration: our staff move the site for the customer. Migrations are free for
    every customer with no limits, and self-service (`createSiteMigration`, the zinn-migrate plugin
    archive import, cPanel, Plesk, DirectAdmin, FTP/SFTP and SSH sources) is the main, fastest route;
    this is the route when the customer would rather we did it, or a source cannot be automated.

    It records an **`ExtraPurchase`** of the `managed_migration` service at a price of 0 (waived for
    every organization, whatever the catalogue row says), not a migration job: the fulfilment workflow
    raises it to the staff Extras queue, staff are alerted by e-mail and Telegram, and the 72-hour SLA
    clock starts. Returns the purchase, so the client can show its status and SLA due time. There is no
    per-site or per-account limit — a second request is a second job. An environment whose catalogue has
    never been seeded answers 503 rather than 404, because the service exists and is advertised. The
    staff note travels on the purchase.

    ⚠️ Retired for new requests: the one done-for-you offer is now **AI Move** (`requestAiMove`), also
    free. The `managed_migration` catalogue row is kept for history but is not public, so this operation
    answers **503** on live; point a customer at `requestAiMove`. There is no paid ($49) migration
    anywhere: our decision (free, no limits) superseded the 2026-08-10 price.

    ⛔ Send **no credentials** here — the body has nowhere to put them, and staff collect them out of
    band from a human they can verify. Requires `hosting.import.manage`, the same authority as a self-
    service migration: nothing is charged.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (ManagedMigrationRequest | Unset): ⛔ Carries **no credentials, by design**. A staff-
            run migration collects them out of band, from a human who can verify who they are talking
            to; accepting them here would put a stranger's root password into a purchase record that
            outlives the job.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ExtraPurchase
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
            idempotency_key=idempotency_key,
        )
    ).parsed
