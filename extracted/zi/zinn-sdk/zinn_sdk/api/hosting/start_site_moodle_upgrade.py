from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_moodle_upgrade import SiteMoodleUpgrade
from ...models.start_site_moodle_upgrade_body import StartSiteMoodleUpgradeBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    body: StartSiteMoodleUpgradeBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/moodle-upgrade".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteMoodleUpgrade | None:
    if response.status_code == 202:
        response_202 = SiteMoodleUpgrade.from_dict(response.json())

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
) -> Response[Error | SiteMoodleUpgrade]:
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
    body: StartSiteMoodleUpgradeBody | Unset = UNSET,
) -> Response[Error | SiteMoodleUpgrade]:
    """Start the one-click Moodle upgrade.

     Starts a Temporal workflow that backs up the files and database, switches maintenance mode on,
    installs the offered release, runs Moodle's non-interactive upgrade, and health-checks the site
    (login page, Moodle's environment check, cron). Any failure restores the backup automatically: the
    run ends `rolled_back` and the site is back on the release it had. `target_release` null takes the
    offered release; any other value must equal `available.release`. Refused with `409
    MOODLE_UPGRADE_REFUSED` and a `refusal.moodleUpgrade.*` key (not checked yet, up to date, an upgrade
    already running, a release this server cannot run). Requires `sites.view` and
    `hosting.applications.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StartSiteMoodleUpgradeBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMoodleUpgrade]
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
    client: AuthenticatedClient | Client,
    body: StartSiteMoodleUpgradeBody | Unset = UNSET,
) -> Error | SiteMoodleUpgrade | None:
    """Start the one-click Moodle upgrade.

     Starts a Temporal workflow that backs up the files and database, switches maintenance mode on,
    installs the offered release, runs Moodle's non-interactive upgrade, and health-checks the site
    (login page, Moodle's environment check, cron). Any failure restores the backup automatically: the
    run ends `rolled_back` and the site is back on the release it had. `target_release` null takes the
    offered release; any other value must equal `available.release`. Refused with `409
    MOODLE_UPGRADE_REFUSED` and a `refusal.moodleUpgrade.*` key (not checked yet, up to date, an upgrade
    already running, a release this server cannot run). Requires `sites.view` and
    `hosting.applications.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StartSiteMoodleUpgradeBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMoodleUpgrade
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: StartSiteMoodleUpgradeBody | Unset = UNSET,
) -> Response[Error | SiteMoodleUpgrade]:
    """Start the one-click Moodle upgrade.

     Starts a Temporal workflow that backs up the files and database, switches maintenance mode on,
    installs the offered release, runs Moodle's non-interactive upgrade, and health-checks the site
    (login page, Moodle's environment check, cron). Any failure restores the backup automatically: the
    run ends `rolled_back` and the site is back on the release it had. `target_release` null takes the
    offered release; any other value must equal `available.release`. Refused with `409
    MOODLE_UPGRADE_REFUSED` and a `refusal.moodleUpgrade.*` key (not checked yet, up to date, an upgrade
    already running, a release this server cannot run). Requires `sites.view` and
    `hosting.applications.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StartSiteMoodleUpgradeBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMoodleUpgrade]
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
    client: AuthenticatedClient | Client,
    body: StartSiteMoodleUpgradeBody | Unset = UNSET,
) -> Error | SiteMoodleUpgrade | None:
    """Start the one-click Moodle upgrade.

     Starts a Temporal workflow that backs up the files and database, switches maintenance mode on,
    installs the offered release, runs Moodle's non-interactive upgrade, and health-checks the site
    (login page, Moodle's environment check, cron). Any failure restores the backup automatically: the
    run ends `rolled_back` and the site is back on the release it had. `target_release` null takes the
    offered release; any other value must equal `available.release`. Refused with `409
    MOODLE_UPGRADE_REFUSED` and a `refusal.moodleUpgrade.*` key (not checked yet, up to date, an upgrade
    already running, a release this server cannot run). Requires `sites.view` and
    `hosting.applications.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StartSiteMoodleUpgradeBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMoodleUpgrade
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
