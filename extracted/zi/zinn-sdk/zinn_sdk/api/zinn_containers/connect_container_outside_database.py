from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.connect_container_outside_database_body import ConnectContainerOutsideDatabaseBody
from ...models.connect_container_outside_database_response_202 import ConnectContainerOutsideDatabaseResponse202
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    app_id: UUID,
    *,
    body: ConnectContainerOutsideDatabaseBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/containers/{app_id}/outside-database".format(
            app_id=quote(str(app_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ConnectContainerOutsideDatabaseResponse202 | Error | None:
    if response.status_code == 202:
        response_202 = ConnectContainerOutsideDatabaseResponse202.from_dict(response.json())

        return response_202

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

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
) -> Response[ConnectContainerOutsideDatabaseResponse202 | Error]:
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
    body: ConnectContainerOutsideDatabaseBody,
) -> Response[ConnectContainerOutsideDatabaseResponse202 | Error]:
    """Save the address of a database that runs somewhere else as a secret of the app.

     Gated on `hosting.deploy.manage` and `databases.manage`. A running app gets a new release with the
    secret. The value is never returned. Audit-logged as `container.outside_database_connected`, without
    the value.

    Args:
        app_id (UUID):
        body (ConnectContainerOutsideDatabaseBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectContainerOutsideDatabaseResponse202 | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ConnectContainerOutsideDatabaseBody,
) -> ConnectContainerOutsideDatabaseResponse202 | Error | None:
    """Save the address of a database that runs somewhere else as a secret of the app.

     Gated on `hosting.deploy.manage` and `databases.manage`. A running app gets a new release with the
    secret. The value is never returned. Audit-logged as `container.outside_database_connected`, without
    the value.

    Args:
        app_id (UUID):
        body (ConnectContainerOutsideDatabaseBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectContainerOutsideDatabaseResponse202 | Error
    """

    return sync_detailed(
        app_id=app_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ConnectContainerOutsideDatabaseBody,
) -> Response[ConnectContainerOutsideDatabaseResponse202 | Error]:
    """Save the address of a database that runs somewhere else as a secret of the app.

     Gated on `hosting.deploy.manage` and `databases.manage`. A running app gets a new release with the
    secret. The value is never returned. Audit-logged as `container.outside_database_connected`, without
    the value.

    Args:
        app_id (UUID):
        body (ConnectContainerOutsideDatabaseBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectContainerOutsideDatabaseResponse202 | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ConnectContainerOutsideDatabaseBody,
) -> ConnectContainerOutsideDatabaseResponse202 | Error | None:
    """Save the address of a database that runs somewhere else as a secret of the app.

     Gated on `hosting.deploy.manage` and `databases.manage`. A running app gets a new release with the
    secret. The value is never returned. Audit-logged as `container.outside_database_connected`, without
    the value.

    Args:
        app_id (UUID):
        body (ConnectContainerOutsideDatabaseBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectContainerOutsideDatabaseResponse202 | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
            body=body,
        )
    ).parsed
