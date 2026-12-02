from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.domain_email_routing_address import DomainEmailRoutingAddress
from ...models.domain_email_routing_address_write import DomainEmailRoutingAddressWrite
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    domain_id: UUID,
    *,
    body: DomainEmailRoutingAddressWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/domains/{domain_id}/email-routing/addresses".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DomainEmailRoutingAddress | Error | None:
    if response.status_code == 200:
        response_200 = DomainEmailRoutingAddress.from_dict(response.json())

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
) -> Response[DomainEmailRoutingAddress | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DomainEmailRoutingAddressWrite,
) -> Response[DomainEmailRoutingAddress | Error]:
    """Register a destination address.

     **This sends mail to a third party.** The provider emails the address a verification link and will
    not deliver anything to it until the recipient clicks, so the response carries `verified: false`
    rather than pretending the destination is usable.

    Destination addresses are **account-scoped** at the provider, not zone-scoped: one address book
    serves every domain on the account. Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DomainEmailRoutingAddressWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainEmailRoutingAddress | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DomainEmailRoutingAddressWrite,
) -> DomainEmailRoutingAddress | Error | None:
    """Register a destination address.

     **This sends mail to a third party.** The provider emails the address a verification link and will
    not deliver anything to it until the recipient clicks, so the response carries `verified: false`
    rather than pretending the destination is usable.

    Destination addresses are **account-scoped** at the provider, not zone-scoped: one address book
    serves every domain on the account. Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DomainEmailRoutingAddressWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainEmailRoutingAddress | Error
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DomainEmailRoutingAddressWrite,
) -> Response[DomainEmailRoutingAddress | Error]:
    """Register a destination address.

     **This sends mail to a third party.** The provider emails the address a verification link and will
    not deliver anything to it until the recipient clicks, so the response carries `verified: false`
    rather than pretending the destination is usable.

    Destination addresses are **account-scoped** at the provider, not zone-scoped: one address book
    serves every domain on the account. Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DomainEmailRoutingAddressWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainEmailRoutingAddress | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DomainEmailRoutingAddressWrite,
) -> DomainEmailRoutingAddress | Error | None:
    """Register a destination address.

     **This sends mail to a third party.** The provider emails the address a verification link and will
    not deliver anything to it until the recipient clicks, so the response carries `verified: false`
    rather than pretending the destination is usable.

    Destination addresses are **account-scoped** at the provider, not zone-scoped: one address book
    serves every domain on the account. Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DomainEmailRoutingAddressWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainEmailRoutingAddress | Error
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
            body=body,
        )
    ).parsed
