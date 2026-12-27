from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.put_site_backup_preferences_body import PutSiteBackupPreferencesBody
from ...models.site_backup_preferences import SiteBackupPreferences
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: PutSiteBackupPreferencesBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/backup-preferences".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteBackupPreferences | None:
    if response.status_code == 200:
        response_200 = SiteBackupPreferences.from_dict(response.json())

        return response_200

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
) -> Response[Error | SiteBackupPreferences]:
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
    body: PutSiteBackupPreferencesBody,
) -> Response[Error | SiteBackupPreferences]:
    """Set when a site's nightly backup starts and which extra folders it leaves out.

     Replaces both settings. With `backup_hour_utc` 0-23 the daily backup starts within that UTC hour
    every day; null returns to the platform schedule. `extra_excludes` are home-relative folders; the
    website folder itself is refused with 422. Audited as `site.backup_preferences.update`. Requires
    `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PutSiteBackupPreferencesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBackupPreferences]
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
    body: PutSiteBackupPreferencesBody,
) -> Error | SiteBackupPreferences | None:
    """Set when a site's nightly backup starts and which extra folders it leaves out.

     Replaces both settings. With `backup_hour_utc` 0-23 the daily backup starts within that UTC hour
    every day; null returns to the platform schedule. `extra_excludes` are home-relative folders; the
    website folder itself is refused with 422. Audited as `site.backup_preferences.update`. Requires
    `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PutSiteBackupPreferencesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBackupPreferences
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
    body: PutSiteBackupPreferencesBody,
) -> Response[Error | SiteBackupPreferences]:
    """Set when a site's nightly backup starts and which extra folders it leaves out.

     Replaces both settings. With `backup_hour_utc` 0-23 the daily backup starts within that UTC hour
    every day; null returns to the platform schedule. `extra_excludes` are home-relative folders; the
    website folder itself is refused with 422. Audited as `site.backup_preferences.update`. Requires
    `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PutSiteBackupPreferencesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBackupPreferences]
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
    body: PutSiteBackupPreferencesBody,
) -> Error | SiteBackupPreferences | None:
    """Set when a site's nightly backup starts and which extra folders it leaves out.

     Replaces both settings. With `backup_hour_utc` 0-23 the daily backup starts within that UTC hour
    every day; null returns to the platform schedule. `extra_excludes` are home-relative folders; the
    website folder itself is refused with 422. Audited as `site.backup_preferences.update`. Requires
    `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PutSiteBackupPreferencesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBackupPreferences
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
