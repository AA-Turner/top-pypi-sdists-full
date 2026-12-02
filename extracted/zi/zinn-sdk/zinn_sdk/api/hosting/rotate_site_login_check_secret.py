from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_login_check import SiteLoginCheck
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/turnstile/rotate".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteLoginCheck | None:
    if response.status_code == 202:
        response_202 = SiteLoginCheck.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteLoginCheck]:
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
) -> Response[Error | SiteLoginCheck]:
    """Give a site's platform Turnstile widget a new secret key.

     V1's `turnstile_rotate`. The background job asks Cloudflare for a new secret (the old one stays
    valid for two hours, so a visitor mid-login is not refused), writes it to the site and reads it back
    (`202`; poll the `GET`). `409` for a site on your own keys (rotate those in your Cloudflare
    account), with no widget yet, or while a change is running. Audit-logged. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteLoginCheck]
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
) -> Error | SiteLoginCheck | None:
    """Give a site's platform Turnstile widget a new secret key.

     V1's `turnstile_rotate`. The background job asks Cloudflare for a new secret (the old one stays
    valid for two hours, so a visitor mid-login is not refused), writes it to the site and reads it back
    (`202`; poll the `GET`). `409` for a site on your own keys (rotate those in your Cloudflare
    account), with no widget yet, or while a change is running. Audit-logged. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteLoginCheck
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteLoginCheck]:
    """Give a site's platform Turnstile widget a new secret key.

     V1's `turnstile_rotate`. The background job asks Cloudflare for a new secret (the old one stays
    valid for two hours, so a visitor mid-login is not refused), writes it to the site and reads it back
    (`202`; poll the `GET`). `409` for a site on your own keys (rotate those in your Cloudflare
    account), with no widget yet, or while a change is running. Audit-logged. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteLoginCheck]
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
) -> Error | SiteLoginCheck | None:
    """Give a site's platform Turnstile widget a new secret key.

     V1's `turnstile_rotate`. The background job asks Cloudflare for a new secret (the old one stays
    valid for two hours, so a visitor mid-login is not refused), writes it to the site and reads it back
    (`202`; poll the `GET`). `409` for a site on your own keys (rotate those in your Cloudflare
    account), with no widget yet, or while a change is running. Audit-logged. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteLoginCheck
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
