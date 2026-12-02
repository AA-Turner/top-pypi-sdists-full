from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_database import SiteDatabase
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    links: bool | Unset = True,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["links"] = links

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/database".format(
            site_id=quote(str(site_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteDatabase | None:
    if response.status_code == 200:
        response_200 = SiteDatabase.from_dict(response.json())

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
) -> Response[Error | SiteDatabase]:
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
    links: bool | Unset = True,
) -> Response[Error | SiteDatabase]:
    """Get a site's database size and panel links.

     The per-site Tools tab's Database card — the site's MySQL size and table count, plus single-use SSO
    links into the phpMyAdmin and File Manager panels. Requires **both** `sites.view` and
    `sites.panel_access` — the panels are full database and filesystem access, which is strictly more
    than listing a site — and is RLS-scoped to a site the caller holds `sites.panel_access` over, so
    holding the key in one org never reaches another org's site. An out-of-scope or unknown id is a
    `404`, exactly like `getSite`; a caller who can see the site but lacks `sites.panel_access` gets a
    `403`.

    **The data source is provisioned, not synchronous.** The size/table figures come from the site's
    fleet worker and the panels are stood up per host behind Cloudflare Access. Until a host is serving
    them, `available` is `false` and every figure and panel URL is `null` — never a fabricated `0` or a
    link to a panel that is not there. The shape is stable, so populating it later is not a contract
    change. Panel URLs, when present, are always HTTPS single-use links minted on read (a non-HTTPS
    panel URL is never returned).

    **`links=false` — the page read (no box contact).** The full read reaches the site's server three
    times (seconds). With `links=false` the answer comes from the engine's rows and the last stored live
    reading instead: every URL is `null`, `tools` names the doors the site has (open one with
    `createSitePanelSession`), and `checked_at` is when the server was last asked — `null` when it has
    never been asked on the site's current host, in which case `available` is the expectation from the
    site's placement and the figures are `null`. A reading older than 15 minutes, or none, starts one
    background refresh; every full read and every panel session stores a fresh reading too, and a site
    that moves host has none until it is measured there.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        links (bool | Unset):  Default: True.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteDatabase]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        links=links,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    links: bool | Unset = True,
) -> Error | SiteDatabase | None:
    """Get a site's database size and panel links.

     The per-site Tools tab's Database card — the site's MySQL size and table count, plus single-use SSO
    links into the phpMyAdmin and File Manager panels. Requires **both** `sites.view` and
    `sites.panel_access` — the panels are full database and filesystem access, which is strictly more
    than listing a site — and is RLS-scoped to a site the caller holds `sites.panel_access` over, so
    holding the key in one org never reaches another org's site. An out-of-scope or unknown id is a
    `404`, exactly like `getSite`; a caller who can see the site but lacks `sites.panel_access` gets a
    `403`.

    **The data source is provisioned, not synchronous.** The size/table figures come from the site's
    fleet worker and the panels are stood up per host behind Cloudflare Access. Until a host is serving
    them, `available` is `false` and every figure and panel URL is `null` — never a fabricated `0` or a
    link to a panel that is not there. The shape is stable, so populating it later is not a contract
    change. Panel URLs, when present, are always HTTPS single-use links minted on read (a non-HTTPS
    panel URL is never returned).

    **`links=false` — the page read (no box contact).** The full read reaches the site's server three
    times (seconds). With `links=false` the answer comes from the engine's rows and the last stored live
    reading instead: every URL is `null`, `tools` names the doors the site has (open one with
    `createSitePanelSession`), and `checked_at` is when the server was last asked — `null` when it has
    never been asked on the site's current host, in which case `available` is the expectation from the
    site's placement and the figures are `null`. A reading older than 15 minutes, or none, starts one
    background refresh; every full read and every panel session stores a fresh reading too, and a site
    that moves host has none until it is measured there.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        links (bool | Unset):  Default: True.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteDatabase
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        links=links,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    links: bool | Unset = True,
) -> Response[Error | SiteDatabase]:
    """Get a site's database size and panel links.

     The per-site Tools tab's Database card — the site's MySQL size and table count, plus single-use SSO
    links into the phpMyAdmin and File Manager panels. Requires **both** `sites.view` and
    `sites.panel_access` — the panels are full database and filesystem access, which is strictly more
    than listing a site — and is RLS-scoped to a site the caller holds `sites.panel_access` over, so
    holding the key in one org never reaches another org's site. An out-of-scope or unknown id is a
    `404`, exactly like `getSite`; a caller who can see the site but lacks `sites.panel_access` gets a
    `403`.

    **The data source is provisioned, not synchronous.** The size/table figures come from the site's
    fleet worker and the panels are stood up per host behind Cloudflare Access. Until a host is serving
    them, `available` is `false` and every figure and panel URL is `null` — never a fabricated `0` or a
    link to a panel that is not there. The shape is stable, so populating it later is not a contract
    change. Panel URLs, when present, are always HTTPS single-use links minted on read (a non-HTTPS
    panel URL is never returned).

    **`links=false` — the page read (no box contact).** The full read reaches the site's server three
    times (seconds). With `links=false` the answer comes from the engine's rows and the last stored live
    reading instead: every URL is `null`, `tools` names the doors the site has (open one with
    `createSitePanelSession`), and `checked_at` is when the server was last asked — `null` when it has
    never been asked on the site's current host, in which case `available` is the expectation from the
    site's placement and the figures are `null`. A reading older than 15 minutes, or none, starts one
    background refresh; every full read and every panel session stores a fresh reading too, and a site
    that moves host has none until it is measured there.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        links (bool | Unset):  Default: True.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteDatabase]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        links=links,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    links: bool | Unset = True,
) -> Error | SiteDatabase | None:
    """Get a site's database size and panel links.

     The per-site Tools tab's Database card — the site's MySQL size and table count, plus single-use SSO
    links into the phpMyAdmin and File Manager panels. Requires **both** `sites.view` and
    `sites.panel_access` — the panels are full database and filesystem access, which is strictly more
    than listing a site — and is RLS-scoped to a site the caller holds `sites.panel_access` over, so
    holding the key in one org never reaches another org's site. An out-of-scope or unknown id is a
    `404`, exactly like `getSite`; a caller who can see the site but lacks `sites.panel_access` gets a
    `403`.

    **The data source is provisioned, not synchronous.** The size/table figures come from the site's
    fleet worker and the panels are stood up per host behind Cloudflare Access. Until a host is serving
    them, `available` is `false` and every figure and panel URL is `null` — never a fabricated `0` or a
    link to a panel that is not there. The shape is stable, so populating it later is not a contract
    change. Panel URLs, when present, are always HTTPS single-use links minted on read (a non-HTTPS
    panel URL is never returned).

    **`links=false` — the page read (no box contact).** The full read reaches the site's server three
    times (seconds). With `links=false` the answer comes from the engine's rows and the last stored live
    reading instead: every URL is `null`, `tools` names the doors the site has (open one with
    `createSitePanelSession`), and `checked_at` is when the server was last asked — `null` when it has
    never been asked on the site's current host, in which case `available` is the expectation from the
    site's placement and the figures are `null`. A reading older than 15 minutes, or none, starts one
    background refresh; every full read and every panel session stores a fresh reading too, and a site
    that moves host has none until it is measured there.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        links (bool | Unset):  Default: True.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteDatabase
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            links=links,
        )
    ).parsed
