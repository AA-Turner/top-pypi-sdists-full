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
        "url": "/v1/migrations/ai-moves/{move_id}/go".format(
            move_id=quote(str(move_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AiMove | Error | None:
    if response.status_code == 202:
        response_202 = AiMove.from_dict(response.json())

        return response_202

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
    """Switch an AI Move over now (the GO).

     The same consent as replying GO on the move's ticket. Refused with 409 unless the copy has passed
    its preview and app checks (`stage` is `awaiting_cutover`), and refused with 409 once the customer
    put the replaced site back (the copy was restored over); the live check follows the switch-over and
    the move is `done` only when the customer's own domain reaches our server. Requires
    `hosting.import.manage`.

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
    """Switch an AI Move over now (the GO).

     The same consent as replying GO on the move's ticket. Refused with 409 unless the copy has passed
    its preview and app checks (`stage` is `awaiting_cutover`), and refused with 409 once the customer
    put the replaced site back (the copy was restored over); the live check follows the switch-over and
    the move is `done` only when the customer's own domain reaches our server. Requires
    `hosting.import.manage`.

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
    """Switch an AI Move over now (the GO).

     The same consent as replying GO on the move's ticket. Refused with 409 unless the copy has passed
    its preview and app checks (`stage` is `awaiting_cutover`), and refused with 409 once the customer
    put the replaced site back (the copy was restored over); the live check follows the switch-over and
    the move is `done` only when the customer's own domain reaches our server. Requires
    `hosting.import.manage`.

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
    """Switch an AI Move over now (the GO).

     The same consent as replying GO on the move's ticket. Refused with 409 unless the copy has passed
    its preview and app checks (`stage` is `awaiting_cutover`), and refused with 409 once the customer
    put the replaced site back (the copy was restored over); the live check follows the switch-over and
    the move is `done` only when the customer's own domain reaches our server. Requires
    `hosting.import.manage`.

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
