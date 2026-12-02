from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.install_site_zinn_plugin_body import InstallSiteZinnPluginBody
from ...models.site_word_press_plugin_list import SiteWordPressPluginList
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: InstallSiteZinnPluginBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/wordpress/zinn-plugins".format(
            site_id=quote(str(site_id), safe=""),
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
    *,
    client: AuthenticatedClient | Client,
    body: InstallSiteZinnPluginBody,
) -> Response[Error | SiteWordPressPluginList]:
    """Install a recommended Zinn® plugin on a site in one click.

     P5-071 (owner answer A277): the recommendation card's one click. Installs and activates a Zinn®
    plugin named by a recommendation in `listSiteWordPressPlugins` or a footprint check. The zip comes
    from **our own download server** (the current published release, SHA-256 verified before it leaves
    the engine) until the WordPress.org directory lists the plugin, and from WordPress.org once it does.
    The switch is read from the directory, never typed. A directory that cannot be reached takes our
    server.

    `404` when our server has no verified current release of the plugin. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (InstallSiteZinnPluginBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressPluginList]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: InstallSiteZinnPluginBody,
) -> Error | SiteWordPressPluginList | None:
    """Install a recommended Zinn® plugin on a site in one click.

     P5-071 (owner answer A277): the recommendation card's one click. Installs and activates a Zinn®
    plugin named by a recommendation in `listSiteWordPressPlugins` or a footprint check. The zip comes
    from **our own download server** (the current published release, SHA-256 verified before it leaves
    the engine) until the WordPress.org directory lists the plugin, and from WordPress.org once it does.
    The switch is read from the directory, never typed. A directory that cannot be reached takes our
    server.

    `404` when our server has no verified current release of the plugin. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (InstallSiteZinnPluginBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressPluginList
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: InstallSiteZinnPluginBody,
) -> Response[Error | SiteWordPressPluginList]:
    """Install a recommended Zinn® plugin on a site in one click.

     P5-071 (owner answer A277): the recommendation card's one click. Installs and activates a Zinn®
    plugin named by a recommendation in `listSiteWordPressPlugins` or a footprint check. The zip comes
    from **our own download server** (the current published release, SHA-256 verified before it leaves
    the engine) until the WordPress.org directory lists the plugin, and from WordPress.org once it does.
    The switch is read from the directory, never typed. A directory that cannot be reached takes our
    server.

    `404` when our server has no verified current release of the plugin. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (InstallSiteZinnPluginBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressPluginList]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: InstallSiteZinnPluginBody,
) -> Error | SiteWordPressPluginList | None:
    """Install a recommended Zinn® plugin on a site in one click.

     P5-071 (owner answer A277): the recommendation card's one click. Installs and activates a Zinn®
    plugin named by a recommendation in `listSiteWordPressPlugins` or a footprint check. The zip comes
    from **our own download server** (the current published release, SHA-256 verified before it leaves
    the engine) until the WordPress.org directory lists the plugin, and from WordPress.org once it does.
    The switch is read from the directory, never typed. A directory that cannot be reached takes our
    server.

    `404` when our server has no verified current release of the plugin. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (InstallSiteZinnPluginBody):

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
            body=body,
        )
    ).parsed
