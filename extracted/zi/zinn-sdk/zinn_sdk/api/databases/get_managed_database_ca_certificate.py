from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.managed_database_ca_certificate import ManagedDatabaseCaCertificate
from ...types import Response


def _get_kwargs(
    database_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/databases/{database_id}/ca-certificate".format(
            database_id=quote(str(database_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ManagedDatabaseCaCertificate | None:
    if response.status_code == 200:
        response_200 = ManagedDatabaseCaCertificate.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ManagedDatabaseCaCertificate]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    database_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ManagedDatabaseCaCertificate]:
    """The CA certificate that verifies this database's server.

     Gated on `databases.view`. Returns the Zinn Digital® managed-database root CA in PEM, with its
    fingerprint and expiry, and whether this server already presents a certificate it signs
    (`verify_full_ready`). Use it as `sslrootcert` with `sslmode=verify-full` so the client
    authenticates the server, not merely encrypts.

    Args:
        database_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ManagedDatabaseCaCertificate]
    """

    kwargs = _get_kwargs(
        database_id=database_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    database_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ManagedDatabaseCaCertificate | None:
    """The CA certificate that verifies this database's server.

     Gated on `databases.view`. Returns the Zinn Digital® managed-database root CA in PEM, with its
    fingerprint and expiry, and whether this server already presents a certificate it signs
    (`verify_full_ready`). Use it as `sslrootcert` with `sslmode=verify-full` so the client
    authenticates the server, not merely encrypts.

    Args:
        database_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ManagedDatabaseCaCertificate
    """

    return sync_detailed(
        database_id=database_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    database_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ManagedDatabaseCaCertificate]:
    """The CA certificate that verifies this database's server.

     Gated on `databases.view`. Returns the Zinn Digital® managed-database root CA in PEM, with its
    fingerprint and expiry, and whether this server already presents a certificate it signs
    (`verify_full_ready`). Use it as `sslrootcert` with `sslmode=verify-full` so the client
    authenticates the server, not merely encrypts.

    Args:
        database_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ManagedDatabaseCaCertificate]
    """

    kwargs = _get_kwargs(
        database_id=database_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    database_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ManagedDatabaseCaCertificate | None:
    """The CA certificate that verifies this database's server.

     Gated on `databases.view`. Returns the Zinn Digital® managed-database root CA in PEM, with its
    fingerprint and expiry, and whether this server already presents a certificate it signs
    (`verify_full_ready`). Use it as `sslrootcert` with `sslmode=verify-full` so the client
    authenticates the server, not merely encrypts.

    Args:
        database_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ManagedDatabaseCaCertificate
    """

    return (
        await asyncio_detailed(
            database_id=database_id,
            client=client,
        )
    ).parsed
