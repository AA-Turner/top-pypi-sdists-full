from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_domain_pointing import SiteDomainPointing
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/domain-pointing/check".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteDomainPointing | None:
    if response.status_code == 200:
        response_200 = SiteDomainPointing.from_dict(response.json())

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
) -> Response[Error | SiteDomainPointing]:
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
) -> Response[Error | SiteDomainPointing]:
    """Check the site's own domain now (DNS, nameservers, SSL).

     The live DNS/nameserver check behind the site page's "Check now", the MCP tool `site_domain_check`,
    the dashboard assistant and the support-ticket AI — one implementation. Reads the public DNS now (at
    most one live reading per 30 seconds per domain; inside that window it answers from the last
    reading), restarts the fast check ladder, marks the site live on its own domain the moment DNS
    reaches us, and looks up the registrar and the nameservers the registry holds. Changes nothing the
    customer owns. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteDomainPointing]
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
) -> Error | SiteDomainPointing | None:
    """Check the site's own domain now (DNS, nameservers, SSL).

     The live DNS/nameserver check behind the site page's "Check now", the MCP tool `site_domain_check`,
    the dashboard assistant and the support-ticket AI — one implementation. Reads the public DNS now (at
    most one live reading per 30 seconds per domain; inside that window it answers from the last
    reading), restarts the fast check ladder, marks the site live on its own domain the moment DNS
    reaches us, and looks up the registrar and the nameservers the registry holds. Changes nothing the
    customer owns. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteDomainPointing
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteDomainPointing]:
    """Check the site's own domain now (DNS, nameservers, SSL).

     The live DNS/nameserver check behind the site page's "Check now", the MCP tool `site_domain_check`,
    the dashboard assistant and the support-ticket AI — one implementation. Reads the public DNS now (at
    most one live reading per 30 seconds per domain; inside that window it answers from the last
    reading), restarts the fast check ladder, marks the site live on its own domain the moment DNS
    reaches us, and looks up the registrar and the nameservers the registry holds. Changes nothing the
    customer owns. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteDomainPointing]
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
) -> Error | SiteDomainPointing | None:
    """Check the site's own domain now (DNS, nameservers, SSL).

     The live DNS/nameserver check behind the site page's "Check now", the MCP tool `site_domain_check`,
    the dashboard assistant and the support-ticket AI — one implementation. Reads the public DNS now (at
    most one live reading per 30 seconds per domain; inside that window it answers from the last
    reading), restarts the fast check ladder, marks the site live on its own domain the moment DNS
    reaches us, and looks up the registrar and the nameservers the registry holds. Changes nothing the
    customer owns. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteDomainPointing
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
