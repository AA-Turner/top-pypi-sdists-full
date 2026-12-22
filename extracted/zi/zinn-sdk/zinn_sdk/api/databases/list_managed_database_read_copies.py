from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_managed_database_read_copies_response_200 import ListManagedDatabaseReadCopiesResponse200
from ...types import Response


def _get_kwargs(
    database_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/databases/{database_id}/read-copies".format(
            database_id=quote(str(database_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListManagedDatabaseReadCopiesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListManagedDatabaseReadCopiesResponse200.from_dict(response.json())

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
) -> Response[Error | ListManagedDatabaseReadCopiesResponse200]:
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
) -> Response[Error | ListManagedDatabaseReadCopiesResponse200]:
    """List the database's read copies, where to connect to them and how far behind they are.

     Gated on `databases.view`.. A read copy is a read-only replica of a PostgreSQL database on its own
    port of the same host, streamed asynchronously so it never slows a write.: a highly available MySQL
    database can have read copies too (each is one more group-replication member, read through the
    router's read-only port). It is BOUGHT, not created here: add a `managed_database` basket line with
    `metadata.read_copy_of` set to this database's id, and it is priced at the plan of the database it
    copies. `can_add` is false (with the customer-facing `refusal`) for a single-node MySQL
    (`refusal.databases.readCopyMysqlNeedsHa`: move to a highly available size first), Valkey, a
    database that is not available yet, or one at the `limit`. `lag_seconds` is the worst replay lag
    across the copies (MySQL: how far behind the transaction a copy is applying was committed); `null`
    means it could not be read yet, never zero.

    Args:
        database_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListManagedDatabaseReadCopiesResponse200]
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
) -> Error | ListManagedDatabaseReadCopiesResponse200 | None:
    """List the database's read copies, where to connect to them and how far behind they are.

     Gated on `databases.view`.. A read copy is a read-only replica of a PostgreSQL database on its own
    port of the same host, streamed asynchronously so it never slows a write.: a highly available MySQL
    database can have read copies too (each is one more group-replication member, read through the
    router's read-only port). It is BOUGHT, not created here: add a `managed_database` basket line with
    `metadata.read_copy_of` set to this database's id, and it is priced at the plan of the database it
    copies. `can_add` is false (with the customer-facing `refusal`) for a single-node MySQL
    (`refusal.databases.readCopyMysqlNeedsHa`: move to a highly available size first), Valkey, a
    database that is not available yet, or one at the `limit`. `lag_seconds` is the worst replay lag
    across the copies (MySQL: how far behind the transaction a copy is applying was committed); `null`
    means it could not be read yet, never zero.

    Args:
        database_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListManagedDatabaseReadCopiesResponse200
    """

    return sync_detailed(
        database_id=database_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    database_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListManagedDatabaseReadCopiesResponse200]:
    """List the database's read copies, where to connect to them and how far behind they are.

     Gated on `databases.view`.. A read copy is a read-only replica of a PostgreSQL database on its own
    port of the same host, streamed asynchronously so it never slows a write.: a highly available MySQL
    database can have read copies too (each is one more group-replication member, read through the
    router's read-only port). It is BOUGHT, not created here: add a `managed_database` basket line with
    `metadata.read_copy_of` set to this database's id, and it is priced at the plan of the database it
    copies. `can_add` is false (with the customer-facing `refusal`) for a single-node MySQL
    (`refusal.databases.readCopyMysqlNeedsHa`: move to a highly available size first), Valkey, a
    database that is not available yet, or one at the `limit`. `lag_seconds` is the worst replay lag
    across the copies (MySQL: how far behind the transaction a copy is applying was committed); `null`
    means it could not be read yet, never zero.

    Args:
        database_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListManagedDatabaseReadCopiesResponse200]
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
) -> Error | ListManagedDatabaseReadCopiesResponse200 | None:
    """List the database's read copies, where to connect to them and how far behind they are.

     Gated on `databases.view`.. A read copy is a read-only replica of a PostgreSQL database on its own
    port of the same host, streamed asynchronously so it never slows a write.: a highly available MySQL
    database can have read copies too (each is one more group-replication member, read through the
    router's read-only port). It is BOUGHT, not created here: add a `managed_database` basket line with
    `metadata.read_copy_of` set to this database's id, and it is priced at the plan of the database it
    copies. `can_add` is false (with the customer-facing `refusal`) for a single-node MySQL
    (`refusal.databases.readCopyMysqlNeedsHa`: move to a highly available size first), Valkey, a
    database that is not available yet, or one at the `limit`. `lag_seconds` is the worst replay lag
    across the copies (MySQL: how far behind the transaction a copy is applying was committed); `null`
    means it could not be read yet, never zero.

    Args:
        database_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListManagedDatabaseReadCopiesResponse200
    """

    return (
        await asyncio_detailed(
            database_id=database_id,
            client=client,
        )
    ).parsed
