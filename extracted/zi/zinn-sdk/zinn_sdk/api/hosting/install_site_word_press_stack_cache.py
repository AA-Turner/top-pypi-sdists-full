from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_word_press_plugin_list import SiteWordPressPluginList
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/wordpress/stack-cache".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteWordPressPluginList | None:
    if response.status_code == 201:
        response_201 = SiteWordPressPluginList.from_dict(response.json())

        return response_201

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
) -> Response[Error | SiteWordPressPluginList]:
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
) -> Response[Error | SiteWordPressPluginList]:
    """Install the server-side cache plugin on a site.

     Installs the platform's own caching plugin. It has its own operation rather than being a row in the
    plugin listing because the vendor **excludes it from that listing**, so it can neither be found
    there nor installed through it.

    Success is confirmed by the vendor's own `stackCacheInstalled` flag, never by searching the returned
    rows for it — searching a list the plugin is deliberately absent from would report failure on every
    successful install.

    `201` and the whole plugin listing, so the card re-renders. `404` for a site with no vendor hosting
    package. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressPluginList]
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
) -> Error | SiteWordPressPluginList | None:
    """Install the server-side cache plugin on a site.

     Installs the platform's own caching plugin. It has its own operation rather than being a row in the
    plugin listing because the vendor **excludes it from that listing**, so it can neither be found
    there nor installed through it.

    Success is confirmed by the vendor's own `stackCacheInstalled` flag, never by searching the returned
    rows for it — searching a list the plugin is deliberately absent from would report failure on every
    successful install.

    `201` and the whole plugin listing, so the card re-renders. `404` for a site with no vendor hosting
    package. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressPluginList
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteWordPressPluginList]:
    """Install the server-side cache plugin on a site.

     Installs the platform's own caching plugin. It has its own operation rather than being a row in the
    plugin listing because the vendor **excludes it from that listing**, so it can neither be found
    there nor installed through it.

    Success is confirmed by the vendor's own `stackCacheInstalled` flag, never by searching the returned
    rows for it — searching a list the plugin is deliberately absent from would report failure on every
    successful install.

    `201` and the whole plugin listing, so the card re-renders. `404` for a site with no vendor hosting
    package. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressPluginList]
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
) -> Error | SiteWordPressPluginList | None:
    """Install the server-side cache plugin on a site.

     Installs the platform's own caching plugin. It has its own operation rather than being a row in the
    plugin listing because the vendor **excludes it from that listing**, so it can neither be found
    there nor installed through it.

    Success is confirmed by the vendor's own `stackCacheInstalled` flag, never by searching the returned
    rows for it — searching a list the plugin is deliberately absent from would report failure on every
    successful install.

    `201` and the whole plugin listing, so the card re-renders. `404` for a site with no vendor hosting
    package. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressPluginList
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
