from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.conflict import Conflict
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.not_found import NotFound
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...models.unavailable import Unavailable
from ...types import UNSET, Response


def _get_kwargs(
    session_id: str,
    command_id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sessions/{session_id}/commands/{command_id}/stop".format(
            session_id=quote(str(session_id), safe=""),
            command_id=quote(str(command_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> (
    Any
    | Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | ServerError
    | Unauthorized
    | Unavailable
    | None
):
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

    if response.status_code == 409:
        response_409 = Conflict.from_dict(response.json())

        return response_409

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
    Any
    | Conflict
    | Forbidden
    | InvalidRequest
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
    session_id: str,
    command_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[
    Any
    | Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | ServerError
    | Unauthorized
    | Unavailable
]:
    """Stops a command run with an `id`, killing everything it started: its
    stream then ends with its result, `exitCode` null. Answered 204 at once,
    and for a command that already ended; 404 and 503 as `followCommand`. For
    who may run commands.

    Args:
        session_id (str): A session's ID, as its caller gives it (a worker's, its job's): 33
            characters at least.
        command_id (str): A command's name, its caller's to choose, unique within its session.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Conflict | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | Unavailable]
    """

    kwargs = _get_kwargs(
        session_id=session_id,
        command_id=command_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    session_id: str,
    command_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> (
    Any
    | Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | ServerError
    | Unauthorized
    | Unavailable
    | None
):
    """Stops a command run with an `id`, killing everything it started: its
    stream then ends with its result, `exitCode` null. Answered 204 at once,
    and for a command that already ended; 404 and 503 as `followCommand`. For
    who may run commands.

    Args:
        session_id (str): A session's ID, as its caller gives it (a worker's, its job's): 33
            characters at least.
        command_id (str): A command's name, its caller's to choose, unique within its session.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Conflict | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | Unavailable
    """

    return sync_detailed(
        session_id=session_id,
        command_id=command_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    session_id: str,
    command_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[
    Any
    | Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | ServerError
    | Unauthorized
    | Unavailable
]:
    """Stops a command run with an `id`, killing everything it started: its
    stream then ends with its result, `exitCode` null. Answered 204 at once,
    and for a command that already ended; 404 and 503 as `followCommand`. For
    who may run commands.

    Args:
        session_id (str): A session's ID, as its caller gives it (a worker's, its job's): 33
            characters at least.
        command_id (str): A command's name, its caller's to choose, unique within its session.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Conflict | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | Unavailable]
    """

    kwargs = _get_kwargs(
        session_id=session_id,
        command_id=command_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    session_id: str,
    command_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> (
    Any
    | Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | ServerError
    | Unauthorized
    | Unavailable
    | None
):
    """Stops a command run with an `id`, killing everything it started: its
    stream then ends with its result, `exitCode` null. Answered 204 at once,
    and for a command that already ended; 404 and 503 as `followCommand`. For
    who may run commands.

    Args:
        session_id (str): A session's ID, as its caller gives it (a worker's, its job's): 33
            characters at least.
        command_id (str): A command's name, its caller's to choose, unique within its session.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Conflict | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | Unavailable
    """

    return (
        await asyncio_detailed(
            session_id=session_id,
            command_id=command_id,
            client=client,
        )
    ).parsed
