from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.detach_container_database_response_200 import DetachContainerDatabaseResponse200
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    app_id: UUID,
    database_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/containers/{app_id}/databases/{database_id}".format(
            app_id=quote(str(app_id), safe=""),
            database_id=quote(str(database_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DetachContainerDatabaseResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = DetachContainerDatabaseResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 402:
        response_402 = Error.from_dict(response.json())

        return response_402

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
) -> Response[DetachContainerDatabaseResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    app_id: UUID,
    database_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DetachContainerDatabaseResponse200 | Error]:
    """Detach a managed database from the app.

     Removes the database's connection-string secrets from the app, and the certificate settings once no
    other attached database needs them, in one new release. A value the attachment had replaced is used
    again. When no other app in the organisation uses the database, the Zinn® Deploy addresses are taken
    off its allow-list; your own rules stay. The database and its data are untouched. Gated on
    `hosting.deploy.manage` and `databases.manage`. Audit-logged as `container.database_detached`.

    Args:
        app_id (UUID):
        database_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DetachContainerDatabaseResponse200 | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        database_id=database_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    app_id: UUID,
    database_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> DetachContainerDatabaseResponse200 | Error | None:
    """Detach a managed database from the app.

     Removes the database's connection-string secrets from the app, and the certificate settings once no
    other attached database needs them, in one new release. A value the attachment had replaced is used
    again. When no other app in the organisation uses the database, the Zinn® Deploy addresses are taken
    off its allow-list; your own rules stay. The database and its data are untouched. Gated on
    `hosting.deploy.manage` and `databases.manage`. Audit-logged as `container.database_detached`.

    Args:
        app_id (UUID):
        database_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DetachContainerDatabaseResponse200 | Error
    """

    return sync_detailed(
        app_id=app_id,
        database_id=database_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    database_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DetachContainerDatabaseResponse200 | Error]:
    """Detach a managed database from the app.

     Removes the database's connection-string secrets from the app, and the certificate settings once no
    other attached database needs them, in one new release. A value the attachment had replaced is used
    again. When no other app in the organisation uses the database, the Zinn® Deploy addresses are taken
    off its allow-list; your own rules stay. The database and its data are untouched. Gated on
    `hosting.deploy.manage` and `databases.manage`. Audit-logged as `container.database_detached`.

    Args:
        app_id (UUID):
        database_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DetachContainerDatabaseResponse200 | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        database_id=database_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    app_id: UUID,
    database_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> DetachContainerDatabaseResponse200 | Error | None:
    """Detach a managed database from the app.

     Removes the database's connection-string secrets from the app, and the certificate settings once no
    other attached database needs them, in one new release. A value the attachment had replaced is used
    again. When no other app in the organisation uses the database, the Zinn® Deploy addresses are taken
    off its allow-list; your own rules stay. The database and its data are untouched. Gated on
    `hosting.deploy.manage` and `databases.manage`. Audit-logged as `container.database_detached`.

    Args:
        app_id (UUID):
        database_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DetachContainerDatabaseResponse200 | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            database_id=database_id,
            client=client,
        )
    ).parsed
