from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.managed_database_console_request import ManagedDatabaseConsoleRequest
from ...models.managed_database_console_result import ManagedDatabaseConsoleResult
from ...types import Response


def _get_kwargs(
    database_id: UUID,
    *,
    body: ManagedDatabaseConsoleRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/databases/{database_id}/console".format(
            database_id=quote(str(database_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ManagedDatabaseConsoleResult | None:
    if response.status_code == 200:
        response_200 = ManagedDatabaseConsoleResult.from_dict(response.json())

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
) -> Response[Error | ManagedDatabaseConsoleResult]:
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
    body: ManagedDatabaseConsoleRequest,
) -> Response[Error | ManagedDatabaseConsoleResult]:
    """Run one statement in the database web console.

     ZDQ-04 S2. Runs ONE statement (SQL for PostgreSQL and MySQL, a command line for Valkey) as the
    customer's own database user, from inside the platform, so no IP allow-list entry is needed. **Read-
    only by default and the database enforces it**: PostgreSQL and MySQL run it in a read-only
    transaction that is always rolled back; Valkey accepts only read commands. `mode: write` commits and
    needs `databases.manage` as well. Gated on `databases.credentials.reveal` (the console signs in with
    that credential). Every run is audit-logged (`managed_db.console_run`) with the statement's hash and
    length, never its text. A statement the database refuses is a 200 with `ok: false` and the server's
    own message. Results show up to `max_rows` rows; `truncated` says when there were more.

    Args:
        database_id (UUID):
        body (ManagedDatabaseConsoleRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ManagedDatabaseConsoleResult]
    """

    kwargs = _get_kwargs(
        database_id=database_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    database_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ManagedDatabaseConsoleRequest,
) -> Error | ManagedDatabaseConsoleResult | None:
    """Run one statement in the database web console.

     ZDQ-04 S2. Runs ONE statement (SQL for PostgreSQL and MySQL, a command line for Valkey) as the
    customer's own database user, from inside the platform, so no IP allow-list entry is needed. **Read-
    only by default and the database enforces it**: PostgreSQL and MySQL run it in a read-only
    transaction that is always rolled back; Valkey accepts only read commands. `mode: write` commits and
    needs `databases.manage` as well. Gated on `databases.credentials.reveal` (the console signs in with
    that credential). Every run is audit-logged (`managed_db.console_run`) with the statement's hash and
    length, never its text. A statement the database refuses is a 200 with `ok: false` and the server's
    own message. Results show up to `max_rows` rows; `truncated` says when there were more.

    Args:
        database_id (UUID):
        body (ManagedDatabaseConsoleRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ManagedDatabaseConsoleResult
    """

    return sync_detailed(
        database_id=database_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    database_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ManagedDatabaseConsoleRequest,
) -> Response[Error | ManagedDatabaseConsoleResult]:
    """Run one statement in the database web console.

     ZDQ-04 S2. Runs ONE statement (SQL for PostgreSQL and MySQL, a command line for Valkey) as the
    customer's own database user, from inside the platform, so no IP allow-list entry is needed. **Read-
    only by default and the database enforces it**: PostgreSQL and MySQL run it in a read-only
    transaction that is always rolled back; Valkey accepts only read commands. `mode: write` commits and
    needs `databases.manage` as well. Gated on `databases.credentials.reveal` (the console signs in with
    that credential). Every run is audit-logged (`managed_db.console_run`) with the statement's hash and
    length, never its text. A statement the database refuses is a 200 with `ok: false` and the server's
    own message. Results show up to `max_rows` rows; `truncated` says when there were more.

    Args:
        database_id (UUID):
        body (ManagedDatabaseConsoleRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ManagedDatabaseConsoleResult]
    """

    kwargs = _get_kwargs(
        database_id=database_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    database_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ManagedDatabaseConsoleRequest,
) -> Error | ManagedDatabaseConsoleResult | None:
    """Run one statement in the database web console.

     ZDQ-04 S2. Runs ONE statement (SQL for PostgreSQL and MySQL, a command line for Valkey) as the
    customer's own database user, from inside the platform, so no IP allow-list entry is needed. **Read-
    only by default and the database enforces it**: PostgreSQL and MySQL run it in a read-only
    transaction that is always rolled back; Valkey accepts only read commands. `mode: write` commits and
    needs `databases.manage` as well. Gated on `databases.credentials.reveal` (the console signs in with
    that credential). Every run is audit-logged (`managed_db.console_run`) with the statement's hash and
    length, never its text. A statement the database refuses is a 200 with `ok: false` and the server's
    own message. Results show up to `max_rows` rows; `truncated` says when there were more.

    Args:
        database_id (UUID):
        body (ManagedDatabaseConsoleRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ManagedDatabaseConsoleResult
    """

    return (
        await asyncio_detailed(
            database_id=database_id,
            client=client,
            body=body,
        )
    ).parsed
