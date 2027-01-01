from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.not_found import NotFound
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response


def _get_kwargs(
    id: str,
    node_id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/conversations/{id}/resources/{node_id}".format(
            id=quote(str(id), safe=""),
            node_id=quote(str(node_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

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
) -> Response[Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    id: str,
    node_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]:
    """Closes an instance in the conversation, its folder unmounted by the agent
    before its next tool call: 404 for an instance the caller does not see,
    or one not open.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        node_id (str): A metagraph instance's ID: its entity's prefix and a UUIDv7.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
        node_id=node_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    id: str,
    node_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    """Closes an instance in the conversation, its folder unmounted by the agent
    before its next tool call: 404 for an instance the caller does not see,
    or one not open.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        node_id (str): A metagraph instance's ID: its entity's prefix and a UUIDv7.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
    """

    return sync_detailed(
        id=id,
        node_id=node_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    id: str,
    node_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]:
    """Closes an instance in the conversation, its folder unmounted by the agent
    before its next tool call: 404 for an instance the caller does not see,
    or one not open.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        node_id (str): A metagraph instance's ID: its entity's prefix and a UUIDv7.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
        node_id=node_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    id: str,
    node_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    """Closes an instance in the conversation, its folder unmounted by the agent
    before its next tool call: 404 for an instance the caller does not see,
    or one not open.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        node_id (str): A metagraph instance's ID: its entity's prefix and a UUIDv7.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            id=id,
            node_id=node_id,
            client=client,
        )
    ).parsed
