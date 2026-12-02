from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.syndication_connection import SyndicationConnection
from ...models.syndication_connection_update import SyndicationConnectionUpdate
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: SyndicationConnectionUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/syndication/connections/{connection_id}".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SyndicationConnection | None:
    if response.status_code == 200:
        response_200 = SyndicationConnection.from_dict(response.json())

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
) -> Response[Error | SyndicationConnection]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SyndicationConnectionUpdate,
) -> Response[Error | SyndicationConnection]:
    """Rename a connection or replace its credential.

     ⛔ Omitting `credentials` KEEPS the stored credential rather than clearing it — a customer renaming a
    connection must not silently delete their token. Gated on `syndication.manage`.

    Args:
        connection_id (UUID):
        body (SyndicationConnectionUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SyndicationConnection]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SyndicationConnectionUpdate,
) -> Error | SyndicationConnection | None:
    """Rename a connection or replace its credential.

     ⛔ Omitting `credentials` KEEPS the stored credential rather than clearing it — a customer renaming a
    connection must not silently delete their token. Gated on `syndication.manage`.

    Args:
        connection_id (UUID):
        body (SyndicationConnectionUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SyndicationConnection
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SyndicationConnectionUpdate,
) -> Response[Error | SyndicationConnection]:
    """Rename a connection or replace its credential.

     ⛔ Omitting `credentials` KEEPS the stored credential rather than clearing it — a customer renaming a
    connection must not silently delete their token. Gated on `syndication.manage`.

    Args:
        connection_id (UUID):
        body (SyndicationConnectionUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SyndicationConnection]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SyndicationConnectionUpdate,
) -> Error | SyndicationConnection | None:
    """Rename a connection or replace its credential.

     ⛔ Omitting `credentials` KEEPS the stored credential rather than clearing it — a customer renaming a
    connection must not silently delete their token. Gated on `syndication.manage`.

    Args:
        connection_id (UUID):
        body (SyndicationConnectionUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SyndicationConnection
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
