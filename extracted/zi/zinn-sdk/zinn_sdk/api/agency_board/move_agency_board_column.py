from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agency_board_column_list import AgencyBoardColumnList
from ...models.agency_board_column_move import AgencyBoardColumnMove
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    board_id: UUID,
    column_id: UUID,
    *,
    body: AgencyBoardColumnMove,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/agency/boards/{board_id}/columns/{column_id}/move".format(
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
) -> AgencyBoardColumnList | Error | None:
    if response.status_code == 200:
        response_200 = AgencyBoardColumnList.from_dict(response.json())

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
) -> Response[AgencyBoardColumnList | Error]:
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
    body: AgencyBoardColumnMove,
) -> Response[AgencyBoardColumnList | Error]:
    """Reorder a column in the board's strip.

     ⛔⛔ A separate operation, because `PATCH` on a column no longer accepts `position` at all. It used
    to: it wrote the value and shifted no neighbour, so dragging the last column to the front left two
    columns claiming position 0 and the board fell back to `created_at` order — the write succeeded, the
    response was 200, and the column appeared not to have moved. This opens a gap and reindexes the
    strip, exactly as a card move does.

    ⭐ It returns the WHOLE strip rather than the moved column: a reorder renumbers every neighbour, so a
    response carrying one column would leave the caller holding stale positions for the rest.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        column_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyBoardColumnMove):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyBoardColumnList | Error]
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
    body: AgencyBoardColumnMove,
) -> AgencyBoardColumnList | Error | None:
    """Reorder a column in the board's strip.

     ⛔⛔ A separate operation, because `PATCH` on a column no longer accepts `position` at all. It used
    to: it wrote the value and shifted no neighbour, so dragging the last column to the front left two
    columns claiming position 0 and the board fell back to `created_at` order — the write succeeded, the
    response was 200, and the column appeared not to have moved. This opens a gap and reindexes the
    strip, exactly as a card move does.

    ⭐ It returns the WHOLE strip rather than the moved column: a reorder renumbers every neighbour, so a
    response carrying one column would leave the caller holding stale positions for the rest.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        column_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyBoardColumnMove):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyBoardColumnList | Error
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
    body: AgencyBoardColumnMove,
) -> Response[AgencyBoardColumnList | Error]:
    """Reorder a column in the board's strip.

     ⛔⛔ A separate operation, because `PATCH` on a column no longer accepts `position` at all. It used
    to: it wrote the value and shifted no neighbour, so dragging the last column to the front left two
    columns claiming position 0 and the board fell back to `created_at` order — the write succeeded, the
    response was 200, and the column appeared not to have moved. This opens a gap and reindexes the
    strip, exactly as a card move does.

    ⭐ It returns the WHOLE strip rather than the moved column: a reorder renumbers every neighbour, so a
    response carrying one column would leave the caller holding stale positions for the rest.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        column_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyBoardColumnMove):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyBoardColumnList | Error]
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
    body: AgencyBoardColumnMove,
) -> AgencyBoardColumnList | Error | None:
    """Reorder a column in the board's strip.

     ⛔⛔ A separate operation, because `PATCH` on a column no longer accepts `position` at all. It used
    to: it wrote the value and shifted no neighbour, so dragging the last column to the front left two
    columns claiming position 0 and the board fell back to `created_at` order — the write succeeded, the
    response was 200, and the column appeared not to have moved. This opens a gap and reindexes the
    strip, exactly as a card move does.

    ⭐ It returns the WHOLE strip rather than the moved column: a reorder renumbers every neighbour, so a
    response carrying one column would leave the caller holding stale positions for the rest.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        column_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyBoardColumnMove):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyBoardColumnList | Error
    """

    return (
        await asyncio_detailed(
            board_id=board_id,
            column_id=column_id,
            client=client,
            body=body,
        )
    ).parsed
