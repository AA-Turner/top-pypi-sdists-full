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
    plugin_name: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/sites/{site_id}/wordpress/plugins/{plugin_name}".format(
            site_id=quote(str(site_id), safe=""),
            plugin_name=quote(str(plugin_name), safe=""),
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
) -> Response[Error | SiteWordPressPluginList]:
    """Remove a plugin from a site's WordPress.

     Runs the plugin's own uninstall routine (`uninstall.php` or its registered uninstall hook),
    deactivates it, then deletes its files — the same steps as deleting it in wp-admin, so whatever the
    plugin chooses to clean up on uninstall (its settings, a must-use loader) goes with it, and whatever
    it was doing for the site stops. The client confirms the name back before calling. A plugin whose
    own uninstall routine fails is still removed. A must-use plugin or a drop-in (both appear in the
    listing) is refused `422`: they are managed by the platform.

    ⭐ On our own servers the files are removed by the platform as the site's own user, not by `wp plugin
    delete`, which shells out through PHP's `proc_open()` — disabled on every site by the hosting
    hardening — and failed `422` on every site until 2026-09-29 (D28100). The uninstall routine runs
    through `wp plugin uninstall --skip-delete`, which never shells out; until 2026-10-31 it did not run
    at all.

    ⛔ The listing is re-read afterwards and a plugin that survived the removal is reported as a refusal
    rather than a success: the platform acknowledges a delete it did not perform, and a card that
    removed the row locally would show the customer a plugin that is still running.

    `200` and the whole listing, not `204`, because the card renders the remaining plugins from this
    answer. `404` for a site with no vendor hosting package. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        plugin_name (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressPluginList]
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
) -> Error | SiteWordPressPluginList | None:
    """Remove a plugin from a site's WordPress.

     Runs the plugin's own uninstall routine (`uninstall.php` or its registered uninstall hook),
    deactivates it, then deletes its files — the same steps as deleting it in wp-admin, so whatever the
    plugin chooses to clean up on uninstall (its settings, a must-use loader) goes with it, and whatever
    it was doing for the site stops. The client confirms the name back before calling. A plugin whose
    own uninstall routine fails is still removed. A must-use plugin or a drop-in (both appear in the
    listing) is refused `422`: they are managed by the platform.

    ⭐ On our own servers the files are removed by the platform as the site's own user, not by `wp plugin
    delete`, which shells out through PHP's `proc_open()` — disabled on every site by the hosting
    hardening — and failed `422` on every site until 2026-09-29 (D28100). The uninstall routine runs
    through `wp plugin uninstall --skip-delete`, which never shells out; until 2026-10-31 it did not run
    at all.

    ⛔ The listing is re-read afterwards and a plugin that survived the removal is reported as a refusal
    rather than a success: the platform acknowledges a delete it did not perform, and a card that
    removed the row locally would show the customer a plugin that is still running.

    `200` and the whole listing, not `204`, because the card renders the remaining plugins from this
    answer. `404` for a site with no vendor hosting package. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        plugin_name (str):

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
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    plugin_name: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteWordPressPluginList]:
    """Remove a plugin from a site's WordPress.

     Runs the plugin's own uninstall routine (`uninstall.php` or its registered uninstall hook),
    deactivates it, then deletes its files — the same steps as deleting it in wp-admin, so whatever the
    plugin chooses to clean up on uninstall (its settings, a must-use loader) goes with it, and whatever
    it was doing for the site stops. The client confirms the name back before calling. A plugin whose
    own uninstall routine fails is still removed. A must-use plugin or a drop-in (both appear in the
    listing) is refused `422`: they are managed by the platform.

    ⭐ On our own servers the files are removed by the platform as the site's own user, not by `wp plugin
    delete`, which shells out through PHP's `proc_open()` — disabled on every site by the hosting
    hardening — and failed `422` on every site until 2026-09-29 (D28100). The uninstall routine runs
    through `wp plugin uninstall --skip-delete`, which never shells out; until 2026-10-31 it did not run
    at all.

    ⛔ The listing is re-read afterwards and a plugin that survived the removal is reported as a refusal
    rather than a success: the platform acknowledges a delete it did not perform, and a card that
    removed the row locally would show the customer a plugin that is still running.

    `200` and the whole listing, not `204`, because the card renders the remaining plugins from this
    answer. `404` for a site with no vendor hosting package. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        plugin_name (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressPluginList]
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
) -> Error | SiteWordPressPluginList | None:
    """Remove a plugin from a site's WordPress.

     Runs the plugin's own uninstall routine (`uninstall.php` or its registered uninstall hook),
    deactivates it, then deletes its files — the same steps as deleting it in wp-admin, so whatever the
    plugin chooses to clean up on uninstall (its settings, a must-use loader) goes with it, and whatever
    it was doing for the site stops. The client confirms the name back before calling. A plugin whose
    own uninstall routine fails is still removed. A must-use plugin or a drop-in (both appear in the
    listing) is refused `422`: they are managed by the platform.

    ⭐ On our own servers the files are removed by the platform as the site's own user, not by `wp plugin
    delete`, which shells out through PHP's `proc_open()` — disabled on every site by the hosting
    hardening — and failed `422` on every site until 2026-09-29 (D28100). The uninstall routine runs
    through `wp plugin uninstall --skip-delete`, which never shells out; until 2026-10-31 it did not run
    at all.

    ⛔ The listing is re-read afterwards and a plugin that survived the removal is reported as a refusal
    rather than a success: the platform acknowledges a delete it did not perform, and a card that
    removed the row locally would show the customer a plugin that is still running.

    `200` and the whole listing, not `204`, because the card renders the remaining plugins from this
    answer. `404` for a site with no vendor hosting package. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        plugin_name (str):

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
        )
    ).parsed
