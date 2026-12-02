from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.act_on_site_integrity_finding_action import ActOnSiteIntegrityFindingAction
from ...models.error import Error
from ...models.site_integrity_finding import SiteIntegrityFinding
from ...types import Response


def _get_kwargs(
    finding_id: UUID,
    action: ActOnSiteIntegrityFindingAction,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/plugin-guard/integrity/{finding_id}/{action}".format(
            finding_id=quote(str(finding_id), safe=""),
            action=quote(str(action), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteIntegrityFinding | None:
    if response.status_code == 200:
        response_200 = SiteIntegrityFinding.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = SiteIntegrityFinding.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteIntegrityFinding]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    finding_id: UUID,
    action: ActOnSiteIntegrityFindingAction,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteIntegrityFinding]:
    """Repair a site integrity finding now (202), dismiss it, undo its deep clean or restore its pre-repair
    backup (202; staff, audit-logged).

     `undo` puts back the files and database backup the finding's deep clean took
    (`detail.deep_clean.backup_dir`); a finding without one answers 409. `restore_backup` puts back the
    backup taken before the finding's automatic repair (`detail.pre_repair_backup.backup_dir`: the core
    files, or the database); the live copy it replaces is kept beside the backup, and the outcome is
    recorded as `detail.pre_repair_restore`. A finding without one answers 409
    (`refusal.pluginGuard.noPreRepairBackup`).

    Args:
        finding_id (UUID):
        action (ActOnSiteIntegrityFindingAction):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteIntegrityFinding]
    """

    kwargs = _get_kwargs(
        finding_id=finding_id,
        action=action,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    finding_id: UUID,
    action: ActOnSiteIntegrityFindingAction,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteIntegrityFinding | None:
    """Repair a site integrity finding now (202), dismiss it, undo its deep clean or restore its pre-repair
    backup (202; staff, audit-logged).

     `undo` puts back the files and database backup the finding's deep clean took
    (`detail.deep_clean.backup_dir`); a finding without one answers 409. `restore_backup` puts back the
    backup taken before the finding's automatic repair (`detail.pre_repair_backup.backup_dir`: the core
    files, or the database); the live copy it replaces is kept beside the backup, and the outcome is
    recorded as `detail.pre_repair_restore`. A finding without one answers 409
    (`refusal.pluginGuard.noPreRepairBackup`).

    Args:
        finding_id (UUID):
        action (ActOnSiteIntegrityFindingAction):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteIntegrityFinding
    """

    return sync_detailed(
        finding_id=finding_id,
        action=action,
        client=client,
    ).parsed


async def asyncio_detailed(
    finding_id: UUID,
    action: ActOnSiteIntegrityFindingAction,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteIntegrityFinding]:
    """Repair a site integrity finding now (202), dismiss it, undo its deep clean or restore its pre-repair
    backup (202; staff, audit-logged).

     `undo` puts back the files and database backup the finding's deep clean took
    (`detail.deep_clean.backup_dir`); a finding without one answers 409. `restore_backup` puts back the
    backup taken before the finding's automatic repair (`detail.pre_repair_backup.backup_dir`: the core
    files, or the database); the live copy it replaces is kept beside the backup, and the outcome is
    recorded as `detail.pre_repair_restore`. A finding without one answers 409
    (`refusal.pluginGuard.noPreRepairBackup`).

    Args:
        finding_id (UUID):
        action (ActOnSiteIntegrityFindingAction):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteIntegrityFinding]
    """

    kwargs = _get_kwargs(
        finding_id=finding_id,
        action=action,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    finding_id: UUID,
    action: ActOnSiteIntegrityFindingAction,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteIntegrityFinding | None:
    """Repair a site integrity finding now (202), dismiss it, undo its deep clean or restore its pre-repair
    backup (202; staff, audit-logged).

     `undo` puts back the files and database backup the finding's deep clean took
    (`detail.deep_clean.backup_dir`); a finding without one answers 409. `restore_backup` puts back the
    backup taken before the finding's automatic repair (`detail.pre_repair_backup.backup_dir`: the core
    files, or the database); the live copy it replaces is kept beside the backup, and the outcome is
    recorded as `detail.pre_repair_restore`. A finding without one answers 409
    (`refusal.pluginGuard.noPreRepairBackup`).

    Args:
        finding_id (UUID):
        action (ActOnSiteIntegrityFindingAction):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteIntegrityFinding
    """

    return (
        await asyncio_detailed(
            finding_id=finding_id,
            action=action,
            client=client,
        )
    ).parsed
