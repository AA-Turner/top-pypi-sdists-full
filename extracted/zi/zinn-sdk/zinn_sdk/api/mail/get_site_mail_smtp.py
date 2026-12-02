from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_mail_smtp import SiteMailSmtp
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/mail-smtp".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteMailSmtp | None:
    if response.status_code == 200:
        response_200 = SiteMailSmtp.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteMailSmtp]:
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
) -> Response[Error | SiteMailSmtp]:
    """Get the site's own SMTP server for website mail.

     By default a site's website mail (WordPress `wp_mail()`, PHP `mail()`, contact forms, WooCommerce
    receipts) leaves through our mail relay as the site. A customer may instead send it through their
    OWN SMTP server (Google Workspace, Microsoft 365, their host). Returns `configured: false` when none
    is saved. **The password is never returned.** `status`: `unverified` (saved, not proven yet),
    `active` (proven from the site's server and in use), `failing` (the site's server could not log in;
    the site keeps sending through our relay meanwhile). `last_error` is a code — `auth`, `tls`,
    `unreachable`, `unsupported`, `password_unreadable`, `server`. Requires `mail.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMailSmtp]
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
) -> Error | SiteMailSmtp | None:
    """Get the site's own SMTP server for website mail.

     By default a site's website mail (WordPress `wp_mail()`, PHP `mail()`, contact forms, WooCommerce
    receipts) leaves through our mail relay as the site. A customer may instead send it through their
    OWN SMTP server (Google Workspace, Microsoft 365, their host). Returns `configured: false` when none
    is saved. **The password is never returned.** `status`: `unverified` (saved, not proven yet),
    `active` (proven from the site's server and in use), `failing` (the site's server could not log in;
    the site keeps sending through our relay meanwhile). `last_error` is a code — `auth`, `tls`,
    `unreachable`, `unsupported`, `password_unreadable`, `server`. Requires `mail.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMailSmtp
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteMailSmtp]:
    """Get the site's own SMTP server for website mail.

     By default a site's website mail (WordPress `wp_mail()`, PHP `mail()`, contact forms, WooCommerce
    receipts) leaves through our mail relay as the site. A customer may instead send it through their
    OWN SMTP server (Google Workspace, Microsoft 365, their host). Returns `configured: false` when none
    is saved. **The password is never returned.** `status`: `unverified` (saved, not proven yet),
    `active` (proven from the site's server and in use), `failing` (the site's server could not log in;
    the site keeps sending through our relay meanwhile). `last_error` is a code — `auth`, `tls`,
    `unreachable`, `unsupported`, `password_unreadable`, `server`. Requires `mail.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMailSmtp]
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
) -> Error | SiteMailSmtp | None:
    """Get the site's own SMTP server for website mail.

     By default a site's website mail (WordPress `wp_mail()`, PHP `mail()`, contact forms, WooCommerce
    receipts) leaves through our mail relay as the site. A customer may instead send it through their
    OWN SMTP server (Google Workspace, Microsoft 365, their host). Returns `configured: false` when none
    is saved. **The password is never returned.** `status`: `unverified` (saved, not proven yet),
    `active` (proven from the site's server and in use), `failing` (the site's server could not log in;
    the site keeps sending through our relay meanwhile). `last_error` is a code — `auth`, `tls`,
    `unreachable`, `unsupported`, `password_unreadable`, `server`. Requires `mail.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMailSmtp
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
