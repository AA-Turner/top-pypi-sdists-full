from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_php_hardening import SitePhpHardening
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/sites/{site_id}/php-hardening".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SitePhpHardening | None:
    if response.status_code == 200:
        response_200 = SitePhpHardening.from_dict(response.json())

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
) -> Response[Error | SitePhpHardening]:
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
) -> Response[Error | SitePhpHardening]:
    """Whether snuffleupagus runtime hardening is on for this site.

     Runtime hardening blocks the function-and-argument combinations exploits use, inside PHP itself,
    without touching the site's code — an uploaded `shell.php`, a `mail()` fifth argument carrying `-X`,
    an `LD_PRELOAD` set from userland.

    It is **on for every site** (owner ruling 2026-08-25, `docs/204` §6a). This endpoint and its `POST`
    are the per-site exception, and they exist because the same ruling attaches a condition: *"It is
    also the one extension here that can break a legitimate site if misconfigured. It gets a staged
    rollout with a per-site kill switch, not a flag flip."*

    `disabledReason`, `disabledBy` and `disabledAt` are populated only while it is off. An exemption
    with no provenance is one nobody can ever safely retire, because nobody knows what it was in the way
    of.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePhpHardening]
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
    client: AuthenticatedClient,
) -> Error | SitePhpHardening | None:
    """Whether snuffleupagus runtime hardening is on for this site.

     Runtime hardening blocks the function-and-argument combinations exploits use, inside PHP itself,
    without touching the site's code — an uploaded `shell.php`, a `mail()` fifth argument carrying `-X`,
    an `LD_PRELOAD` set from userland.

    It is **on for every site** (owner ruling 2026-08-25, `docs/204` §6a). This endpoint and its `POST`
    are the per-site exception, and they exist because the same ruling attaches a condition: *"It is
    also the one extension here that can break a legitimate site if misconfigured. It gets a staged
    rollout with a per-site kill switch, not a flag flip."*

    `disabledReason`, `disabledBy` and `disabledAt` are populated only while it is off. An exemption
    with no provenance is one nobody can ever safely retire, because nobody knows what it was in the way
    of.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePhpHardening
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient,
) -> Response[Error | SitePhpHardening]:
    """Whether snuffleupagus runtime hardening is on for this site.

     Runtime hardening blocks the function-and-argument combinations exploits use, inside PHP itself,
    without touching the site's code — an uploaded `shell.php`, a `mail()` fifth argument carrying `-X`,
    an `LD_PRELOAD` set from userland.

    It is **on for every site** (owner ruling 2026-08-25, `docs/204` §6a). This endpoint and its `POST`
    are the per-site exception, and they exist because the same ruling attaches a condition: *"It is
    also the one extension here that can break a legitimate site if misconfigured. It gets a staged
    rollout with a per-site kill switch, not a flag flip."*

    `disabledReason`, `disabledBy` and `disabledAt` are populated only while it is off. An exemption
    with no provenance is one nobody can ever safely retire, because nobody knows what it was in the way
    of.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePhpHardening]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient,
) -> Error | SitePhpHardening | None:
    """Whether snuffleupagus runtime hardening is on for this site.

     Runtime hardening blocks the function-and-argument combinations exploits use, inside PHP itself,
    without touching the site's code — an uploaded `shell.php`, a `mail()` fifth argument carrying `-X`,
    an `LD_PRELOAD` set from userland.

    It is **on for every site** (owner ruling 2026-08-25, `docs/204` §6a). This endpoint and its `POST`
    are the per-site exception, and they exist because the same ruling attaches a condition: *"It is
    also the one extension here that can break a legitimate site if misconfigured. It gets a staged
    rollout with a per-site kill switch, not a flag flip."*

    `disabledReason`, `disabledBy` and `disabledAt` are populated only while it is off. An exemption
    with no provenance is one nobody can ever safely retire, because nobody knows what it was in the way
    of.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePhpHardening
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
