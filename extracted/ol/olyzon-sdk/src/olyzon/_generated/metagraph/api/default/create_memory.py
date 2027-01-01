from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.memory import Memory
from ...models.new_memory import NewMemory
from ...models.not_found import NotFound
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...models.unavailable import Unavailable
from ...types import UNSET, Response


def _get_kwargs(
    *,
    body: NewMemory,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/graph/memories",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> (
    Forbidden | InvalidRequest | Memory | NotFound | ServerError | Unauthorized | Unavailable | None
):
    if response.status_code == 201:
        response_201 = Memory.from_dict(response.json())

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
    Forbidden | InvalidRequest | Memory | NotFound | ServerError | Unauthorized | Unavailable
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
    body: NewMemory,
) -> Response[
    Forbidden | InvalidRequest | Memory | NotFound | ServerError | Unauthorized | Unavailable
]:
    """Notes a memory of the node, created by the session's subject: at most 500
    per node (400 past them). Only through the MCP server: the agent writes
    it. 503 when Bedrock cannot embed it: nothing is written.

    Args:
        body (NewMemory): A memory to note: the node it is about, and its text.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | InvalidRequest | Memory | NotFound | ServerError | Unauthorized | Unavailable]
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
    body: NewMemory,
) -> (
    Forbidden | InvalidRequest | Memory | NotFound | ServerError | Unauthorized | Unavailable | None
):
    """Notes a memory of the node, created by the session's subject: at most 500
    per node (400 past them). Only through the MCP server: the agent writes
    it. 503 when Bedrock cannot embed it: nothing is written.

    Args:
        body (NewMemory): A memory to note: the node it is about, and its text.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | InvalidRequest | Memory | NotFound | ServerError | Unauthorized | Unavailable
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: NewMemory,
) -> Response[
    Forbidden | InvalidRequest | Memory | NotFound | ServerError | Unauthorized | Unavailable
]:
    """Notes a memory of the node, created by the session's subject: at most 500
    per node (400 past them). Only through the MCP server: the agent writes
    it. 503 when Bedrock cannot embed it: nothing is written.

    Args:
        body (NewMemory): A memory to note: the node it is about, and its text.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | InvalidRequest | Memory | NotFound | ServerError | Unauthorized | Unavailable]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: NewMemory,
) -> (
    Forbidden | InvalidRequest | Memory | NotFound | ServerError | Unauthorized | Unavailable | None
):
    """Notes a memory of the node, created by the session's subject: at most 500
    per node (400 past them). Only through the MCP server: the agent writes
    it. 503 when Bedrock cannot embed it: nothing is written.

    Args:
        body (NewMemory): A memory to note: the node it is about, and its text.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | InvalidRequest | Memory | NotFound | ServerError | Unauthorized | Unavailable
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
