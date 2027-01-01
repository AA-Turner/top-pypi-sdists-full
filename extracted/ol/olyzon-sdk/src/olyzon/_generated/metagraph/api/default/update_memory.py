from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.memory import Memory
from ...models.memory_input import MemoryInput
from ...models.not_found import NotFound
from ...models.precondition_failed import PreconditionFailed
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...models.unavailable import Unavailable
from ...types import UNSET, Response, Unset


def _get_kwargs(
    id: str,
    *,
    body: MemoryInput,
    if_match: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(if_match, Unset):
        headers["If-Match"] = if_match

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/graph/memories/{id}".format(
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
    Forbidden
    | InvalidRequest
    | Memory
    | NotFound
    | PreconditionFailed
    | ServerError
    | Unauthorized
    | Unavailable
    | None
):
    if response.status_code == 200:
        response_200 = Memory.from_dict(response.json())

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

    if response.status_code == 412:
        response_412 = PreconditionFailed.from_dict(response.json())

        return response_412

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
    | Memory
    | NotFound
    | PreconditionFailed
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
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: MemoryInput,
    if_match: str | Unset = UNSET,
) -> Response[
    Forbidden
    | InvalidRequest
    | Memory
    | NotFound
    | PreconditionFailed
    | ServerError
    | Unauthorized
    | Unavailable
]:
    """Changes a memory's text, embedded again; its author and creation are
    kept. With `If-Match`, only if it is still at that version (412
    otherwise). Only through the MCP server.

    Args:
        id (str): A memory's ID: `mem_` and a UUIDv7.
        if_match (str | Unset):
        body (MemoryInput): A memory's new text.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | InvalidRequest | Memory | NotFound | PreconditionFailed | ServerError | Unauthorized | Unavailable]
    """

    kwargs = _get_kwargs(
        id=id,
        body=body,
        if_match=if_match,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: MemoryInput,
    if_match: str | Unset = UNSET,
) -> (
    Forbidden
    | InvalidRequest
    | Memory
    | NotFound
    | PreconditionFailed
    | ServerError
    | Unauthorized
    | Unavailable
    | None
):
    """Changes a memory's text, embedded again; its author and creation are
    kept. With `If-Match`, only if it is still at that version (412
    otherwise). Only through the MCP server.

    Args:
        id (str): A memory's ID: `mem_` and a UUIDv7.
        if_match (str | Unset):
        body (MemoryInput): A memory's new text.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | InvalidRequest | Memory | NotFound | PreconditionFailed | ServerError | Unauthorized | Unavailable
    """

    return sync_detailed(
        id=id,
        client=client,
        body=body,
        if_match=if_match,
    ).parsed


async def asyncio_detailed(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: MemoryInput,
    if_match: str | Unset = UNSET,
) -> Response[
    Forbidden
    | InvalidRequest
    | Memory
    | NotFound
    | PreconditionFailed
    | ServerError
    | Unauthorized
    | Unavailable
]:
    """Changes a memory's text, embedded again; its author and creation are
    kept. With `If-Match`, only if it is still at that version (412
    otherwise). Only through the MCP server.

    Args:
        id (str): A memory's ID: `mem_` and a UUIDv7.
        if_match (str | Unset):
        body (MemoryInput): A memory's new text.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | InvalidRequest | Memory | NotFound | PreconditionFailed | ServerError | Unauthorized | Unavailable]
    """

    kwargs = _get_kwargs(
        id=id,
        body=body,
        if_match=if_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: MemoryInput,
    if_match: str | Unset = UNSET,
) -> (
    Forbidden
    | InvalidRequest
    | Memory
    | NotFound
    | PreconditionFailed
    | ServerError
    | Unauthorized
    | Unavailable
    | None
):
    """Changes a memory's text, embedded again; its author and creation are
    kept. With `If-Match`, only if it is still at that version (412
    otherwise). Only through the MCP server.

    Args:
        id (str): A memory's ID: `mem_` and a UUIDv7.
        if_match (str | Unset):
        body (MemoryInput): A memory's new text.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | InvalidRequest | Memory | NotFound | PreconditionFailed | ServerError | Unauthorized | Unavailable
    """

    return (
        await asyncio_detailed(
            id=id,
            client=client,
            body=body,
            if_match=if_match,
        )
    ).parsed
