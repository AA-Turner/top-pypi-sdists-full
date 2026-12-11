from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_folder_php_versions import SiteFolderPhpVersions
from ...models.site_folder_php_versions_update import SiteFolderPhpVersionsUpdate
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteFolderPhpVersionsUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/php-version/folders".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteFolderPhpVersions | None:
    if response.status_code == 200:
        response_200 = SiteFolderPhpVersions.from_dict(response.json())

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
) -> Response[Error | SiteFolderPhpVersions]:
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
    body: SiteFolderPhpVersionsUpdate,
) -> Response[Error | SiteFolderPhpVersions]:
    """Set which folders run on another PHP version.

     Replaces the whole map (send `{}` to remove every override). Each folder must already exist below
    the site root and each version must be one offered to the site; anything else is a `422`. The server
    serving the site is told before the row is written: its web server gets one extra PHP process per
    distinct version, the new configuration is tested (a refusal restores the previous one and is a
    `422`), then each folder's `.htaccess` gets one marked block naming its version. A folder taken out
    of the map has its block removed. Available on our CloudLinux servers; another web stack is a `422`.
    A server that cannot be reached is a `503` and nothing is recorded. Requires `hosting.php.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteFolderPhpVersionsUpdate): The whole PHP-per-folder map to enforce (`{}` removes
            every override).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteFolderPhpVersions]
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
    body: SiteFolderPhpVersionsUpdate,
) -> Error | SiteFolderPhpVersions | None:
    """Set which folders run on another PHP version.

     Replaces the whole map (send `{}` to remove every override). Each folder must already exist below
    the site root and each version must be one offered to the site; anything else is a `422`. The server
    serving the site is told before the row is written: its web server gets one extra PHP process per
    distinct version, the new configuration is tested (a refusal restores the previous one and is a
    `422`), then each folder's `.htaccess` gets one marked block naming its version. A folder taken out
    of the map has its block removed. Available on our CloudLinux servers; another web stack is a `422`.
    A server that cannot be reached is a `503` and nothing is recorded. Requires `hosting.php.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteFolderPhpVersionsUpdate): The whole PHP-per-folder map to enforce (`{}` removes
            every override).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteFolderPhpVersions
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
    body: SiteFolderPhpVersionsUpdate,
) -> Response[Error | SiteFolderPhpVersions]:
    """Set which folders run on another PHP version.

     Replaces the whole map (send `{}` to remove every override). Each folder must already exist below
    the site root and each version must be one offered to the site; anything else is a `422`. The server
    serving the site is told before the row is written: its web server gets one extra PHP process per
    distinct version, the new configuration is tested (a refusal restores the previous one and is a
    `422`), then each folder's `.htaccess` gets one marked block naming its version. A folder taken out
    of the map has its block removed. Available on our CloudLinux servers; another web stack is a `422`.
    A server that cannot be reached is a `503` and nothing is recorded. Requires `hosting.php.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteFolderPhpVersionsUpdate): The whole PHP-per-folder map to enforce (`{}` removes
            every override).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteFolderPhpVersions]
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
    body: SiteFolderPhpVersionsUpdate,
) -> Error | SiteFolderPhpVersions | None:
    """Set which folders run on another PHP version.

     Replaces the whole map (send `{}` to remove every override). Each folder must already exist below
    the site root and each version must be one offered to the site; anything else is a `422`. The server
    serving the site is told before the row is written: its web server gets one extra PHP process per
    distinct version, the new configuration is tested (a refusal restores the previous one and is a
    `422`), then each folder's `.htaccess` gets one marked block naming its version. A folder taken out
    of the map has its block removed. Available on our CloudLinux servers; another web stack is a `422`.
    A server that cannot be reached is a `503` and nothing is recorded. Requires `hosting.php.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteFolderPhpVersionsUpdate): The whole PHP-per-folder map to enforce (`{}` removes
            every override).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteFolderPhpVersions
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
