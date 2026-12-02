from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.managed_database import ManagedDatabase
from ...models.managed_database_upgrade import ManagedDatabaseUpgrade
from ...types import Response


def _get_kwargs(
    database_id: UUID,
    *,
    body: ManagedDatabaseUpgrade,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/databases/{database_id}/upgrade".format(
            database_id=quote(str(database_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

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
    body: ManagedDatabaseUpgrade,
) -> Response[Error | ManagedDatabase]:
    """Move the database to a newer PostgreSQL major.

     Gated on `databases.manage`. Returns `202` — the upgrade runs as a durable workflow because the
    operator rolls the primary over to an upgraded replica, which takes minutes and must survive a
    deploy or the customer closing the tab. ⛔ Refused with 422 when the target is not a major we run,
    when it is not newer than the current one (downgrading is not possible), and — importantly — when
    **the database has never been backed up**: if a switchover goes wrong the way back is a restore, and
    a restore with no backup is not a way back.

    Args:
        database_id (UUID):
        body (ManagedDatabaseUpgrade):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ManagedDatabase]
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
    body: ManagedDatabaseUpgrade,
) -> Error | ManagedDatabase | None:
    """Move the database to a newer PostgreSQL major.

     Gated on `databases.manage`. Returns `202` — the upgrade runs as a durable workflow because the
    operator rolls the primary over to an upgraded replica, which takes minutes and must survive a
    deploy or the customer closing the tab. ⛔ Refused with 422 when the target is not a major we run,
    when it is not newer than the current one (downgrading is not possible), and — importantly — when
    **the database has never been backed up**: if a switchover goes wrong the way back is a restore, and
    a restore with no backup is not a way back.

    Args:
        database_id (UUID):
        body (ManagedDatabaseUpgrade):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ManagedDatabase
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
    body: ManagedDatabaseUpgrade,
) -> Response[Error | ManagedDatabase]:
    """Move the database to a newer PostgreSQL major.

     Gated on `databases.manage`. Returns `202` — the upgrade runs as a durable workflow because the
    operator rolls the primary over to an upgraded replica, which takes minutes and must survive a
    deploy or the customer closing the tab. ⛔ Refused with 422 when the target is not a major we run,
    when it is not newer than the current one (downgrading is not possible), and — importantly — when
    **the database has never been backed up**: if a switchover goes wrong the way back is a restore, and
    a restore with no backup is not a way back.

    Args:
        database_id (UUID):
        body (ManagedDatabaseUpgrade):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ManagedDatabase]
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
    body: ManagedDatabaseUpgrade,
) -> Error | ManagedDatabase | None:
    """Move the database to a newer PostgreSQL major.

     Gated on `databases.manage`. Returns `202` — the upgrade runs as a durable workflow because the
    operator rolls the primary over to an upgraded replica, which takes minutes and must survive a
    deploy or the customer closing the tab. ⛔ Refused with 422 when the target is not a major we run,
    when it is not newer than the current one (downgrading is not possible), and — importantly — when
    **the database has never been backed up**: if a switchover goes wrong the way back is a restore, and
    a restore with no backup is not a way back.

    Args:
        database_id (UUID):
        body (ManagedDatabaseUpgrade):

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
            body=body,
        )
    ).parsed
