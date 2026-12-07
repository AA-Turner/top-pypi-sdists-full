from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_app_auto_update import SiteAppAutoUpdate
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/app-update-now".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteAppAutoUpdate | None:
    if response.status_code == 202:
        response_202 = SiteAppAutoUpdate.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteAppAutoUpdate]:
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
) -> Response[Error | SiteAppAutoUpdate]:
    """Update the site's app now, free.

     Starts one manual update of the app the site runs, free and with or without the paid automatic-
    updates add-on: a safety backup first, the same updater the add-on runs, and a rollback to the
    backup when the homepage breaks. Runs in the background; poll `getSiteAppAutoUpdate` until
    `update_now.running` is false, then read `last_outcome`. Refused with `422` and
    `refusal.appUpdateNow.notAvailable` (no updater for the app, or WordPress/WooCommerce),
    `refusal.appUpdateNow.running` (one is already in flight), `refusal.appUpdateNow.notInGoodStanding`
    or `refusal.appUpdateNow.startFailed`. Requires `sites.view` and `hosting.applications.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteAppAutoUpdate]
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
) -> Error | SiteAppAutoUpdate | None:
    """Update the site's app now, free.

     Starts one manual update of the app the site runs, free and with or without the paid automatic-
    updates add-on: a safety backup first, the same updater the add-on runs, and a rollback to the
    backup when the homepage breaks. Runs in the background; poll `getSiteAppAutoUpdate` until
    `update_now.running` is false, then read `last_outcome`. Refused with `422` and
    `refusal.appUpdateNow.notAvailable` (no updater for the app, or WordPress/WooCommerce),
    `refusal.appUpdateNow.running` (one is already in flight), `refusal.appUpdateNow.notInGoodStanding`
    or `refusal.appUpdateNow.startFailed`. Requires `sites.view` and `hosting.applications.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteAppAutoUpdate
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteAppAutoUpdate]:
    """Update the site's app now, free.

     Starts one manual update of the app the site runs, free and with or without the paid automatic-
    updates add-on: a safety backup first, the same updater the add-on runs, and a rollback to the
    backup when the homepage breaks. Runs in the background; poll `getSiteAppAutoUpdate` until
    `update_now.running` is false, then read `last_outcome`. Refused with `422` and
    `refusal.appUpdateNow.notAvailable` (no updater for the app, or WordPress/WooCommerce),
    `refusal.appUpdateNow.running` (one is already in flight), `refusal.appUpdateNow.notInGoodStanding`
    or `refusal.appUpdateNow.startFailed`. Requires `sites.view` and `hosting.applications.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteAppAutoUpdate]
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
) -> Error | SiteAppAutoUpdate | None:
    """Update the site's app now, free.

     Starts one manual update of the app the site runs, free and with or without the paid automatic-
    updates add-on: a safety backup first, the same updater the add-on runs, and a rollback to the
    backup when the homepage breaks. Runs in the background; poll `getSiteAppAutoUpdate` until
    `update_now.running` is false, then read `last_outcome`. Refused with `422` and
    `refusal.appUpdateNow.notAvailable` (no updater for the app, or WordPress/WooCommerce),
    `refusal.appUpdateNow.running` (one is already in flight), `refusal.appUpdateNow.notInGoodStanding`
    or `refusal.appUpdateNow.startFailed`. Requires `sites.view` and `hosting.applications.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteAppAutoUpdate
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
