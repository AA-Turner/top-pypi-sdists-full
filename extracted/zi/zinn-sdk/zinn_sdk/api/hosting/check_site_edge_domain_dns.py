from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_custom_domain_dns import SiteCustomDomainDns
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    hostname: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/edge-domains/{hostname}/dns".format(
            site_id=quote(str(site_id), safe=""),
            hostname=quote(str(hostname), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteCustomDomainDns | None:
    if response.status_code == 200:
        response_200 = SiteCustomDomainDns.from_dict(response.json())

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
) -> Response[Error | SiteCustomDomainDns]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    hostname: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteCustomDomainDns]:
    """What this domain actually resolves to right now.

     Resolves every wanted record from a public resolver and reports what came back. Writes no DNS.
    `resolves` and each check's `observed` are three-valued on purpose — `null` means the resolver did
    not answer, which is *unknown* and not *no*; rendering it as a failure puts a red mark on a working
    domain during a resolver hiccup. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        hostname (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCustomDomainDns]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        hostname=hostname,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    hostname: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteCustomDomainDns | None:
    """What this domain actually resolves to right now.

     Resolves every wanted record from a public resolver and reports what came back. Writes no DNS.
    `resolves` and each check's `observed` are three-valued on purpose — `null` means the resolver did
    not answer, which is *unknown* and not *no*; rendering it as a failure puts a red mark on a working
    domain during a resolver hiccup. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        hostname (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCustomDomainDns
    """

    return sync_detailed(
        site_id=site_id,
        hostname=hostname,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    hostname: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteCustomDomainDns]:
    """What this domain actually resolves to right now.

     Resolves every wanted record from a public resolver and reports what came back. Writes no DNS.
    `resolves` and each check's `observed` are three-valued on purpose — `null` means the resolver did
    not answer, which is *unknown* and not *no*; rendering it as a failure puts a red mark on a working
    domain during a resolver hiccup. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        hostname (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCustomDomainDns]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        hostname=hostname,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    hostname: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteCustomDomainDns | None:
    """What this domain actually resolves to right now.

     Resolves every wanted record from a public resolver and reports what came back. Writes no DNS.
    `resolves` and each check's `observed` are three-valued on purpose — `null` means the resolver did
    not answer, which is *unknown* and not *no*; rendering it as a failure puts a red mark on a working
    domain during a resolver hiccup. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        hostname (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCustomDomainDns
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            hostname=hostname,
            client=client,
        )
    ).parsed
