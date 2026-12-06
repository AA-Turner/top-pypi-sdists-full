from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_word_press_config import SiteWordPressConfig
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/wordpress/config".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteWordPressConfig | None:
    if response.status_code == 200:
        response_200 = SiteWordPressConfig.from_dict(response.json())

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
) -> Response[Error | SiteWordPressConfig]:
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
) -> Response[Error | SiteWordPressConfig]:
    """The site's wp-config.php settings (memory limit, table prefix).

     `WP_MEMORY_LIMIT` and `$table_prefix`, read from the site's `wp-config.php` on every call (never our
    record of what we last set). Only these two names are read: no database password or salt is ever
    read or returned. `memory_limit` is `null` when the constant is absent (WordPress's own default,
    40M; 64M on multisite). `supported: false` means the platform hosting this site has no wp-config
    surface. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressConfig]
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
) -> Error | SiteWordPressConfig | None:
    """The site's wp-config.php settings (memory limit, table prefix).

     `WP_MEMORY_LIMIT` and `$table_prefix`, read from the site's `wp-config.php` on every call (never our
    record of what we last set). Only these two names are read: no database password or salt is ever
    read or returned. `memory_limit` is `null` when the constant is absent (WordPress's own default,
    40M; 64M on multisite). `supported: false` means the platform hosting this site has no wp-config
    surface. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressConfig
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteWordPressConfig]:
    """The site's wp-config.php settings (memory limit, table prefix).

     `WP_MEMORY_LIMIT` and `$table_prefix`, read from the site's `wp-config.php` on every call (never our
    record of what we last set). Only these two names are read: no database password or salt is ever
    read or returned. `memory_limit` is `null` when the constant is absent (WordPress's own default,
    40M; 64M on multisite). `supported: false` means the platform hosting this site has no wp-config
    surface. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressConfig]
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
) -> Error | SiteWordPressConfig | None:
    """The site's wp-config.php settings (memory limit, table prefix).

     `WP_MEMORY_LIMIT` and `$table_prefix`, read from the site's `wp-config.php` on every call (never our
    record of what we last set). Only these two names are read: no database password or salt is ever
    read or returned. `memory_limit` is `null` when the constant is absent (WordPress's own default,
    40M; 64M on multisite). `supported: false` means the platform hosting this site has no wp-config
    surface. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressConfig
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
