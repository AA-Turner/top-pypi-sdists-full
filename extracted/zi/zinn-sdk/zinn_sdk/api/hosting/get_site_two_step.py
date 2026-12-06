from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_two_step import SiteTwoStep
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/two-step".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteTwoStep | None:
    if response.status_code == 200:
        response_200 = SiteTwoStep.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SiteTwoStep]:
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
) -> Response[Error | SiteTwoStep]:
    """Get whether two-step sign-in is on for a WordPress site, and where a change is.

     BUILD-PANEL r197. After the password, the site's WordPress sign-in asks for a six-digit code from an
    authenticator app (RFC 6238), or a one-time recovery code. Each user sets it up on their own
    WordPress profile page; their secret and recovery codes stay on the site and never reach the
    platform. `enabled` is what was last asked for; `status` is what the site has (`active` once the
    site read back the same plugin and setting). `admins_required` makes every administrator set it up
    before using wp-admin. `enrolled_users` is how many of the site's users have set it up (read back
    from the site; `null` before the first read). `busy` while a change is running; `step` is where it
    is (`queued`, `site`, then `idle`). `stale` when a change has not finished 15 minutes after it was
    asked for. `error_code` is a code the console words (`readonly`, `not_supported`, `no_answer`,
    `failed`), never an English sentence. `available` is `false` for a site that cannot carry it (not
    WordPress, or not on one of our servers).

    `404` for a site that is not the caller's. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTwoStep]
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
) -> Error | SiteTwoStep | None:
    """Get whether two-step sign-in is on for a WordPress site, and where a change is.

     BUILD-PANEL r197. After the password, the site's WordPress sign-in asks for a six-digit code from an
    authenticator app (RFC 6238), or a one-time recovery code. Each user sets it up on their own
    WordPress profile page; their secret and recovery codes stay on the site and never reach the
    platform. `enabled` is what was last asked for; `status` is what the site has (`active` once the
    site read back the same plugin and setting). `admins_required` makes every administrator set it up
    before using wp-admin. `enrolled_users` is how many of the site's users have set it up (read back
    from the site; `null` before the first read). `busy` while a change is running; `step` is where it
    is (`queued`, `site`, then `idle`). `stale` when a change has not finished 15 minutes after it was
    asked for. `error_code` is a code the console words (`readonly`, `not_supported`, `no_answer`,
    `failed`), never an English sentence. `available` is `false` for a site that cannot carry it (not
    WordPress, or not on one of our servers).

    `404` for a site that is not the caller's. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTwoStep
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteTwoStep]:
    """Get whether two-step sign-in is on for a WordPress site, and where a change is.

     BUILD-PANEL r197. After the password, the site's WordPress sign-in asks for a six-digit code from an
    authenticator app (RFC 6238), or a one-time recovery code. Each user sets it up on their own
    WordPress profile page; their secret and recovery codes stay on the site and never reach the
    platform. `enabled` is what was last asked for; `status` is what the site has (`active` once the
    site read back the same plugin and setting). `admins_required` makes every administrator set it up
    before using wp-admin. `enrolled_users` is how many of the site's users have set it up (read back
    from the site; `null` before the first read). `busy` while a change is running; `step` is where it
    is (`queued`, `site`, then `idle`). `stale` when a change has not finished 15 minutes after it was
    asked for. `error_code` is a code the console words (`readonly`, `not_supported`, `no_answer`,
    `failed`), never an English sentence. `available` is `false` for a site that cannot carry it (not
    WordPress, or not on one of our servers).

    `404` for a site that is not the caller's. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTwoStep]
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
) -> Error | SiteTwoStep | None:
    """Get whether two-step sign-in is on for a WordPress site, and where a change is.

     BUILD-PANEL r197. After the password, the site's WordPress sign-in asks for a six-digit code from an
    authenticator app (RFC 6238), or a one-time recovery code. Each user sets it up on their own
    WordPress profile page; their secret and recovery codes stay on the site and never reach the
    platform. `enabled` is what was last asked for; `status` is what the site has (`active` once the
    site read back the same plugin and setting). `admins_required` makes every administrator set it up
    before using wp-admin. `enrolled_users` is how many of the site's users have set it up (read back
    from the site; `null` before the first read). `busy` while a change is running; `step` is where it
    is (`queued`, `site`, then `idle`). `stale` when a change has not finished 15 minutes after it was
    asked for. `error_code` is a code the console words (`readonly`, `not_supported`, `no_answer`,
    `failed`), never an English sentence. `available` is `false` for a site that cannot carry it (not
    WordPress, or not on one of our servers).

    `404` for a site that is not the caller's. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTwoStep
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
