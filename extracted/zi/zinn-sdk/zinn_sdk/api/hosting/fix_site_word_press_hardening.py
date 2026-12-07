from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.fix_site_word_press_hardening_check import FixSiteWordPressHardeningCheck
from ...models.site_word_press_hardening import SiteWordPressHardening
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    check: FixSiteWordPressHardeningCheck,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/wordpress/hardening/{check}".format(
            site_id=quote(str(site_id), safe=""),
            check=quote(str(check), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteWordPressHardening | None:
    if response.status_code == 200:
        response_200 = SiteWordPressHardening.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteWordPressHardening]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    check: FixSiteWordPressHardeningCheck,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteWordPressHardening]:
    """Apply the one-click fix for one hardening check.

     Writes the fix (`DISALLOW_FILE_EDIT`, `WP_DEBUG` off, `FORCE_SSL_ADMIN`, or fresh secret keys with
    `wp config shuffle-salts`, which signs every user out; pingbacks off via the `default_pingback_flag`
    and `default_ping_status` options), then **confirms it by re-reading the site**, and audit-logs
    `wordpress.hardening.<check>`. The firewall measures (`xmlrpc_blocked`, `author_scans_blocked`,
    `bot_protection`, `info_files_blocked`) switch a rule set on the site's firewall row instead
    (P3-070). `force_ssl_admin` is refused while the site address is not HTTPS (it would lock the admin
    out). The response is the whole checklist as re-read.

    ⛔ **Fleet only** — refused where `wp_maintenance` is `false`. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        check (FixSiteWordPressHardeningCheck):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressHardening]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        check=check,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    check: FixSiteWordPressHardeningCheck,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteWordPressHardening | None:
    """Apply the one-click fix for one hardening check.

     Writes the fix (`DISALLOW_FILE_EDIT`, `WP_DEBUG` off, `FORCE_SSL_ADMIN`, or fresh secret keys with
    `wp config shuffle-salts`, which signs every user out; pingbacks off via the `default_pingback_flag`
    and `default_ping_status` options), then **confirms it by re-reading the site**, and audit-logs
    `wordpress.hardening.<check>`. The firewall measures (`xmlrpc_blocked`, `author_scans_blocked`,
    `bot_protection`, `info_files_blocked`) switch a rule set on the site's firewall row instead
    (P3-070). `force_ssl_admin` is refused while the site address is not HTTPS (it would lock the admin
    out). The response is the whole checklist as re-read.

    ⛔ **Fleet only** — refused where `wp_maintenance` is `false`. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        check (FixSiteWordPressHardeningCheck):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressHardening
    """

    return sync_detailed(
        site_id=site_id,
        check=check,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    check: FixSiteWordPressHardeningCheck,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteWordPressHardening]:
    """Apply the one-click fix for one hardening check.

     Writes the fix (`DISALLOW_FILE_EDIT`, `WP_DEBUG` off, `FORCE_SSL_ADMIN`, or fresh secret keys with
    `wp config shuffle-salts`, which signs every user out; pingbacks off via the `default_pingback_flag`
    and `default_ping_status` options), then **confirms it by re-reading the site**, and audit-logs
    `wordpress.hardening.<check>`. The firewall measures (`xmlrpc_blocked`, `author_scans_blocked`,
    `bot_protection`, `info_files_blocked`) switch a rule set on the site's firewall row instead
    (P3-070). `force_ssl_admin` is refused while the site address is not HTTPS (it would lock the admin
    out). The response is the whole checklist as re-read.

    ⛔ **Fleet only** — refused where `wp_maintenance` is `false`. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        check (FixSiteWordPressHardeningCheck):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressHardening]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        check=check,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    check: FixSiteWordPressHardeningCheck,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteWordPressHardening | None:
    """Apply the one-click fix for one hardening check.

     Writes the fix (`DISALLOW_FILE_EDIT`, `WP_DEBUG` off, `FORCE_SSL_ADMIN`, or fresh secret keys with
    `wp config shuffle-salts`, which signs every user out; pingbacks off via the `default_pingback_flag`
    and `default_ping_status` options), then **confirms it by re-reading the site**, and audit-logs
    `wordpress.hardening.<check>`. The firewall measures (`xmlrpc_blocked`, `author_scans_blocked`,
    `bot_protection`, `info_files_blocked`) switch a rule set on the site's firewall row instead
    (P3-070). `force_ssl_admin` is refused while the site address is not HTTPS (it would lock the admin
    out). The response is the whole checklist as re-read.

    ⛔ **Fleet only** — refused where `wp_maintenance` is `false`. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        check (FixSiteWordPressHardeningCheck):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressHardening
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            check=check,
            client=client,
        )
    ).parsed
