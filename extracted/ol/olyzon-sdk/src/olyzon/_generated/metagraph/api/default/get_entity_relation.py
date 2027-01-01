from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.not_found import NotFound
from ...models.relation import Relation
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response


def _get_kwargs(
    id: str,
    verb: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/graph/entities/{id}/relations/{verb}".format(
            id=quote(str(id), safe=""),
            verb=quote(str(verb), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Forbidden | InvalidRequest | NotFound | Relation | ServerError | Unauthorized | None:
    if response.status_code == 200:
        response_200 = Relation.from_dict(response.json())

        return response_200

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

    if response.status_code == 500:
        response_500 = ServerError.from_dict(response.json())

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Forbidden | InvalidRequest | NotFound | Relation | ServerError | Unauthorized]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    id: str,
    verb: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Forbidden | InvalidRequest | NotFound | Relation | ServerError | Unauthorized]:
    """A relation of an entity, with its version as `ETag`.

    Args:
        id (str): An entity's key: a snake_case word, its instances' entity, never changed; a
            workspace's starts with `x_`.
        verb (str): A relation's verb, or the verb read from its target: snake_case; a workspace's
            starts with `x_`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | InvalidRequest | NotFound | Relation | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
        verb=verb,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    id: str,
    verb: str,
    *,
    client: AuthenticatedClient | Client,
) -> Forbidden | InvalidRequest | NotFound | Relation | ServerError | Unauthorized | None:
    """A relation of an entity, with its version as `ETag`.

    Args:
        id (str): An entity's key: a snake_case word, its instances' entity, never changed; a
            workspace's starts with `x_`.
        verb (str): A relation's verb, or the verb read from its target: snake_case; a workspace's
            starts with `x_`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | InvalidRequest | NotFound | Relation | ServerError | Unauthorized
    """

    return sync_detailed(
        id=id,
        verb=verb,
        client=client,
    ).parsed


async def asyncio_detailed(
    id: str,
    verb: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Forbidden | InvalidRequest | NotFound | Relation | ServerError | Unauthorized]:
    """A relation of an entity, with its version as `ETag`.

    Args:
        id (str): An entity's key: a snake_case word, its instances' entity, never changed; a
            workspace's starts with `x_`.
        verb (str): A relation's verb, or the verb read from its target: snake_case; a workspace's
            starts with `x_`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | InvalidRequest | NotFound | Relation | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
        verb=verb,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    id: str,
    verb: str,
    *,
    client: AuthenticatedClient | Client,
) -> Forbidden | InvalidRequest | NotFound | Relation | ServerError | Unauthorized | None:
    """A relation of an entity, with its version as `ETag`.

    Args:
        id (str): An entity's key: a snake_case word, its instances' entity, never changed; a
            workspace's starts with `x_`.
        verb (str): A relation's verb, or the verb read from its target: snake_case; a workspace's
            starts with `x_`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | InvalidRequest | NotFound | Relation | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            id=id,
            verb=verb,
            client=client,
        )
    ).parsed
