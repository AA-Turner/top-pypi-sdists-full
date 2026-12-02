from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_word_press_theme_list import SiteWordPressThemeList
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    theme_name: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/wordpress/themes/{theme_name}/update".format(
            site_id=quote(str(site_id), safe=""),
            theme_name=quote(str(theme_name), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteWordPressThemeList | None:
    if response.status_code == 200:
        response_200 = SiteWordPressThemeList.from_dict(response.json())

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
) -> Response[Error | SiteWordPressThemeList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    theme_name: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteWordPressThemeList]:
    """Update one theme to its latest release.

     Updates a single theme and returns the whole theme list.

    ⛔ **Its own path segment, not a field on the `PUT` beside activate/deactivate.** Updating replaces
    the theme's files on a live site; activating changes which one renders. A caller that got a body
    wrong must not be able to reach the first by aiming at the second — the rule every destructive
    operation on this surface follows.

    Idempotent: a theme already on its latest version is a successful no-op, so a caller may run this
    across a selection without first filtering to the ones that need it.

    ⛔ **Fleet only** — this platform has no per-component update verb at any path (only
    `updateSiteWordPressCore`, which moves WordPress itself). Refused where `wp_component_updates` is
    `false`. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        theme_name (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressThemeList]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        theme_name=theme_name,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    theme_name: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteWordPressThemeList | None:
    """Update one theme to its latest release.

     Updates a single theme and returns the whole theme list.

    ⛔ **Its own path segment, not a field on the `PUT` beside activate/deactivate.** Updating replaces
    the theme's files on a live site; activating changes which one renders. A caller that got a body
    wrong must not be able to reach the first by aiming at the second — the rule every destructive
    operation on this surface follows.

    Idempotent: a theme already on its latest version is a successful no-op, so a caller may run this
    across a selection without first filtering to the ones that need it.

    ⛔ **Fleet only** — this platform has no per-component update verb at any path (only
    `updateSiteWordPressCore`, which moves WordPress itself). Refused where `wp_component_updates` is
    `false`. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        theme_name (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressThemeList
    """

    return sync_detailed(
        site_id=site_id,
        theme_name=theme_name,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    theme_name: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteWordPressThemeList]:
    """Update one theme to its latest release.

     Updates a single theme and returns the whole theme list.

    ⛔ **Its own path segment, not a field on the `PUT` beside activate/deactivate.** Updating replaces
    the theme's files on a live site; activating changes which one renders. A caller that got a body
    wrong must not be able to reach the first by aiming at the second — the rule every destructive
    operation on this surface follows.

    Idempotent: a theme already on its latest version is a successful no-op, so a caller may run this
    across a selection without first filtering to the ones that need it.

    ⛔ **Fleet only** — this platform has no per-component update verb at any path (only
    `updateSiteWordPressCore`, which moves WordPress itself). Refused where `wp_component_updates` is
    `false`. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        theme_name (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressThemeList]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        theme_name=theme_name,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    theme_name: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteWordPressThemeList | None:
    """Update one theme to its latest release.

     Updates a single theme and returns the whole theme list.

    ⛔ **Its own path segment, not a field on the `PUT` beside activate/deactivate.** Updating replaces
    the theme's files on a live site; activating changes which one renders. A caller that got a body
    wrong must not be able to reach the first by aiming at the second — the rule every destructive
    operation on this surface follows.

    Idempotent: a theme already on its latest version is a successful no-op, so a caller may run this
    across a selection without first filtering to the ones that need it.

    ⛔ **Fleet only** — this platform has no per-component update verb at any path (only
    `updateSiteWordPressCore`, which moves WordPress itself). Refused where `wp_component_updates` is
    `false`. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        theme_name (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressThemeList
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            theme_name=theme_name,
            client=client,
        )
    ).parsed
