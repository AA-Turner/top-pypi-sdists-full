from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.wp_credentials import WpCredentials
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/wp-credentials".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | WpCredentials | None:
    if response.status_code == 200:
        response_200 = WpCredentials.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | WpCredentials]:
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
) -> Response[Error | WpCredentials]:
    """The WordPress admin login for a site.

     Requires `sites.view` and `sites.panel_access` — the key that already means "a customer reaching
    their own site". Every read is audit-logged: a password revealed by session alone is only safe if
    looking at it is attributable.

    Re-reads the site's own `wp_users` row before answering, so the screen a human is looking at is
    never stale. A site that cannot be reached is not an error: the stored record is returned unchanged
    and `checked_at` says when the platform last managed to look.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WpCredentials]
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
) -> Error | WpCredentials | None:
    """The WordPress admin login for a site.

     Requires `sites.view` and `sites.panel_access` — the key that already means "a customer reaching
    their own site". Every read is audit-logged: a password revealed by session alone is only safe if
    looking at it is attributable.

    Re-reads the site's own `wp_users` row before answering, so the screen a human is looking at is
    never stale. A site that cannot be reached is not an error: the stored record is returned unchanged
    and `checked_at` says when the platform last managed to look.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WpCredentials
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | WpCredentials]:
    """The WordPress admin login for a site.

     Requires `sites.view` and `sites.panel_access` — the key that already means "a customer reaching
    their own site". Every read is audit-logged: a password revealed by session alone is only safe if
    looking at it is attributable.

    Re-reads the site's own `wp_users` row before answering, so the screen a human is looking at is
    never stale. A site that cannot be reached is not an error: the stored record is returned unchanged
    and `checked_at` says when the platform last managed to look.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WpCredentials]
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
) -> Error | WpCredentials | None:
    """The WordPress admin login for a site.

     Requires `sites.view` and `sites.panel_access` — the key that already means "a customer reaching
    their own site". Every read is audit-logged: a password revealed by session alone is only safe if
    looking at it is attributable.

    Re-reads the site's own `wp_users` row before answering, so the screen a human is looking at is
    never stale. A site that cannot be reached is not an error: the stored record is returned unchanged
    and `checked_at` says when the platform last managed to look.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WpCredentials
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
