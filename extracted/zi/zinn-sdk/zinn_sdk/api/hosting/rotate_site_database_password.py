from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_secrets import SiteSecrets
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/database/password/rotate".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteSecrets | None:
    if response.status_code == 202:
        response_202 = SiteSecrets.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SiteSecrets]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient,
) -> Response[Error | SiteSecrets]:
    """Change the site's database password and rewrite wp-config.php to match.

     `sites.panel_access` on the site's org, audit-logged (P3-069). Starts a background job that sets a
    new database password and writes it into `wp-config.php`, proves a real database login, then keeps
    it; on any failure the site is put back on its current password. About one second in which the site
    cannot reach its database. The new password is never shown. WordPress and WooCommerce sites on our
    own servers only (`422` otherwise); `409` while a change is already running.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteSecrets]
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
    client: AuthenticatedClient,
) -> Error | SiteSecrets | None:
    """Change the site's database password and rewrite wp-config.php to match.

     `sites.panel_access` on the site's org, audit-logged (P3-069). Starts a background job that sets a
    new database password and writes it into `wp-config.php`, proves a real database login, then keeps
    it; on any failure the site is put back on its current password. About one second in which the site
    cannot reach its database. The new password is never shown. WordPress and WooCommerce sites on our
    own servers only (`422` otherwise); `409` while a change is already running.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteSecrets
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient,
) -> Response[Error | SiteSecrets]:
    """Change the site's database password and rewrite wp-config.php to match.

     `sites.panel_access` on the site's org, audit-logged (P3-069). Starts a background job that sets a
    new database password and writes it into `wp-config.php`, proves a real database login, then keeps
    it; on any failure the site is put back on its current password. About one second in which the site
    cannot reach its database. The new password is never shown. WordPress and WooCommerce sites on our
    own servers only (`422` otherwise); `409` while a change is already running.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteSecrets]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient,
) -> Error | SiteSecrets | None:
    """Change the site's database password and rewrite wp-config.php to match.

     `sites.panel_access` on the site's org, audit-logged (P3-069). Starts a background job that sets a
    new database password and writes it into `wp-config.php`, proves a real database login, then keeps
    it; on any failure the site is put back on its current password. About one second in which the site
    cannot reach its database. The new password is never shown. WordPress and WooCommerce sites on our
    own servers only (`422` otherwise); `409` while a change is already running.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteSecrets
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
