from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agency_board_card import AgencyBoardCard
from ...models.agency_board_card_move import AgencyBoardCardMove
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    board_id: UUID,
    card_id: UUID,
    *,
    body: AgencyBoardCardMove,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/agency/boards/{board_id}/cards/{card_id}/move".format(
            board_id=quote(str(board_id), safe=""),
            card_id=quote(str(card_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AgencyBoardCard | Error | None:
    if response.status_code == 200:
        response_200 = AgencyBoardCard.from_dict(response.json())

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
) -> Response[AgencyBoardCard | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    board_id: UUID,
    card_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AgencyBoardCardMove,
) -> Response[AgencyBoardCard | Error]:
    """Move a card to a column and position.

     ⛔ The card's own `visibility` is untouched. Moving a shared card into an internal column hides it
    (the AND), and moving it back reveals exactly what it was — the decision about *this card* survives
    a change to the *pipeline*.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        card_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyBoardCardMove):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyBoardCard | Error]
    """

    kwargs = _get_kwargs(
        board_id=board_id,
        card_id=card_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    board_id: UUID,
    card_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AgencyBoardCardMove,
) -> AgencyBoardCard | Error | None:
    """Move a card to a column and position.

     ⛔ The card's own `visibility` is untouched. Moving a shared card into an internal column hides it
    (the AND), and moving it back reveals exactly what it was — the decision about *this card* survives
    a change to the *pipeline*.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        card_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyBoardCardMove):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyBoardCard | Error
    """

    return sync_detailed(
        board_id=board_id,
        card_id=card_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    board_id: UUID,
    card_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AgencyBoardCardMove,
) -> Response[AgencyBoardCard | Error]:
    """Move a card to a column and position.

     ⛔ The card's own `visibility` is untouched. Moving a shared card into an internal column hides it
    (the AND), and moving it back reveals exactly what it was — the decision about *this card* survives
    a change to the *pipeline*.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        card_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyBoardCardMove):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyBoardCard | Error]
    """

    kwargs = _get_kwargs(
        board_id=board_id,
        card_id=card_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    board_id: UUID,
    card_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AgencyBoardCardMove,
) -> AgencyBoardCard | Error | None:
    """Move a card to a column and position.

     ⛔ The card's own `visibility` is untouched. Moving a shared card into an internal column hides it
    (the AND), and moving it back reveals exactly what it was — the decision about *this card* survives
    a change to the *pipeline*.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        card_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyBoardCardMove):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyBoardCard | Error
    """

    return (
        await asyncio_detailed(
            board_id=board_id,
            card_id=card_id,
            client=client,
            body=body,
        )
    ).parsed
