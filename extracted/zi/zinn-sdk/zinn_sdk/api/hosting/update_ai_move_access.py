from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ai_move import AiMove
from ...models.error import Error
from ...models.update_ai_move_access_body import UpdateAiMoveAccessBody
from ...types import Response


def _get_kwargs(
    move_id: UUID,
    *,
    body: UpdateAiMoveAccessBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/migrations/ai-moves/{move_id}/access".format(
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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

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
    body: UpdateAiMoveAccessBody,
) -> Response[AiMove | Error]:
    """Send fresh access for an AI Move (the secure form).

     The answer to the ticket's "please send fresh access": written straight to Vault, merged with what
    was given before, and the move carries on by itself. Never send a password on the ticket. Requires
    `hosting.import.manage`.

    Args:
        move_id (UUID):
        body (UpdateAiMoveAccessBody):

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
    body: UpdateAiMoveAccessBody,
) -> AiMove | Error | None:
    """Send fresh access for an AI Move (the secure form).

     The answer to the ticket's "please send fresh access": written straight to Vault, merged with what
    was given before, and the move carries on by itself. Never send a password on the ticket. Requires
    `hosting.import.manage`.

    Args:
        move_id (UUID):
        body (UpdateAiMoveAccessBody):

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
    body: UpdateAiMoveAccessBody,
) -> Response[AiMove | Error]:
    """Send fresh access for an AI Move (the secure form).

     The answer to the ticket's "please send fresh access": written straight to Vault, merged with what
    was given before, and the move carries on by itself. Never send a password on the ticket. Requires
    `hosting.import.manage`.

    Args:
        move_id (UUID):
        body (UpdateAiMoveAccessBody):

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
    body: UpdateAiMoveAccessBody,
) -> AiMove | Error | None:
    """Send fresh access for an AI Move (the secure form).

     The answer to the ticket's "please send fresh access": written straight to Vault, merged with what
    was given before, and the move carries on by itself. Never send a password on the ticket. Requires
    `hosting.import.manage`.

    Args:
        move_id (UUID):
        body (UpdateAiMoveAccessBody):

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
