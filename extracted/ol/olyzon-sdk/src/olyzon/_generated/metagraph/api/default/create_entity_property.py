from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.conflict import Conflict
from ...models.entity_property import EntityProperty
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.new_entity_property import NewEntityProperty
from ...models.not_found import NotFound
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response


def _get_kwargs(
    id: str,
    *,
    body: NewEntityProperty,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/graph/entities/{id}/properties".format(
            id=quote(str(id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> (
    Conflict
    | EntityProperty
    | Forbidden
    | InvalidRequest
    | NotFound
    | ServerError
    | Unauthorized
    | None
):
    if response.status_code == 201:
        response_201 = EntityProperty.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = InvalidRequest.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Unauthorized.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Forbidden.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = NotFound.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Conflict.from_dict(response.json())

        return response_409

    if response.status_code == 500:
        response_500 = ServerError.from_dict(response.json())

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[
    Conflict | EntityProperty | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: NewEntityProperty,
) -> Response[
    Conflict | EntityProperty | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
]:
    """Creates a workspace's property on an entity, created by the session's
    subject: 409 when the entity has its key or when it is required while an
    instance lacks it, 400 past 100 of the workspace's properties on the
    entity.

    Args:
        id (str): An entity's key: a snake_case word, its instances' entity, never changed; a
            workspace's starts with `x_`.
        body (NewEntityProperty): A workspace's property to create on an entity: its settings
            given with
            its type only (`select` for a select, `number` for a number, `date` for a
            date).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Conflict | EntityProperty | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: NewEntityProperty,
) -> (
    Conflict
    | EntityProperty
    | Forbidden
    | InvalidRequest
    | NotFound
    | ServerError
    | Unauthorized
    | None
):
    """Creates a workspace's property on an entity, created by the session's
    subject: 409 when the entity has its key or when it is required while an
    instance lacks it, 400 past 100 of the workspace's properties on the
    entity.

    Args:
        id (str): An entity's key: a snake_case word, its instances' entity, never changed; a
            workspace's starts with `x_`.
        body (NewEntityProperty): A workspace's property to create on an entity: its settings
            given with
            its type only (`select` for a select, `number` for a number, `date` for a
            date).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Conflict | EntityProperty | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
    """

    return sync_detailed(
        id=id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: NewEntityProperty,
) -> Response[
    Conflict | EntityProperty | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
]:
    """Creates a workspace's property on an entity, created by the session's
    subject: 409 when the entity has its key or when it is required while an
    instance lacks it, 400 past 100 of the workspace's properties on the
    entity.

    Args:
        id (str): An entity's key: a snake_case word, its instances' entity, never changed; a
            workspace's starts with `x_`.
        body (NewEntityProperty): A workspace's property to create on an entity: its settings
            given with
            its type only (`select` for a select, `number` for a number, `date` for a
            date).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Conflict | EntityProperty | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: NewEntityProperty,
) -> (
    Conflict
    | EntityProperty
    | Forbidden
    | InvalidRequest
    | NotFound
    | ServerError
    | Unauthorized
    | None
):
    """Creates a workspace's property on an entity, created by the session's
    subject: 409 when the entity has its key or when it is required while an
    instance lacks it, 400 past 100 of the workspace's properties on the
    entity.

    Args:
        id (str): An entity's key: a snake_case word, its instances' entity, never changed; a
            workspace's starts with `x_`.
        body (NewEntityProperty): A workspace's property to create on an entity: its settings
            given with
            its type only (`select` for a select, `number` for a number, `date` for a
            date).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Conflict | EntityProperty | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            id=id,
            client=client,
            body=body,
        )
    ).parsed
