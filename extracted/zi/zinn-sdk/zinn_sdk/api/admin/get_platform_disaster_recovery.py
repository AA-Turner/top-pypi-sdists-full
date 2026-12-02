from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_platform_disaster_recovery_response_200 import GetPlatformDisasterRecoveryResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/platform/disaster-recovery",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetPlatformDisasterRecoveryResponse200 | None:
    if response.status_code == 200:
        response_200 = GetPlatformDisasterRecoveryResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetPlatformDisasterRecoveryResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetPlatformDisasterRecoveryResponse200]:
    """Freshness of every backup, the off-site copy, the escrow and the restore drills (staff).

     V1's `/admin/dr/` for V2 (owner D29, `docs/957` §6). One row per thing that must be fresh for the
    platform to be recoverable: the Postgres base backup and WAL, the Vault and etcd snapshots, each
    mail-store export, the frontend export, customer site backups, the off-site replica on the Hetzner
    Storage Box (its own status files AND, read independently, the newest Vault snapshot actually on the
    box), the DR escrow, and the last run of every restore drill with its measured RTO and RPO. Requires
    staff + `platform.observability.read`.

    **Read from the artefacts, never from the jobs.** R2 and the Storage Box are read with READ-ONLY
    credentials; a job that reported success and stored nothing shows as stale. Computed at most every
    five minutes across all pods.

    **`available: false` is not "all healthy"** — it means the read credential is not configured, and
    `ZinnDrStatusBlind` pages on it. An unreadable row is unhealthy. Read-only: drills and the escrow
    run from the dev box; a restore is a runbook act.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetPlatformDisasterRecoveryResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetPlatformDisasterRecoveryResponse200 | None:
    """Freshness of every backup, the off-site copy, the escrow and the restore drills (staff).

     V1's `/admin/dr/` for V2 (owner D29, `docs/957` §6). One row per thing that must be fresh for the
    platform to be recoverable: the Postgres base backup and WAL, the Vault and etcd snapshots, each
    mail-store export, the frontend export, customer site backups, the off-site replica on the Hetzner
    Storage Box (its own status files AND, read independently, the newest Vault snapshot actually on the
    box), the DR escrow, and the last run of every restore drill with its measured RTO and RPO. Requires
    staff + `platform.observability.read`.

    **Read from the artefacts, never from the jobs.** R2 and the Storage Box are read with READ-ONLY
    credentials; a job that reported success and stored nothing shows as stale. Computed at most every
    five minutes across all pods.

    **`available: false` is not "all healthy"** — it means the read credential is not configured, and
    `ZinnDrStatusBlind` pages on it. An unreadable row is unhealthy. Read-only: drills and the escrow
    run from the dev box; a restore is a runbook act.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetPlatformDisasterRecoveryResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetPlatformDisasterRecoveryResponse200]:
    """Freshness of every backup, the off-site copy, the escrow and the restore drills (staff).

     V1's `/admin/dr/` for V2 (owner D29, `docs/957` §6). One row per thing that must be fresh for the
    platform to be recoverable: the Postgres base backup and WAL, the Vault and etcd snapshots, each
    mail-store export, the frontend export, customer site backups, the off-site replica on the Hetzner
    Storage Box (its own status files AND, read independently, the newest Vault snapshot actually on the
    box), the DR escrow, and the last run of every restore drill with its measured RTO and RPO. Requires
    staff + `platform.observability.read`.

    **Read from the artefacts, never from the jobs.** R2 and the Storage Box are read with READ-ONLY
    credentials; a job that reported success and stored nothing shows as stale. Computed at most every
    five minutes across all pods.

    **`available: false` is not "all healthy"** — it means the read credential is not configured, and
    `ZinnDrStatusBlind` pages on it. An unreadable row is unhealthy. Read-only: drills and the escrow
    run from the dev box; a restore is a runbook act.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetPlatformDisasterRecoveryResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetPlatformDisasterRecoveryResponse200 | None:
    """Freshness of every backup, the off-site copy, the escrow and the restore drills (staff).

     V1's `/admin/dr/` for V2 (owner D29, `docs/957` §6). One row per thing that must be fresh for the
    platform to be recoverable: the Postgres base backup and WAL, the Vault and etcd snapshots, each
    mail-store export, the frontend export, customer site backups, the off-site replica on the Hetzner
    Storage Box (its own status files AND, read independently, the newest Vault snapshot actually on the
    box), the DR escrow, and the last run of every restore drill with its measured RTO and RPO. Requires
    staff + `platform.observability.read`.

    **Read from the artefacts, never from the jobs.** R2 and the Storage Box are read with READ-ONLY
    credentials; a job that reported success and stored nothing shows as stale. Computed at most every
    five minutes across all pods.

    **`available: false` is not "all healthy"** — it means the read credential is not configured, and
    `ZinnDrStatusBlind` pages on it. An unreadable row is unhealthy. Read-only: drills and the escrow
    run from the dev box; a restore is a runbook act.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetPlatformDisasterRecoveryResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
