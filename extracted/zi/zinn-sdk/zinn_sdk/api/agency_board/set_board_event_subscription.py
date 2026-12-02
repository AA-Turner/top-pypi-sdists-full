from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.board_event_subscription import BoardEventSubscription
from ...models.board_event_subscription_write import BoardEventSubscriptionWrite
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    board_id: UUID,
    *,
    body: BoardEventSubscriptionWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/agency/boards/{board_id}/event-subscriptions".format(
            board_id=quote(str(board_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BoardEventSubscription | Error | None:
    if response.status_code == 200:
        response_200 = BoardEventSubscription.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = BoardEventSubscription.from_dict(response.json())

        return response_201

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
) -> Response[BoardEventSubscription | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    board_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BoardEventSubscriptionWrite,
) -> Response[BoardEventSubscription | Error]:
    """Turn a platform event on for this board.

     Opt-in, per board, off by default — nothing appears on a board nobody chose. One subscription per
    event type per board; posting the same event type again updates it.

    Cards land `internal` unless you say otherwise: a platform event names our own infrastructure and
    sometimes our own failures, and putting one in front of the agency's client should be a choice
    rather than a default.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BoardEventSubscriptionWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BoardEventSubscription | Error]
    """

    kwargs = _get_kwargs(
        board_id=board_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    board_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BoardEventSubscriptionWrite,
) -> BoardEventSubscription | Error | None:
    """Turn a platform event on for this board.

     Opt-in, per board, off by default — nothing appears on a board nobody chose. One subscription per
    event type per board; posting the same event type again updates it.

    Cards land `internal` unless you say otherwise: a platform event names our own infrastructure and
    sometimes our own failures, and putting one in front of the agency's client should be a choice
    rather than a default.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BoardEventSubscriptionWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BoardEventSubscription | Error
    """

    return sync_detailed(
        board_id=board_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    board_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BoardEventSubscriptionWrite,
) -> Response[BoardEventSubscription | Error]:
    """Turn a platform event on for this board.

     Opt-in, per board, off by default — nothing appears on a board nobody chose. One subscription per
    event type per board; posting the same event type again updates it.

    Cards land `internal` unless you say otherwise: a platform event names our own infrastructure and
    sometimes our own failures, and putting one in front of the agency's client should be a choice
    rather than a default.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BoardEventSubscriptionWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BoardEventSubscription | Error]
    """

    kwargs = _get_kwargs(
        board_id=board_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    board_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BoardEventSubscriptionWrite,
) -> BoardEventSubscription | Error | None:
    """Turn a platform event on for this board.

     Opt-in, per board, off by default — nothing appears on a board nobody chose. One subscription per
    event type per board; posting the same event type again updates it.

    Cards land `internal` unless you say otherwise: a platform event names our own infrastructure and
    sometimes our own failures, and putting one in front of the agency's client should be a choice
    rather than a default.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BoardEventSubscriptionWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BoardEventSubscription | Error
    """

    return (
        await asyncio_detailed(
            board_id=board_id,
            client=client,
            body=body,
        )
    ).parsed
