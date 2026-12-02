from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ai_move import AiMove
from ...models.error import Error
from ...models.schedule_ai_move_cutover_body import ScheduleAiMoveCutoverBody
from ...types import Response


def _get_kwargs(
    move_id: UUID,
    *,
    body: ScheduleAiMoveCutoverBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/migrations/ai-moves/{move_id}/schedule".format(
            move_id=quote(str(move_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AiMove | Error | None:
    if response.status_code == 200:
        response_200 = AiMove.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AiMove | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    move_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ScheduleAiMoveCutoverBody,
) -> Response[AiMove | Error]:
    """Book, move or clear the minute an AI Move switches over.

     The booked minute stands in for the GO and nothing else: the copy must still pass its preview and
    app checks, the latest changes are copied just before the switch, and any check that fails at that
    minute holds the switch and tells the customer on the move's ticket. A reminder is posted on the
    ticket 24 hours before. `at` must be at least 15 minutes and at most 30 days ahead (else 422);
    `null` clears the booking. A booked minute that has passed by more than an hour when the copy
    becomes ready is cleared (never a switch at a minute nobody chose). Refused with 409
    (`refusal.aiMove.scheduleClosed`) once a GO was given or the switch-over started. Requires
    `hosting.import.manage`.

    Args:
        move_id (UUID):
        body (ScheduleAiMoveCutoverBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiMove | Error]
    """

    kwargs = _get_kwargs(
        move_id=move_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    move_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ScheduleAiMoveCutoverBody,
) -> AiMove | Error | None:
    """Book, move or clear the minute an AI Move switches over.

     The booked minute stands in for the GO and nothing else: the copy must still pass its preview and
    app checks, the latest changes are copied just before the switch, and any check that fails at that
    minute holds the switch and tells the customer on the move's ticket. A reminder is posted on the
    ticket 24 hours before. `at` must be at least 15 minutes and at most 30 days ahead (else 422);
    `null` clears the booking. A booked minute that has passed by more than an hour when the copy
    becomes ready is cleared (never a switch at a minute nobody chose). Refused with 409
    (`refusal.aiMove.scheduleClosed`) once a GO was given or the switch-over started. Requires
    `hosting.import.manage`.

    Args:
        move_id (UUID):
        body (ScheduleAiMoveCutoverBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiMove | Error
    """

    return sync_detailed(
        move_id=move_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    move_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ScheduleAiMoveCutoverBody,
) -> Response[AiMove | Error]:
    """Book, move or clear the minute an AI Move switches over.

     The booked minute stands in for the GO and nothing else: the copy must still pass its preview and
    app checks, the latest changes are copied just before the switch, and any check that fails at that
    minute holds the switch and tells the customer on the move's ticket. A reminder is posted on the
    ticket 24 hours before. `at` must be at least 15 minutes and at most 30 days ahead (else 422);
    `null` clears the booking. A booked minute that has passed by more than an hour when the copy
    becomes ready is cleared (never a switch at a minute nobody chose). Refused with 409
    (`refusal.aiMove.scheduleClosed`) once a GO was given or the switch-over started. Requires
    `hosting.import.manage`.

    Args:
        move_id (UUID):
        body (ScheduleAiMoveCutoverBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiMove | Error]
    """

    kwargs = _get_kwargs(
        move_id=move_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    move_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ScheduleAiMoveCutoverBody,
) -> AiMove | Error | None:
    """Book, move or clear the minute an AI Move switches over.

     The booked minute stands in for the GO and nothing else: the copy must still pass its preview and
    app checks, the latest changes are copied just before the switch, and any check that fails at that
    minute holds the switch and tells the customer on the move's ticket. A reminder is posted on the
    ticket 24 hours before. `at` must be at least 15 minutes and at most 30 days ahead (else 422);
    `null` clears the booking. A booked minute that has passed by more than an hour when the copy
    becomes ready is cleared (never a switch at a minute nobody chose). Refused with 409
    (`refusal.aiMove.scheduleClosed`) once a GO was given or the switch-over started. Requires
    `hosting.import.manage`.

    Args:
        move_id (UUID):
        body (ScheduleAiMoveCutoverBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiMove | Error
    """

    return (
        await asyncio_detailed(
            move_id=move_id,
            client=client,
            body=body,
        )
    ).parsed
