from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agency_board_import_request import AgencyBoardImportRequest
from ...models.agency_board_import_result import AgencyBoardImportResult
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AgencyBoardImportRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/agency/board-imports",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AgencyBoardImportResult | Error | None:
    if response.status_code == 201:
        response_201 = AgencyBoardImportResult.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AgencyBoardImportResult | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AgencyBoardImportRequest,
) -> Response[AgencyBoardImportResult | Error]:
    """Create a board from another board tool's export.

     Reads a Trello board export (the JSON from Trello's "Print, export and share" menu) and writes ONE
    new board: open lists become columns; cards keep their description, due date, labels, checklist
    items and comments; archived cards come in archived; closed lists and attachments are skipped and
    counted. ANS-120.

    ⛔ Same permission, plan gate and board allowance as creating a board by hand (`agency.board.manage`,
    `max_boards`): an import is a board create and never the way round the cap. A file that is not a
    Trello export is refused with `refusal.agencyboard.importNotTrello`. The write is bulk, with a
    constant query count.

    Args:
        body (AgencyBoardImportRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyBoardImportResult | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: AgencyBoardImportRequest,
) -> AgencyBoardImportResult | Error | None:
    """Create a board from another board tool's export.

     Reads a Trello board export (the JSON from Trello's "Print, export and share" menu) and writes ONE
    new board: open lists become columns; cards keep their description, due date, labels, checklist
    items and comments; archived cards come in archived; closed lists and attachments are skipped and
    counted. ANS-120.

    ⛔ Same permission, plan gate and board allowance as creating a board by hand (`agency.board.manage`,
    `max_boards`): an import is a board create and never the way round the cap. A file that is not a
    Trello export is refused with `refusal.agencyboard.importNotTrello`. The write is bulk, with a
    constant query count.

    Args:
        body (AgencyBoardImportRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyBoardImportResult | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AgencyBoardImportRequest,
) -> Response[AgencyBoardImportResult | Error]:
    """Create a board from another board tool's export.

     Reads a Trello board export (the JSON from Trello's "Print, export and share" menu) and writes ONE
    new board: open lists become columns; cards keep their description, due date, labels, checklist
    items and comments; archived cards come in archived; closed lists and attachments are skipped and
    counted. ANS-120.

    ⛔ Same permission, plan gate and board allowance as creating a board by hand (`agency.board.manage`,
    `max_boards`): an import is a board create and never the way round the cap. A file that is not a
    Trello export is refused with `refusal.agencyboard.importNotTrello`. The write is bulk, with a
    constant query count.

    Args:
        body (AgencyBoardImportRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyBoardImportResult | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AgencyBoardImportRequest,
) -> AgencyBoardImportResult | Error | None:
    """Create a board from another board tool's export.

     Reads a Trello board export (the JSON from Trello's "Print, export and share" menu) and writes ONE
    new board: open lists become columns; cards keep their description, due date, labels, checklist
    items and comments; archived cards come in archived; closed lists and attachments are skipped and
    counted. ANS-120.

    ⛔ Same permission, plan gate and board allowance as creating a board by hand (`agency.board.manage`,
    `max_boards`): an import is a board create and never the way round the cap. A file that is not a
    Trello export is refused with `refusal.agencyboard.importNotTrello`. The write is bulk, with a
    constant query count.

    Args:
        body (AgencyBoardImportRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyBoardImportResult | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
