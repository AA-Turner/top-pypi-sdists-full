from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.managed_database_credentials import ManagedDatabaseCredentials
from ...types import Response


def _get_kwargs(
    database_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/databases/{database_id}/credentials".format(
            database_id=quote(str(database_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ManagedDatabaseCredentials | None:
    if response.status_code == 200:
        response_200 = ManagedDatabaseCredentials.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ManagedDatabaseCredentials]:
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
) -> Response[Error | ManagedDatabaseCredentials]:
    """Reveal the database password.

     Gated on `databases.credentials.reveal` — its own permission, held by no read-only role, because
    this is the one call that moves a secret opening every row the customer has. Every call is audit-
    logged. ⛔ **A POST rather than a GET on purpose.** A GET would put the credential in browser
    history, proxy logs and `Referer` headers.

    Args:
        database_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ManagedDatabaseCredentials]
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
) -> Error | ManagedDatabaseCredentials | None:
    """Reveal the database password.

     Gated on `databases.credentials.reveal` — its own permission, held by no read-only role, because
    this is the one call that moves a secret opening every row the customer has. Every call is audit-
    logged. ⛔ **A POST rather than a GET on purpose.** A GET would put the credential in browser
    history, proxy logs and `Referer` headers.

    Args:
        database_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ManagedDatabaseCredentials
    """

    return sync_detailed(
        database_id=database_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    database_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ManagedDatabaseCredentials]:
    """Reveal the database password.

     Gated on `databases.credentials.reveal` — its own permission, held by no read-only role, because
    this is the one call that moves a secret opening every row the customer has. Every call is audit-
    logged. ⛔ **A POST rather than a GET on purpose.** A GET would put the credential in browser
    history, proxy logs and `Referer` headers.

    Args:
        database_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ManagedDatabaseCredentials]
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
) -> Error | ManagedDatabaseCredentials | None:
    """Reveal the database password.

     Gated on `databases.credentials.reveal` — its own permission, held by no read-only role, because
    this is the one call that moves a secret opening every row the customer has. Every call is audit-
    logged. ⛔ **A POST rather than a GET on purpose.** A GET would put the credential in browser
    history, proxy logs and `Referer` headers.

    Args:
        database_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ManagedDatabaseCredentials
    """

    return (
        await asyncio_detailed(
            database_id=database_id,
            client=client,
        )
    ).parsed
