from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.memory_search import MemorySearch
from ...models.memory_search_results import MemorySearchResults
from ...models.not_found import NotFound
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...models.unavailable import Unavailable
from ...types import UNSET, Response


def _get_kwargs(
    *,
    body: MemorySearch,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/graph/memories/search",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> (
    Forbidden
    | InvalidRequest
    | MemorySearchResults
    | NotFound
    | ServerError
    | Unauthorized
    | Unavailable
    | None
):
    if response.status_code == 200:
        response_200 = MemorySearchResults.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Unavailable.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[
    Forbidden
    | InvalidRequest
    | MemorySearchResults
    | NotFound
    | ServerError
    | Unauthorized
    | Unavailable
]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MemorySearch,
) -> Response[
    Forbidden
    | InvalidRequest
    | MemorySearchResults
    | NotFound
    | ServerError
    | Unauthorized
    | Unavailable
]:
    """The workspace's memories nearest to `query` by meaning, embedded as
    memories are, or only those of the nodes under `projectId`: nearest
    first, no cursor (a search narrows by its words), only those of the
    nodes the caller sees. 404 when `projectId` is no node of the workspace
    the caller sees, 400 when it is no project; 503 when Bedrock cannot
    embed the query.

    Args:
        body (MemorySearch): A semantic search of the workspace's memories.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | InvalidRequest | MemorySearchResults | NotFound | ServerError | Unauthorized | Unavailable]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: MemorySearch,
) -> (
    Forbidden
    | InvalidRequest
    | MemorySearchResults
    | NotFound
    | ServerError
    | Unauthorized
    | Unavailable
    | None
):
    """The workspace's memories nearest to `query` by meaning, embedded as
    memories are, or only those of the nodes under `projectId`: nearest
    first, no cursor (a search narrows by its words), only those of the
    nodes the caller sees. 404 when `projectId` is no node of the workspace
    the caller sees, 400 when it is no project; 503 when Bedrock cannot
    embed the query.

    Args:
        body (MemorySearch): A semantic search of the workspace's memories.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | InvalidRequest | MemorySearchResults | NotFound | ServerError | Unauthorized | Unavailable
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MemorySearch,
) -> Response[
    Forbidden
    | InvalidRequest
    | MemorySearchResults
    | NotFound
    | ServerError
    | Unauthorized
    | Unavailable
]:
    """The workspace's memories nearest to `query` by meaning, embedded as
    memories are, or only those of the nodes under `projectId`: nearest
    first, no cursor (a search narrows by its words), only those of the
    nodes the caller sees. 404 when `projectId` is no node of the workspace
    the caller sees, 400 when it is no project; 503 when Bedrock cannot
    embed the query.

    Args:
        body (MemorySearch): A semantic search of the workspace's memories.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | InvalidRequest | MemorySearchResults | NotFound | ServerError | Unauthorized | Unavailable]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: MemorySearch,
) -> (
    Forbidden
    | InvalidRequest
    | MemorySearchResults
    | NotFound
    | ServerError
    | Unauthorized
    | Unavailable
    | None
):
    """The workspace's memories nearest to `query` by meaning, embedded as
    memories are, or only those of the nodes under `projectId`: nearest
    first, no cursor (a search narrows by its words), only those of the
    nodes the caller sees. 404 when `projectId` is no node of the workspace
    the caller sees, 400 when it is no project; 503 when Bedrock cannot
    embed the query.

    Args:
        body (MemorySearch): A semantic search of the workspace's memories.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | InvalidRequest | MemorySearchResults | NotFound | ServerError | Unauthorized | Unavailable
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
