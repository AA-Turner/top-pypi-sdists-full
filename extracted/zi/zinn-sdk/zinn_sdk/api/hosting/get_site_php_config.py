from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_php_config import SitePhpConfig
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/php-config".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SitePhpConfig | None:
    if response.status_code == 200:
        response_200 = SitePhpConfig.from_dict(response.json())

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
) -> Response[Error | SitePhpConfig]:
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
) -> Response[Error | SitePhpConfig]:
    """Get a site's changeable PHP settings.

     The `php.ini` settings this site's machine will let a customer change, **as the machine describes
    them** — each with its type (`bool`/`list`/`value`), its default, the legal values for a list, and a
    sentence explaining it.

    ⭐ The schema is the box's, not ours. A hardcoded field list would drift the first time the hosting
    changed a range and nothing would go red: the write would simply be refused later, at the vendor, in
    the vendor's words.

    `value` is `null` when the site is **inheriting** the default rather than having set it — a
    different fact from setting it to the same text, and the only one of the two that survives a change
    of the platform default.

    `supported: false` with an empty `options` list is a real answer, not an error: the hosting may
    publish no changeable settings at all. `reason` says which silence it is. Requires `sites.view` +
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePhpConfig]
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
) -> Error | SitePhpConfig | None:
    """Get a site's changeable PHP settings.

     The `php.ini` settings this site's machine will let a customer change, **as the machine describes
    them** — each with its type (`bool`/`list`/`value`), its default, the legal values for a list, and a
    sentence explaining it.

    ⭐ The schema is the box's, not ours. A hardcoded field list would drift the first time the hosting
    changed a range and nothing would go red: the write would simply be refused later, at the vendor, in
    the vendor's words.

    `value` is `null` when the site is **inheriting** the default rather than having set it — a
    different fact from setting it to the same text, and the only one of the two that survives a change
    of the platform default.

    `supported: false` with an empty `options` list is a real answer, not an error: the hosting may
    publish no changeable settings at all. `reason` says which silence it is. Requires `sites.view` +
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePhpConfig
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SitePhpConfig]:
    """Get a site's changeable PHP settings.

     The `php.ini` settings this site's machine will let a customer change, **as the machine describes
    them** — each with its type (`bool`/`list`/`value`), its default, the legal values for a list, and a
    sentence explaining it.

    ⭐ The schema is the box's, not ours. A hardcoded field list would drift the first time the hosting
    changed a range and nothing would go red: the write would simply be refused later, at the vendor, in
    the vendor's words.

    `value` is `null` when the site is **inheriting** the default rather than having set it — a
    different fact from setting it to the same text, and the only one of the two that survives a change
    of the platform default.

    `supported: false` with an empty `options` list is a real answer, not an error: the hosting may
    publish no changeable settings at all. `reason` says which silence it is. Requires `sites.view` +
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePhpConfig]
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
) -> Error | SitePhpConfig | None:
    """Get a site's changeable PHP settings.

     The `php.ini` settings this site's machine will let a customer change, **as the machine describes
    them** — each with its type (`bool`/`list`/`value`), its default, the legal values for a list, and a
    sentence explaining it.

    ⭐ The schema is the box's, not ours. A hardcoded field list would drift the first time the hosting
    changed a range and nothing would go red: the write would simply be refused later, at the vendor, in
    the vendor's words.

    `value` is `null` when the site is **inheriting** the default rather than having set it — a
    different fact from setting it to the same text, and the only one of the two that survives a change
    of the platform default.

    `supported: false` with an empty `options` list is a real answer, not an error: the hosting may
    publish no changeable settings at all. `reason` says which silence it is. Requires `sites.view` +
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePhpConfig
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
