from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_parked_domain import SiteParkedDomain
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    domain: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/sites/{site_id}/parked-domains/{domain}".format(
            site_id=quote(str(site_id), safe=""),
            domain=quote(str(domain), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteParkedDomain | None:
    if response.status_code == 202:
        response_202 = SiteParkedDomain.from_dict(response.json())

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
) -> Response[Error | SiteParkedDomain]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    domain: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteParkedDomain]:
    """Stop serving this site on a parked domain.

     Marks the domain `removing` and answers `202`; a background job takes it out of the site's server
    configuration and deletes the DNS record only when we wrote it and it still points at us (a record
    the customer set is theirs). A `failed` domain is removed at once. `422` with `PARKED_BUSY` while it
    is still being added. Requires `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        domain (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteParkedDomain]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        domain=domain,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    domain: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteParkedDomain | None:
    """Stop serving this site on a parked domain.

     Marks the domain `removing` and answers `202`; a background job takes it out of the site's server
    configuration and deletes the DNS record only when we wrote it and it still points at us (a record
    the customer set is theirs). A `failed` domain is removed at once. `422` with `PARKED_BUSY` while it
    is still being added. Requires `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        domain (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteParkedDomain
    """

    return sync_detailed(
        site_id=site_id,
        domain=domain,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    domain: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteParkedDomain]:
    """Stop serving this site on a parked domain.

     Marks the domain `removing` and answers `202`; a background job takes it out of the site's server
    configuration and deletes the DNS record only when we wrote it and it still points at us (a record
    the customer set is theirs). A `failed` domain is removed at once. `422` with `PARKED_BUSY` while it
    is still being added. Requires `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        domain (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteParkedDomain]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        domain=domain,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    domain: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteParkedDomain | None:
    """Stop serving this site on a parked domain.

     Marks the domain `removing` and answers `202`; a background job takes it out of the site's server
    configuration and deletes the DNS record only when we wrote it and it still points at us (a record
    the customer set is theirs). A `failed` domain is removed at once. `422` with `PARKED_BUSY` while it
    is still being added. Requires `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        domain (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteParkedDomain
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            domain=domain,
            client=client,
        )
    ).parsed
