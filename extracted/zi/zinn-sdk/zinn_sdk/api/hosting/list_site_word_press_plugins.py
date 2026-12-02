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
        "method": "get",
        "url": "/v1/sites/{site_id}/wordpress/plugins".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteWordPressPluginList | None:
    if response.status_code == 200:
        response_200 = SiteWordPressPluginList.from_dict(response.json())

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
    """List the plugins installed on a site's WordPress.

     Every plugin the install carries, with its activation status, its version, and the version waiting
    for it. `update_version` is a string and not a boolean because a screen that can name the waiting
    version is more useful than one that can only say "update"; it is `""` when the plugin is current.

    ⛔ `stack_cache_installed` is carried **separately and cannot be derived from `data`**: this platform
    excludes its own cache plugin from the listing, so a client deriving the flag from the rows would
    answer "not installed" for ever and the install button would never go away.

    `404` for a site with no vendor hosting package. Requires `sites.view`.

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
    """List the plugins installed on a site's WordPress.

     Every plugin the install carries, with its activation status, its version, and the version waiting
    for it. `update_version` is a string and not a boolean because a screen that can name the waiting
    version is more useful than one that can only say "update"; it is `""` when the plugin is current.

    ⛔ `stack_cache_installed` is carried **separately and cannot be derived from `data`**: this platform
    excludes its own cache plugin from the listing, so a client deriving the flag from the rows would
    answer "not installed" for ever and the install button would never go away.

    `404` for a site with no vendor hosting package. Requires `sites.view`.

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
    """List the plugins installed on a site's WordPress.

     Every plugin the install carries, with its activation status, its version, and the version waiting
    for it. `update_version` is a string and not a boolean because a screen that can name the waiting
    version is more useful than one that can only say "update"; it is `""` when the plugin is current.

    ⛔ `stack_cache_installed` is carried **separately and cannot be derived from `data`**: this platform
    excludes its own cache plugin from the listing, so a client deriving the flag from the rows would
    answer "not installed" for ever and the install button would never go away.

    `404` for a site with no vendor hosting package. Requires `sites.view`.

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
    """List the plugins installed on a site's WordPress.

     Every plugin the install carries, with its activation status, its version, and the version waiting
    for it. `update_version` is a string and not a boolean because a screen that can name the waiting
    version is more useful than one that can only say "update"; it is `""` when the plugin is current.

    ⛔ `stack_cache_installed` is carried **separately and cannot be derived from `data`**: this platform
    excludes its own cache plugin from the listing, so a client deriving the flag from the rows would
    answer "not installed" for ever and the install button would never go away.

    `404` for a site with no vendor hosting package. Requires `sites.view`.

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
