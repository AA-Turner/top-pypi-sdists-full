from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.managed_database import ManagedDatabase
from ...types import Response


def _get_kwargs(
    database_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/databases/{database_id}".format(
            database_id=quote(str(database_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ManagedDatabase | None:
    if response.status_code == 202:
        response_202 = ManagedDatabase.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ManagedDatabase]:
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
) -> Response[Error | ManagedDatabase]:
    """Delete a managed database and its backups.

     Gated on `databases.manage`. Returns `202` — the instance moves to `deleting` and **stops accruing
    charges at that moment**, not when the last volume detaches; teardown latency is ours, not the
    customer's. ⛔ Irreversible: the cluster, its volumes and its backup chain all go.

    Args:
        database_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ManagedDatabase]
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
) -> Error | ManagedDatabase | None:
    """Delete a managed database and its backups.

     Gated on `databases.manage`. Returns `202` — the instance moves to `deleting` and **stops accruing
    charges at that moment**, not when the last volume detaches; teardown latency is ours, not the
    customer's. ⛔ Irreversible: the cluster, its volumes and its backup chain all go.

    Args:
        database_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ManagedDatabase
    """

    return sync_detailed(
        database_id=database_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    database_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ManagedDatabase]:
    """Delete a managed database and its backups.

     Gated on `databases.manage`. Returns `202` — the instance moves to `deleting` and **stops accruing
    charges at that moment**, not when the last volume detaches; teardown latency is ours, not the
    customer's. ⛔ Irreversible: the cluster, its volumes and its backup chain all go.

    Args:
        database_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ManagedDatabase]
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
) -> Error | ManagedDatabase | None:
    """Delete a managed database and its backups.

     Gated on `databases.manage`. Returns `202` — the instance moves to `deleting` and **stops accruing
    charges at that moment**, not when the last volume detaches; teardown latency is ours, not the
    customer's. ⛔ Irreversible: the cluster, its volumes and its backup chain all go.

    Args:
        database_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ManagedDatabase
    """

    return (
        await asyncio_detailed(
            database_id=database_id,
            client=client,
        )
    ).parsed
