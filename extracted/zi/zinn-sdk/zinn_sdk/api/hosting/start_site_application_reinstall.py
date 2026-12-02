from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_application_reinstall_request import SiteApplicationReinstallRequest
from ...models.site_application_reinstall_start import SiteApplicationReinstallStart
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteApplicationReinstallRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/application-reinstall".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteApplicationReinstallStart | None:
    if response.status_code == 202:
        response_202 = SiteApplicationReinstallStart.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteApplicationReinstallStart]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient,
    body: SiteApplicationReinstallRequest,
) -> Response[Error | SiteApplicationReinstallStart]:
    """Reinstall an active site's PHP application, after backing it up.

     Rebuilds an `active` PHP application site (any application, not only Moodle) — the door for a site
    whose files are gone, which `retrySiteProvisioning` (failed or pending sites only) cannot reach. The
    site's domain must be typed in `confirm_domain`.

    **The database and the files are ALWAYS backed up first** into a root-only store on the server, read
    back (every table in the dump, the archive passes `gzip -t`), and only then cleared. `keep_database`
    lays down fresh files and reconnects them to the existing tables; `fresh` also clears the
    application's data directory and tables and installs from nothing. The request is queued through the
    transactional outbox and a consumer starts the Temporal workflow (one per site, so a press while one
    is running is absorbed by it): a workflow-engine outage delays a reinstall and never fails this
    request. The moment it is queued this answers `202`; follow it on the `GET`. With `keep_database`
    Moodle's own non-interactive upgrade then brings the kept database up to the new release. Audit-
    logged (`site.application.reinstall_requested`, then `site.application.reinstalled` or
    `site.application.reinstall_failed`). Requires `sites.view` and `hosting.deploy.manage`.

    `422` with a refusal key: `refusal.sites.reinstallConfirmMismatch`, `reinstallNotActive`,
    `reinstallNotPhpApp`, `reinstallNoApplication`, `reinstallNotOnFleet`,
    `reinstallKeepDatabaseUnsupported`, `reinstallBadMode`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteApplicationReinstallRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteApplicationReinstallStart]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient,
    body: SiteApplicationReinstallRequest,
) -> Error | SiteApplicationReinstallStart | None:
    """Reinstall an active site's PHP application, after backing it up.

     Rebuilds an `active` PHP application site (any application, not only Moodle) — the door for a site
    whose files are gone, which `retrySiteProvisioning` (failed or pending sites only) cannot reach. The
    site's domain must be typed in `confirm_domain`.

    **The database and the files are ALWAYS backed up first** into a root-only store on the server, read
    back (every table in the dump, the archive passes `gzip -t`), and only then cleared. `keep_database`
    lays down fresh files and reconnects them to the existing tables; `fresh` also clears the
    application's data directory and tables and installs from nothing. The request is queued through the
    transactional outbox and a consumer starts the Temporal workflow (one per site, so a press while one
    is running is absorbed by it): a workflow-engine outage delays a reinstall and never fails this
    request. The moment it is queued this answers `202`; follow it on the `GET`. With `keep_database`
    Moodle's own non-interactive upgrade then brings the kept database up to the new release. Audit-
    logged (`site.application.reinstall_requested`, then `site.application.reinstalled` or
    `site.application.reinstall_failed`). Requires `sites.view` and `hosting.deploy.manage`.

    `422` with a refusal key: `refusal.sites.reinstallConfirmMismatch`, `reinstallNotActive`,
    `reinstallNotPhpApp`, `reinstallNoApplication`, `reinstallNotOnFleet`,
    `reinstallKeepDatabaseUnsupported`, `reinstallBadMode`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteApplicationReinstallRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteApplicationReinstallStart
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient,
    body: SiteApplicationReinstallRequest,
) -> Response[Error | SiteApplicationReinstallStart]:
    """Reinstall an active site's PHP application, after backing it up.

     Rebuilds an `active` PHP application site (any application, not only Moodle) — the door for a site
    whose files are gone, which `retrySiteProvisioning` (failed or pending sites only) cannot reach. The
    site's domain must be typed in `confirm_domain`.

    **The database and the files are ALWAYS backed up first** into a root-only store on the server, read
    back (every table in the dump, the archive passes `gzip -t`), and only then cleared. `keep_database`
    lays down fresh files and reconnects them to the existing tables; `fresh` also clears the
    application's data directory and tables and installs from nothing. The request is queued through the
    transactional outbox and a consumer starts the Temporal workflow (one per site, so a press while one
    is running is absorbed by it): a workflow-engine outage delays a reinstall and never fails this
    request. The moment it is queued this answers `202`; follow it on the `GET`. With `keep_database`
    Moodle's own non-interactive upgrade then brings the kept database up to the new release. Audit-
    logged (`site.application.reinstall_requested`, then `site.application.reinstalled` or
    `site.application.reinstall_failed`). Requires `sites.view` and `hosting.deploy.manage`.

    `422` with a refusal key: `refusal.sites.reinstallConfirmMismatch`, `reinstallNotActive`,
    `reinstallNotPhpApp`, `reinstallNoApplication`, `reinstallNotOnFleet`,
    `reinstallKeepDatabaseUnsupported`, `reinstallBadMode`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteApplicationReinstallRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteApplicationReinstallStart]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient,
    body: SiteApplicationReinstallRequest,
) -> Error | SiteApplicationReinstallStart | None:
    """Reinstall an active site's PHP application, after backing it up.

     Rebuilds an `active` PHP application site (any application, not only Moodle) — the door for a site
    whose files are gone, which `retrySiteProvisioning` (failed or pending sites only) cannot reach. The
    site's domain must be typed in `confirm_domain`.

    **The database and the files are ALWAYS backed up first** into a root-only store on the server, read
    back (every table in the dump, the archive passes `gzip -t`), and only then cleared. `keep_database`
    lays down fresh files and reconnects them to the existing tables; `fresh` also clears the
    application's data directory and tables and installs from nothing. The request is queued through the
    transactional outbox and a consumer starts the Temporal workflow (one per site, so a press while one
    is running is absorbed by it): a workflow-engine outage delays a reinstall and never fails this
    request. The moment it is queued this answers `202`; follow it on the `GET`. With `keep_database`
    Moodle's own non-interactive upgrade then brings the kept database up to the new release. Audit-
    logged (`site.application.reinstall_requested`, then `site.application.reinstalled` or
    `site.application.reinstall_failed`). Requires `sites.view` and `hosting.deploy.manage`.

    `422` with a refusal key: `refusal.sites.reinstallConfirmMismatch`, `reinstallNotActive`,
    `reinstallNotPhpApp`, `reinstallNoApplication`, `reinstallNotOnFleet`,
    `reinstallKeepDatabaseUnsupported`, `reinstallBadMode`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteApplicationReinstallRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteApplicationReinstallStart
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
