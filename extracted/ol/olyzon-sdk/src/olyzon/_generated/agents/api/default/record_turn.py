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
from ...models.payload_too_large import PayloadTooLarge
from ...models.server_error import ServerError
from ...models.turn_ack import TurnAck
from ...models.unauthorized import Unauthorized
from ...models.unsupported_media_type import UnsupportedMediaType
from ...types import UNSET, Response


def _get_kwargs(
    id: str,
    turn_id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/conversations/{id}/turns/{turn_id}".format(
            id=quote(str(id), safe=""),
            turn_id=quote(str(turn_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> (
    Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | PayloadTooLarge
    | ServerError
    | TurnAck
    | Unauthorized
    | UnsupportedMediaType
    | None
):
    if response.status_code == 200:
        response_200 = TurnAck.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Conflict.from_dict(response.json())

        return response_409

    if response.status_code == 413:
        response_413 = PayloadTooLarge.from_dict(response.json())

        return response_413

    if response.status_code == 415:
        response_415 = UnsupportedMediaType.from_dict(response.json())

        return response_415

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
    Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | PayloadTooLarge
    | ServerError
    | TurnAck
    | Unauthorized
    | UnsupportedMediaType
]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    id: str,
    turn_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[
    Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | PayloadTooLarge
    | ServerError
    | TurnAck
    | Unauthorized
    | UnsupportedMediaType
]:
    """Records a segment of a turn's lines (docs/adr/0008): NDJSON the agent
    runtime writes as the turn produces them, in one long request of at most
    60 s, its body unsigned and read as it arrives. Each line is numbered
    (`n`, from 1 in its turn) and recorded once, however often a segment is
    sent again. Only the agent runtime calls it, with the grant of the
    person whose message the turn answers (`worker-runtime.cedar`). The turn
    must be a batch the conversation worker sent in this conversation. A
    turn whose end is recorded takes no more lines, 409: the worker's
    watchdog ended it lost, or a later turn did (docs/adr/0013), and its
    runtime stops it.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        turn_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Conflict | Forbidden | InvalidRequest | NotFound | PayloadTooLarge | ServerError | TurnAck | Unauthorized | UnsupportedMediaType]
    """

    kwargs = _get_kwargs(
        id=id,
        turn_id=turn_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    id: str,
    turn_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> (
    Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | PayloadTooLarge
    | ServerError
    | TurnAck
    | Unauthorized
    | UnsupportedMediaType
    | None
):
    """Records a segment of a turn's lines (docs/adr/0008): NDJSON the agent
    runtime writes as the turn produces them, in one long request of at most
    60 s, its body unsigned and read as it arrives. Each line is numbered
    (`n`, from 1 in its turn) and recorded once, however often a segment is
    sent again. Only the agent runtime calls it, with the grant of the
    person whose message the turn answers (`worker-runtime.cedar`). The turn
    must be a batch the conversation worker sent in this conversation. A
    turn whose end is recorded takes no more lines, 409: the worker's
    watchdog ended it lost, or a later turn did (docs/adr/0013), and its
    runtime stops it.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        turn_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Conflict | Forbidden | InvalidRequest | NotFound | PayloadTooLarge | ServerError | TurnAck | Unauthorized | UnsupportedMediaType
    """

    return sync_detailed(
        id=id,
        turn_id=turn_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    id: str,
    turn_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[
    Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | PayloadTooLarge
    | ServerError
    | TurnAck
    | Unauthorized
    | UnsupportedMediaType
]:
    """Records a segment of a turn's lines (docs/adr/0008): NDJSON the agent
    runtime writes as the turn produces them, in one long request of at most
    60 s, its body unsigned and read as it arrives. Each line is numbered
    (`n`, from 1 in its turn) and recorded once, however often a segment is
    sent again. Only the agent runtime calls it, with the grant of the
    person whose message the turn answers (`worker-runtime.cedar`). The turn
    must be a batch the conversation worker sent in this conversation. A
    turn whose end is recorded takes no more lines, 409: the worker's
    watchdog ended it lost, or a later turn did (docs/adr/0013), and its
    runtime stops it.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        turn_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Conflict | Forbidden | InvalidRequest | NotFound | PayloadTooLarge | ServerError | TurnAck | Unauthorized | UnsupportedMediaType]
    """

    kwargs = _get_kwargs(
        id=id,
        turn_id=turn_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    id: str,
    turn_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> (
    Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | PayloadTooLarge
    | ServerError
    | TurnAck
    | Unauthorized
    | UnsupportedMediaType
    | None
):
    """Records a segment of a turn's lines (docs/adr/0008): NDJSON the agent
    runtime writes as the turn produces them, in one long request of at most
    60 s, its body unsigned and read as it arrives. Each line is numbered
    (`n`, from 1 in its turn) and recorded once, however often a segment is
    sent again. Only the agent runtime calls it, with the grant of the
    person whose message the turn answers (`worker-runtime.cedar`). The turn
    must be a batch the conversation worker sent in this conversation. A
    turn whose end is recorded takes no more lines, 409: the worker's
    watchdog ended it lost, or a later turn did (docs/adr/0013), and its
    runtime stops it.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        turn_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Conflict | Forbidden | InvalidRequest | NotFound | PayloadTooLarge | ServerError | TurnAck | Unauthorized | UnsupportedMediaType
    """

    return (
        await asyncio_detailed(
            id=id,
            turn_id=turn_id,
            client=client,
        )
    ).parsed
