from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ai_move import AiMove
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    move_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/migrations/ai-moves/{move_id}/restart".format(
            move_id=quote(str(move_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AiMove | Error | None:
    if response.status_code == 201:
        response_201 = AiMove.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[AiMove | Error]:
    """Start this AI Move again from the beginning, as a fresh move.

     Owner row 1107#24. The fresh move keeps the same site, the access already given and the same ticket;
    this one is cancelled (its unfinished copy is stopped) and points to the new one in `restarted_as`.
    Nothing at the old host is changed. Refused with 409 once the move is done or cancelled
    (`refusal.aiMove.finished`), once its switch-over has started (`refusal.aiMove.switchStarted`), or
    when its access was already deleted (`refusal.aiMove.accessGone` — start a new move instead).
    Requires `hosting.import.manage`.

    Args:
        move_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiMove | Error]
    """

    kwargs = _get_kwargs(
        move_id=move_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    move_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AiMove | Error | None:
    """Start this AI Move again from the beginning, as a fresh move.

     Owner row 1107#24. The fresh move keeps the same site, the access already given and the same ticket;
    this one is cancelled (its unfinished copy is stopped) and points to the new one in `restarted_as`.
    Nothing at the old host is changed. Refused with 409 once the move is done or cancelled
    (`refusal.aiMove.finished`), once its switch-over has started (`refusal.aiMove.switchStarted`), or
    when its access was already deleted (`refusal.aiMove.accessGone` — start a new move instead).
    Requires `hosting.import.manage`.

    Args:
        move_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiMove | Error
    """

    return sync_detailed(
        move_id=move_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    move_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AiMove | Error]:
    """Start this AI Move again from the beginning, as a fresh move.

     Owner row 1107#24. The fresh move keeps the same site, the access already given and the same ticket;
    this one is cancelled (its unfinished copy is stopped) and points to the new one in `restarted_as`.
    Nothing at the old host is changed. Refused with 409 once the move is done or cancelled
    (`refusal.aiMove.finished`), once its switch-over has started (`refusal.aiMove.switchStarted`), or
    when its access was already deleted (`refusal.aiMove.accessGone` — start a new move instead).
    Requires `hosting.import.manage`.

    Args:
        move_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiMove | Error]
    """

    kwargs = _get_kwargs(
        move_id=move_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    move_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AiMove | Error | None:
    """Start this AI Move again from the beginning, as a fresh move.

     Owner row 1107#24. The fresh move keeps the same site, the access already given and the same ticket;
    this one is cancelled (its unfinished copy is stopped) and points to the new one in `restarted_as`.
    Nothing at the old host is changed. Refused with 409 once the move is done or cancelled
    (`refusal.aiMove.finished`), once its switch-over has started (`refusal.aiMove.switchStarted`), or
    when its access was already deleted (`refusal.aiMove.accessGone` — start a new move instead).
    Requires `hosting.import.manage`.

    Args:
        move_id (UUID):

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
        )
    ).parsed
