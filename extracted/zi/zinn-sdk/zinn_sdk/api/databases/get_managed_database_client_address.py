from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.managed_database_client_address import ManagedDatabaseClientAddress
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/databases/my-address",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ManagedDatabaseClientAddress | None:
    if response.status_code == 200:
        response_200 = ManagedDatabaseClientAddress.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ManagedDatabaseClientAddress]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ManagedDatabaseClientAddress]:
    """The address this request came from, to suggest for a database allow-list.

     Gated on `databases.view`. A database hostname publishes both an A and an AAAA record, so a client
    that prefers IPv6 connects from its IPv6 address and is refused if only its IPv4 address is listed.
    The dashboard offers this address (and the one its own origin sees, which may be the other family)
    so the customer can add both. Read from the forwarding header our own ingress writes, never from a
    value the caller supplies; `address` is null when it cannot be resolved.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ManagedDatabaseClientAddress]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ManagedDatabaseClientAddress | None:
    """The address this request came from, to suggest for a database allow-list.

     Gated on `databases.view`. A database hostname publishes both an A and an AAAA record, so a client
    that prefers IPv6 connects from its IPv6 address and is refused if only its IPv4 address is listed.
    The dashboard offers this address (and the one its own origin sees, which may be the other family)
    so the customer can add both. Read from the forwarding header our own ingress writes, never from a
    value the caller supplies; `address` is null when it cannot be resolved.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ManagedDatabaseClientAddress
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ManagedDatabaseClientAddress]:
    """The address this request came from, to suggest for a database allow-list.

     Gated on `databases.view`. A database hostname publishes both an A and an AAAA record, so a client
    that prefers IPv6 connects from its IPv6 address and is refused if only its IPv4 address is listed.
    The dashboard offers this address (and the one its own origin sees, which may be the other family)
    so the customer can add both. Read from the forwarding header our own ingress writes, never from a
    value the caller supplies; `address` is null when it cannot be resolved.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ManagedDatabaseClientAddress]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ManagedDatabaseClientAddress | None:
    """The address this request came from, to suggest for a database allow-list.

     Gated on `databases.view`. A database hostname publishes both an A and an AAAA record, so a client
    that prefers IPv6 connects from its IPv6 address and is refused if only its IPv4 address is listed.
    The dashboard offers this address (and the one its own origin sees, which may be the other family)
    so the customer can add both. Read from the forwarding header our own ingress writes, never from a
    value the caller supplies; `address` is null when it cannot be resolved.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ManagedDatabaseClientAddress
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
