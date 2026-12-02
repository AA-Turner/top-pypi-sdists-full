from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_origin_load import SiteOriginLoad
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/origin-load".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteOriginLoad | None:
    if response.status_code == 200:
        response_200 = SiteOriginLoad.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteOriginLoad]:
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
) -> Response[Error | SiteOriginLoad]:
    """Is this site's server slow to answer, and what kind of request is slow.

     s1014 ORIGINGUARD (docs/1110). Every 5 minutes the engine counts each hosted site's requests that
    took 2 seconds or more at its server over the last 10 minutes, by kind (`own_jobs` — the site's own
    scheduled tasks and our checks; `visitor_ajax`; `admin`; `translated_paths`; `pages`), plus PHP
    entry-process denials (the 508 a full PHP pool answers). `state` is `slow` only when the site was
    over the line on EVERY check for 30 minutes (`watching` before that; `quiet` otherwise), so one busy
    minute never shows. `page_cache_ratio` is the share of guest page views answered from the page
    cache; `edge_hit_ratio` the site's own Cloudflare zone's cache hit rate over a day (null = not
    measured). `checked_at` null means no check has been published; `blind` means the last check could
    not read the logs — neither is "fine". Reads stored state only, never a vendor. RLS-scoped
    (`sites.view`); out-of-scope or unknown is a `404`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteOriginLoad]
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
) -> Error | SiteOriginLoad | None:
    """Is this site's server slow to answer, and what kind of request is slow.

     s1014 ORIGINGUARD (docs/1110). Every 5 minutes the engine counts each hosted site's requests that
    took 2 seconds or more at its server over the last 10 minutes, by kind (`own_jobs` — the site's own
    scheduled tasks and our checks; `visitor_ajax`; `admin`; `translated_paths`; `pages`), plus PHP
    entry-process denials (the 508 a full PHP pool answers). `state` is `slow` only when the site was
    over the line on EVERY check for 30 minutes (`watching` before that; `quiet` otherwise), so one busy
    minute never shows. `page_cache_ratio` is the share of guest page views answered from the page
    cache; `edge_hit_ratio` the site's own Cloudflare zone's cache hit rate over a day (null = not
    measured). `checked_at` null means no check has been published; `blind` means the last check could
    not read the logs — neither is "fine". Reads stored state only, never a vendor. RLS-scoped
    (`sites.view`); out-of-scope or unknown is a `404`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteOriginLoad
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteOriginLoad]:
    """Is this site's server slow to answer, and what kind of request is slow.

     s1014 ORIGINGUARD (docs/1110). Every 5 minutes the engine counts each hosted site's requests that
    took 2 seconds or more at its server over the last 10 minutes, by kind (`own_jobs` — the site's own
    scheduled tasks and our checks; `visitor_ajax`; `admin`; `translated_paths`; `pages`), plus PHP
    entry-process denials (the 508 a full PHP pool answers). `state` is `slow` only when the site was
    over the line on EVERY check for 30 minutes (`watching` before that; `quiet` otherwise), so one busy
    minute never shows. `page_cache_ratio` is the share of guest page views answered from the page
    cache; `edge_hit_ratio` the site's own Cloudflare zone's cache hit rate over a day (null = not
    measured). `checked_at` null means no check has been published; `blind` means the last check could
    not read the logs — neither is "fine". Reads stored state only, never a vendor. RLS-scoped
    (`sites.view`); out-of-scope or unknown is a `404`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteOriginLoad]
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
) -> Error | SiteOriginLoad | None:
    """Is this site's server slow to answer, and what kind of request is slow.

     s1014 ORIGINGUARD (docs/1110). Every 5 minutes the engine counts each hosted site's requests that
    took 2 seconds or more at its server over the last 10 minutes, by kind (`own_jobs` — the site's own
    scheduled tasks and our checks; `visitor_ajax`; `admin`; `translated_paths`; `pages`), plus PHP
    entry-process denials (the 508 a full PHP pool answers). `state` is `slow` only when the site was
    over the line on EVERY check for 30 minutes (`watching` before that; `quiet` otherwise), so one busy
    minute never shows. `page_cache_ratio` is the share of guest page views answered from the page
    cache; `edge_hit_ratio` the site's own Cloudflare zone's cache hit rate over a day (null = not
    measured). `checked_at` null means no check has been published; `blind` means the last check could
    not read the logs — neither is "fine". Reads stored state only, never a vendor. RLS-scoped
    (`sites.view`); out-of-scope or unknown is a `404`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteOriginLoad
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
