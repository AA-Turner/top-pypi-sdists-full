from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.set_site_word_press_plugin_body import SetSiteWordPressPluginBody
from ...models.site_word_press_plugin_list import SiteWordPressPluginList
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    plugin_name: str,
    *,
    body: SetSiteWordPressPluginBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/wordpress/plugins/{plugin_name}".format(
            site_id=quote(str(site_id), safe=""),
            plugin_name=quote(str(plugin_name), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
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
    plugin_name: str,
    *,
    client: AuthenticatedClient | Client,
    body: SetSiteWordPressPluginBody,
) -> Response[Error | SiteWordPressPluginList]:
    """Activate or deactivate a plugin on a site.

     Sets whether the plugin is active, and returns the whole plugin listing so the card re-renders from
    the server's answer. The plugin is addressed by **path** rather than by a field in the body, so
    activate and delete cannot be confused for one another by a caller that got a body wrong.

    Deactivating a plugin can take a live site's checkout, cache or security layer with it. Refused
    `422` when the package type does not carry `wp_plugins`, or when WordPress is not installed. `404`
    for a site with no vendor hosting package. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        plugin_name (str):
        body (SetSiteWordPressPluginBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressPluginList]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        plugin_name=plugin_name,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    plugin_name: str,
    *,
    client: AuthenticatedClient | Client,
    body: SetSiteWordPressPluginBody,
) -> Error | SiteWordPressPluginList | None:
    """Activate or deactivate a plugin on a site.

     Sets whether the plugin is active, and returns the whole plugin listing so the card re-renders from
    the server's answer. The plugin is addressed by **path** rather than by a field in the body, so
    activate and delete cannot be confused for one another by a caller that got a body wrong.

    Deactivating a plugin can take a live site's checkout, cache or security layer with it. Refused
    `422` when the package type does not carry `wp_plugins`, or when WordPress is not installed. `404`
    for a site with no vendor hosting package. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        plugin_name (str):
        body (SetSiteWordPressPluginBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressPluginList
    """

    return sync_detailed(
        site_id=site_id,
        plugin_name=plugin_name,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    plugin_name: str,
    *,
    client: AuthenticatedClient | Client,
    body: SetSiteWordPressPluginBody,
) -> Response[Error | SiteWordPressPluginList]:
    """Activate or deactivate a plugin on a site.

     Sets whether the plugin is active, and returns the whole plugin listing so the card re-renders from
    the server's answer. The plugin is addressed by **path** rather than by a field in the body, so
    activate and delete cannot be confused for one another by a caller that got a body wrong.

    Deactivating a plugin can take a live site's checkout, cache or security layer with it. Refused
    `422` when the package type does not carry `wp_plugins`, or when WordPress is not installed. `404`
    for a site with no vendor hosting package. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        plugin_name (str):
        body (SetSiteWordPressPluginBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressPluginList]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        plugin_name=plugin_name,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    plugin_name: str,
    *,
    client: AuthenticatedClient | Client,
    body: SetSiteWordPressPluginBody,
) -> Error | SiteWordPressPluginList | None:
    """Activate or deactivate a plugin on a site.

     Sets whether the plugin is active, and returns the whole plugin listing so the card re-renders from
    the server's answer. The plugin is addressed by **path** rather than by a field in the body, so
    activate and delete cannot be confused for one another by a caller that got a body wrong.

    Deactivating a plugin can take a live site's checkout, cache or security layer with it. Refused
    `422` when the package type does not carry `wp_plugins`, or when WordPress is not installed. `404`
    for a site with no vendor hosting package. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        plugin_name (str):
        body (SetSiteWordPressPluginBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressPluginList
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            plugin_name=plugin_name,
            client=client,
            body=body,
        )
    ).parsed
