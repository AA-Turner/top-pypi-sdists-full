from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_secrets import SiteSecrets
from ...models.staff_recovery_reason import StaffRecoveryReason
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: StaffRecoveryReason,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/sites/{site_id}/secrets/rotate".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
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
    body: StaffRecoveryReason,
) -> Response[Error | SiteSecrets]:
    """Staff rotation of ONE site's database password and event secret, with a reason.

     **Staff only** (`sites.restart`), audit-logged with the stated `reason` (docs/1235). Starts a
    background job that changes this site only: the database user's password and `DB_PASSWORD` in `wp-
    config.php`, then `ZINN_CACHE_PANEL_SECRET`, proven by a real database login, then moves the site's
    secret epoch. About one second in which the site cannot reach its database. On failure the site is
    put back on its current values. WordPress and WooCommerce sites on our own servers only (`422`
    otherwise); `409` while a rotation is already running.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StaffRecoveryReason):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteSecrets]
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
    client: AuthenticatedClient,
    body: StaffRecoveryReason,
) -> Error | SiteSecrets | None:
    """Staff rotation of ONE site's database password and event secret, with a reason.

     **Staff only** (`sites.restart`), audit-logged with the stated `reason` (docs/1235). Starts a
    background job that changes this site only: the database user's password and `DB_PASSWORD` in `wp-
    config.php`, then `ZINN_CACHE_PANEL_SECRET`, proven by a real database login, then moves the site's
    secret epoch. About one second in which the site cannot reach its database. On failure the site is
    put back on its current values. WordPress and WooCommerce sites on our own servers only (`422`
    otherwise); `409` while a rotation is already running.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StaffRecoveryReason):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteSecrets
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient,
    body: StaffRecoveryReason,
) -> Response[Error | SiteSecrets]:
    """Staff rotation of ONE site's database password and event secret, with a reason.

     **Staff only** (`sites.restart`), audit-logged with the stated `reason` (docs/1235). Starts a
    background job that changes this site only: the database user's password and `DB_PASSWORD` in `wp-
    config.php`, then `ZINN_CACHE_PANEL_SECRET`, proven by a real database login, then moves the site's
    secret epoch. About one second in which the site cannot reach its database. On failure the site is
    put back on its current values. WordPress and WooCommerce sites on our own servers only (`422`
    otherwise); `409` while a rotation is already running.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StaffRecoveryReason):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteSecrets]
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
    client: AuthenticatedClient,
    body: StaffRecoveryReason,
) -> Error | SiteSecrets | None:
    """Staff rotation of ONE site's database password and event secret, with a reason.

     **Staff only** (`sites.restart`), audit-logged with the stated `reason` (docs/1235). Starts a
    background job that changes this site only: the database user's password and `DB_PASSWORD` in `wp-
    config.php`, then `ZINN_CACHE_PANEL_SECRET`, proven by a real database login, then moves the site's
    secret epoch. About one second in which the site cannot reach its database. On failure the site is
    put back on its current values. WordPress and WooCommerce sites on our own servers only (`422`
    otherwise); `409` while a rotation is already running.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StaffRecoveryReason):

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
            body=body,
        )
    ).parsed
