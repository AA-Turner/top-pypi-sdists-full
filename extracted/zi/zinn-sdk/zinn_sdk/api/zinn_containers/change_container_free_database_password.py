from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_free_database import ContainerFreeDatabase
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    app_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/containers/{app_id}/free-database/password".format(
            app_id=quote(str(app_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ContainerFreeDatabase | Error | None:
    if response.status_code == 202:
        response_202 = ContainerFreeDatabase.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ContainerFreeDatabase | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ContainerFreeDatabase | Error]:
    """Make a new password for the free database.

     Gated on `hosting.deploy.manage`, `databases.manage` and `databases.credentials.reveal`. The
    database and the app restart, and the app cannot reach its database meanwhile (`status` is
    `changing`). `last_change` says how it ended. Audit-logged as `container.free_database_password`.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerFreeDatabase | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ContainerFreeDatabase | Error | None:
    """Make a new password for the free database.

     Gated on `hosting.deploy.manage`, `databases.manage` and `databases.credentials.reveal`. The
    database and the app restart, and the app cannot reach its database meanwhile (`status` is
    `changing`). `last_change` says how it ended. Audit-logged as `container.free_database_password`.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerFreeDatabase | Error
    """

    return sync_detailed(
        app_id=app_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ContainerFreeDatabase | Error]:
    """Make a new password for the free database.

     Gated on `hosting.deploy.manage`, `databases.manage` and `databases.credentials.reveal`. The
    database and the app restart, and the app cannot reach its database meanwhile (`status` is
    `changing`). `last_change` says how it ended. Audit-logged as `container.free_database_password`.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerFreeDatabase | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ContainerFreeDatabase | Error | None:
    """Make a new password for the free database.

     Gated on `hosting.deploy.manage`, `databases.manage` and `databases.credentials.reveal`. The
    database and the app restart, and the app cannot reach its database meanwhile (`status` is
    `changing`). `last_change` says how it ended. Audit-logged as `container.free_database_password`.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerFreeDatabase | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
        )
    ).parsed
