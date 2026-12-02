from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agency_board_ai_run import AgencyBoardAiRun
from ...models.agency_board_ai_run_request import AgencyBoardAiRunRequest
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    board_id: UUID,
    *,
    body: AgencyBoardAiRunRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/agency/boards/{board_id}/ai/run".format(
            board_id=quote(str(board_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AgencyBoardAiRun | Error | None:
    if response.status_code == 200:
        response_200 = AgencyBoardAiRun.from_dict(response.json())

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
) -> Response[AgencyBoardAiRun | Error]:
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
    body: AgencyBoardAiRunRequest,
) -> Response[AgencyBoardAiRun | Error]:
    """Run one AI function on this board.

     Runs a board AI function and returns its output.

    **A refusal to spend is a `200`, not a `4xx`.** When the org has no AI credit, no
    provider key, or is not in good standing, the response carries `skipped: true` with a
    `skipReason` and a customer-readable `text` — because the customer asked and we told
    them why not, which is a complete answer rather than a fault in their request.

    ⛔ A client reading `200` as "it ran" will record a success for a call that did
    nothing. **Read `skipped`.**

    `apply` defaults to `false`: AI on a board proposes and a person commits.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyBoardAiRunRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyBoardAiRun | Error]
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
    body: AgencyBoardAiRunRequest,
) -> AgencyBoardAiRun | Error | None:
    """Run one AI function on this board.

     Runs a board AI function and returns its output.

    **A refusal to spend is a `200`, not a `4xx`.** When the org has no AI credit, no
    provider key, or is not in good standing, the response carries `skipped: true` with a
    `skipReason` and a customer-readable `text` — because the customer asked and we told
    them why not, which is a complete answer rather than a fault in their request.

    ⛔ A client reading `200` as "it ran" will record a success for a call that did
    nothing. **Read `skipped`.**

    `apply` defaults to `false`: AI on a board proposes and a person commits.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyBoardAiRunRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyBoardAiRun | Error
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
    body: AgencyBoardAiRunRequest,
) -> Response[AgencyBoardAiRun | Error]:
    """Run one AI function on this board.

     Runs a board AI function and returns its output.

    **A refusal to spend is a `200`, not a `4xx`.** When the org has no AI credit, no
    provider key, or is not in good standing, the response carries `skipped: true` with a
    `skipReason` and a customer-readable `text` — because the customer asked and we told
    them why not, which is a complete answer rather than a fault in their request.

    ⛔ A client reading `200` as "it ran" will record a success for a call that did
    nothing. **Read `skipped`.**

    `apply` defaults to `false`: AI on a board proposes and a person commits.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyBoardAiRunRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyBoardAiRun | Error]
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
    body: AgencyBoardAiRunRequest,
) -> AgencyBoardAiRun | Error | None:
    """Run one AI function on this board.

     Runs a board AI function and returns its output.

    **A refusal to spend is a `200`, not a `4xx`.** When the org has no AI credit, no
    provider key, or is not in good standing, the response carries `skipped: true` with a
    `skipReason` and a customer-readable `text` — because the customer asked and we told
    them why not, which is a complete answer rather than a fault in their request.

    ⛔ A client reading `200` as "it ran" will record a success for a call that did
    nothing. **Read `skipped`.**

    `apply` defaults to `false`: AI on a board proposes and a person commits.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyBoardAiRunRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyBoardAiRun | Error
    """

    return (
        await asyncio_detailed(
            board_id=board_id,
            client=client,
            body=body,
        )
    ).parsed
