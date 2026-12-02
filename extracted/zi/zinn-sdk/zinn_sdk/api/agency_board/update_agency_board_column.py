from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agency_board_column import AgencyBoardColumn
from ...models.agency_board_column_update import AgencyBoardColumnUpdate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    board_id: UUID,
    column_id: UUID,
    *,
    body: AgencyBoardColumnUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/agency/boards/{board_id}/columns/{column_id}".format(
            board_id=quote(str(board_id), safe=""),
            column_id=quote(str(column_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AgencyBoardColumn | Error | None:
    if response.status_code == 200:
        response_200 = AgencyBoardColumn.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AgencyBoardColumn | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    board_id: UUID,
    column_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AgencyBoardColumnUpdate,
) -> Response[AgencyBoardColumn | Error]:
    """Rename a column, change what the client sees, or make it the intake column.

     ⛔ Setting `visibility` to `internal` hides **every card in the column** from the client at once, by
    the AND rule — nothing is rewritten on the cards, so setting it back to `client` restores exactly
    the previous state rather than a guess at it.

    `is_intake: true` moves the client's "raise a request" column here; at most one column per board
    holds it, and the previous one is cleared in the same transaction.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        column_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyBoardColumnUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyBoardColumn | Error]
    """

    kwargs = _get_kwargs(
        board_id=board_id,
        column_id=column_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    board_id: UUID,
    column_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AgencyBoardColumnUpdate,
) -> AgencyBoardColumn | Error | None:
    """Rename a column, change what the client sees, or make it the intake column.

     ⛔ Setting `visibility` to `internal` hides **every card in the column** from the client at once, by
    the AND rule — nothing is rewritten on the cards, so setting it back to `client` restores exactly
    the previous state rather than a guess at it.

    `is_intake: true` moves the client's "raise a request" column here; at most one column per board
    holds it, and the previous one is cleared in the same transaction.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        column_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyBoardColumnUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyBoardColumn | Error
    """

    return sync_detailed(
        board_id=board_id,
        column_id=column_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    board_id: UUID,
    column_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AgencyBoardColumnUpdate,
) -> Response[AgencyBoardColumn | Error]:
    """Rename a column, change what the client sees, or make it the intake column.

     ⛔ Setting `visibility` to `internal` hides **every card in the column** from the client at once, by
    the AND rule — nothing is rewritten on the cards, so setting it back to `client` restores exactly
    the previous state rather than a guess at it.

    `is_intake: true` moves the client's "raise a request" column here; at most one column per board
    holds it, and the previous one is cleared in the same transaction.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        column_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyBoardColumnUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyBoardColumn | Error]
    """

    kwargs = _get_kwargs(
        board_id=board_id,
        column_id=column_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    board_id: UUID,
    column_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AgencyBoardColumnUpdate,
) -> AgencyBoardColumn | Error | None:
    """Rename a column, change what the client sees, or make it the intake column.

     ⛔ Setting `visibility` to `internal` hides **every card in the column** from the client at once, by
    the AND rule — nothing is rewritten on the cards, so setting it back to `client` restores exactly
    the previous state rather than a guess at it.

    `is_intake: true` moves the client's "raise a request" column here; at most one column per board
    holds it, and the previous one is cleared in the same transaction.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        column_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyBoardColumnUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyBoardColumn | Error
    """

    return (
        await asyncio_detailed(
            board_id=board_id,
            column_id=column_id,
            client=client,
            body=body,
        )
    ).parsed
