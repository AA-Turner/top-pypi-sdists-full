from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_control_ai_move_body import AdminControlAiMoveBody
from ...models.ai_move_staff import AiMoveStaff
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    move_id: UUID,
    *,
    body: AdminControlAiMoveBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/ai-moves/{move_id}/control".format(
            move_id=quote(str(move_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AiMoveStaff | Error | None:
    if response.status_code == 200:
        response_200 = AiMoveStaff.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AiMoveStaff | Error]:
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
    body: AdminControlAiMoveBody,
) -> Response[AiMoveStaff | Error]:
    """Pause, resume, retry, take over, release, cancel or GO an AI Move (staff).

     The oversight. A take-over stops the AI posting to the customer; the ticket is then a person's.
    Every action is an internal note on the ticket and an audit row. Requires staff `extras.fulfil`. A
    `retry` of a move whose copy FAILED after its estate was applied (proven from the copy run's own
    Temporal history) re-runs the copy from its fix-up only (adopt, checks, finish), never copying
    again; the audit row's `readopt` says whether it started or why not (docs/486 §8.3i).

    Args:
        move_id (UUID):
        body (AdminControlAiMoveBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiMoveStaff | Error]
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
    body: AdminControlAiMoveBody,
) -> AiMoveStaff | Error | None:
    """Pause, resume, retry, take over, release, cancel or GO an AI Move (staff).

     The oversight. A take-over stops the AI posting to the customer; the ticket is then a person's.
    Every action is an internal note on the ticket and an audit row. Requires staff `extras.fulfil`. A
    `retry` of a move whose copy FAILED after its estate was applied (proven from the copy run's own
    Temporal history) re-runs the copy from its fix-up only (adopt, checks, finish), never copying
    again; the audit row's `readopt` says whether it started or why not (docs/486 §8.3i).

    Args:
        move_id (UUID):
        body (AdminControlAiMoveBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiMoveStaff | Error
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
    body: AdminControlAiMoveBody,
) -> Response[AiMoveStaff | Error]:
    """Pause, resume, retry, take over, release, cancel or GO an AI Move (staff).

     The oversight. A take-over stops the AI posting to the customer; the ticket is then a person's.
    Every action is an internal note on the ticket and an audit row. Requires staff `extras.fulfil`. A
    `retry` of a move whose copy FAILED after its estate was applied (proven from the copy run's own
    Temporal history) re-runs the copy from its fix-up only (adopt, checks, finish), never copying
    again; the audit row's `readopt` says whether it started or why not (docs/486 §8.3i).

    Args:
        move_id (UUID):
        body (AdminControlAiMoveBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiMoveStaff | Error]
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
    body: AdminControlAiMoveBody,
) -> AiMoveStaff | Error | None:
    """Pause, resume, retry, take over, release, cancel or GO an AI Move (staff).

     The oversight. A take-over stops the AI posting to the customer; the ticket is then a person's.
    Every action is an internal note on the ticket and an audit row. Requires staff `extras.fulfil`. A
    `retry` of a move whose copy FAILED after its estate was applied (proven from the copy run's own
    Temporal history) re-runs the copy from its fix-up only (adopt, checks, finish), never copying
    again; the audit row's `readopt` says whether it started or why not (docs/486 §8.3i).

    Args:
        move_id (UUID):
        body (AdminControlAiMoveBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiMoveStaff | Error
    """

    return (
        await asyncio_detailed(
            move_id=move_id,
            client=client,
            body=body,
        )
    ).parsed
