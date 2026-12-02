from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_login_check import SiteLoginCheck
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/turnstile".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteLoginCheck | None:
    if response.status_code == 200:
        response_200 = SiteLoginCheck.from_dict(response.json())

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
) -> Response[Error | SiteLoginCheck]:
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
) -> Response[Error | SiteLoginCheck]:
    """Get whether the Turnstile login check is on for a site, and where a change is.

     Q335. The Cloudflare Turnstile check on the site's WordPress login, registration, lost password,
    comment and form pages (V1's method: one widget per site). `enabled` is what was last asked for;
    `status` is what the site has (`active` once the site read back the same plugin, sitekey and secret
    fingerprint). `busy` while a change is running; `step` is where it is (`queued`, `widget`, `site`,
    then `idle`). `stale` when a change has not finished 15 minutes after it was asked for (it never
    started) — the switch can be used again. `error_code` is a code the console words (`readonly`,
    `no_widget`, `not_supported`, `failed`), never an English sentence. `available` is `false` for a
    site that cannot carry the check (not WordPress, or not on one of our servers).

    `404` for a site that is not the caller's. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteLoginCheck]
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
) -> Error | SiteLoginCheck | None:
    """Get whether the Turnstile login check is on for a site, and where a change is.

     Q335. The Cloudflare Turnstile check on the site's WordPress login, registration, lost password,
    comment and form pages (V1's method: one widget per site). `enabled` is what was last asked for;
    `status` is what the site has (`active` once the site read back the same plugin, sitekey and secret
    fingerprint). `busy` while a change is running; `step` is where it is (`queued`, `widget`, `site`,
    then `idle`). `stale` when a change has not finished 15 minutes after it was asked for (it never
    started) — the switch can be used again. `error_code` is a code the console words (`readonly`,
    `no_widget`, `not_supported`, `failed`), never an English sentence. `available` is `false` for a
    site that cannot carry the check (not WordPress, or not on one of our servers).

    `404` for a site that is not the caller's. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteLoginCheck
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteLoginCheck]:
    """Get whether the Turnstile login check is on for a site, and where a change is.

     Q335. The Cloudflare Turnstile check on the site's WordPress login, registration, lost password,
    comment and form pages (V1's method: one widget per site). `enabled` is what was last asked for;
    `status` is what the site has (`active` once the site read back the same plugin, sitekey and secret
    fingerprint). `busy` while a change is running; `step` is where it is (`queued`, `widget`, `site`,
    then `idle`). `stale` when a change has not finished 15 minutes after it was asked for (it never
    started) — the switch can be used again. `error_code` is a code the console words (`readonly`,
    `no_widget`, `not_supported`, `failed`), never an English sentence. `available` is `false` for a
    site that cannot carry the check (not WordPress, or not on one of our servers).

    `404` for a site that is not the caller's. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteLoginCheck]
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
) -> Error | SiteLoginCheck | None:
    """Get whether the Turnstile login check is on for a site, and where a change is.

     Q335. The Cloudflare Turnstile check on the site's WordPress login, registration, lost password,
    comment and form pages (V1's method: one widget per site). `enabled` is what was last asked for;
    `status` is what the site has (`active` once the site read back the same plugin, sitekey and secret
    fingerprint). `busy` while a change is running; `step` is where it is (`queued`, `widget`, `site`,
    then `idle`). `stale` when a change has not finished 15 minutes after it was asked for (it never
    started) — the switch can be used again. `error_code` is a code the console words (`readonly`,
    `no_widget`, `not_supported`, `failed`), never an English sentence. `available` is `false` for a
    site that cannot carry the check (not WordPress, or not on one of our servers).

    `404` for a site that is not the caller's. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteLoginCheck
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
