from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_word_press_core_update_job import SiteWordPressCoreUpdateJob
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    plugin_name: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/wordpress/plugins/{plugin_name}/update".format(
            site_id=quote(str(site_id), safe=""),
            plugin_name=quote(str(plugin_name), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteWordPressCoreUpdateJob | None:
    if response.status_code == 202:
        response_202 = SiteWordPressCoreUpdateJob.from_dict(response.json())

        return response_202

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
) -> Response[Error | SiteWordPressCoreUpdateJob]:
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
) -> Response[Error | SiteWordPressCoreUpdateJob]:
    """Update one plugin to its latest release.

     Starts a background job (restore point, then the update of this one plugin) and answers `202` with
    the job state (`running`); poll `getSiteWordPressPluginUpdate` until `done` or a `422` carrying the
    failure, then re-read `listSiteWordPressPlugins`. The listing is re-read rather than patched: an
    update can deactivate a plugin whose new version declares a requirement the site does not meet.
    Never work inside the request: a backup plus an update outran the request budget on a cloud server.

    Idempotent, and its own path segment, for the same reasons as the theme twin above. ⛔ **Fleet only**
    — refused where `wp_component_updates` is `false`. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        plugin_name (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressCoreUpdateJob]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        plugin_name=plugin_name,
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
) -> Error | SiteWordPressCoreUpdateJob | None:
    """Update one plugin to its latest release.

     Starts a background job (restore point, then the update of this one plugin) and answers `202` with
    the job state (`running`); poll `getSiteWordPressPluginUpdate` until `done` or a `422` carrying the
    failure, then re-read `listSiteWordPressPlugins`. The listing is re-read rather than patched: an
    update can deactivate a plugin whose new version declares a requirement the site does not meet.
    Never work inside the request: a backup plus an update outran the request budget on a cloud server.

    Idempotent, and its own path segment, for the same reasons as the theme twin above. ⛔ **Fleet only**
    — refused where `wp_component_updates` is `false`. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        plugin_name (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressCoreUpdateJob
    """

    return sync_detailed(
        site_id=site_id,
        plugin_name=plugin_name,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    plugin_name: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteWordPressCoreUpdateJob]:
    """Update one plugin to its latest release.

     Starts a background job (restore point, then the update of this one plugin) and answers `202` with
    the job state (`running`); poll `getSiteWordPressPluginUpdate` until `done` or a `422` carrying the
    failure, then re-read `listSiteWordPressPlugins`. The listing is re-read rather than patched: an
    update can deactivate a plugin whose new version declares a requirement the site does not meet.
    Never work inside the request: a backup plus an update outran the request budget on a cloud server.

    Idempotent, and its own path segment, for the same reasons as the theme twin above. ⛔ **Fleet only**
    — refused where `wp_component_updates` is `false`. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        plugin_name (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressCoreUpdateJob]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        plugin_name=plugin_name,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    plugin_name: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteWordPressCoreUpdateJob | None:
    """Update one plugin to its latest release.

     Starts a background job (restore point, then the update of this one plugin) and answers `202` with
    the job state (`running`); poll `getSiteWordPressPluginUpdate` until `done` or a `422` carrying the
    failure, then re-read `listSiteWordPressPlugins`. The listing is re-read rather than patched: an
    update can deactivate a plugin whose new version declares a requirement the site does not meet.
    Never work inside the request: a backup plus an update outran the request budget on a cloud server.

    Idempotent, and its own path segment, for the same reasons as the theme twin above. ⛔ **Fleet only**
    — refused where `wp_component_updates` is `false`. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        plugin_name (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressCoreUpdateJob
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            plugin_name=plugin_name,
            client=client,
        )
    ).parsed
