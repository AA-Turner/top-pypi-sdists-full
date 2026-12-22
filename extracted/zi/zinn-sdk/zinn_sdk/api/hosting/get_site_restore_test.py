from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_restore_test import SiteRestoreTest
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/restore-test".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteRestoreTest | None:
    if response.status_code == 200:
        response_200 = SiteRestoreTest.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteRestoreTest]:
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
) -> Response[Error | SiteRestoreTest]:
    """Read the weekly restore tests of a site's backups.

     Once a week the platform restores the site's newest stored full backup into a throwaway scratch
    area, checks the files and the database dump are really there, and deletes the scratch copy. The
    live site is never touched. This read returns the latest result and the recent history (newest
    first, at most ten) so a customer can see that their backups restore, not only that they were taken.

    `latest` is `null` until the first test has run (a new site, or one with no stored backup yet).
    `outcome` is `passed`, `failed` or `skipped`; `reason` is a short machine word for a failure or skip
    (for example `no_backup`, `no_files`, `no_tables`) that a client maps to its own sentence. A change
    to `failed` also sends the customer notice `site.restore_test_failed`. Read from our rows only. A
    site the caller cannot see is a 404. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteRestoreTest]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteRestoreTest | None:
    """Read the weekly restore tests of a site's backups.

     Once a week the platform restores the site's newest stored full backup into a throwaway scratch
    area, checks the files and the database dump are really there, and deletes the scratch copy. The
    live site is never touched. This read returns the latest result and the recent history (newest
    first, at most ten) so a customer can see that their backups restore, not only that they were taken.

    `latest` is `null` until the first test has run (a new site, or one with no stored backup yet).
    `outcome` is `passed`, `failed` or `skipped`; `reason` is a short machine word for a failure or skip
    (for example `no_backup`, `no_files`, `no_tables`) that a client maps to its own sentence. A change
    to `failed` also sends the customer notice `site.restore_test_failed`. Read from our rows only. A
    site the caller cannot see is a 404. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteRestoreTest
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteRestoreTest]:
    """Read the weekly restore tests of a site's backups.

     Once a week the platform restores the site's newest stored full backup into a throwaway scratch
    area, checks the files and the database dump are really there, and deletes the scratch copy. The
    live site is never touched. This read returns the latest result and the recent history (newest
    first, at most ten) so a customer can see that their backups restore, not only that they were taken.

    `latest` is `null` until the first test has run (a new site, or one with no stored backup yet).
    `outcome` is `passed`, `failed` or `skipped`; `reason` is a short machine word for a failure or skip
    (for example `no_backup`, `no_files`, `no_tables`) that a client maps to its own sentence. A change
    to `failed` also sends the customer notice `site.restore_test_failed`. Read from our rows only. A
    site the caller cannot see is a 404. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteRestoreTest]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteRestoreTest | None:
    """Read the weekly restore tests of a site's backups.

     Once a week the platform restores the site's newest stored full backup into a throwaway scratch
    area, checks the files and the database dump are really there, and deletes the scratch copy. The
    live site is never touched. This read returns the latest result and the recent history (newest
    first, at most ten) so a customer can see that their backups restore, not only that they were taken.

    `latest` is `null` until the first test has run (a new site, or one with no stored backup yet).
    `outcome` is `passed`, `failed` or `skipped`; `reason` is a short machine word for a failure or skip
    (for example `no_backup`, `no_files`, `no_tables`) that a client maps to its own sentence. A change
    to `failed` also sends the customer notice `site.restore_test_failed`. Read from our rows only. A
    site the caller cannot see is a 404. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteRestoreTest
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
