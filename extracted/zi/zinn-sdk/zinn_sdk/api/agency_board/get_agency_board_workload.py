from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agency_board_workload import AgencyBoardWorkload
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/agency/board-workload",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AgencyBoardWorkload | Error | None:
    if response.status_code == 200:
        response_200 = AgencyBoardWorkload.from_dict(response.json())

        return response_200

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
) -> Response[AgencyBoardWorkload | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[AgencyBoardWorkload | Error]:
    """Who is carrying what across the agency's boards.

     One row per agency-side person (every non-client seat on a live board, and every assignee): open
    cards, cards past their due date, cards due in the next `due_soon_days`, and the minutes they logged
    in the last `logged_days`, plus an `unassigned` total. Heaviest first (most overdue, then most
    open). ANS-120.

    ⛔ ONE org, the acting one, where the caller must hold `agency.board.view`. "Open" is a card that is
    not archived on a board that is not archived. The query count is constant whatever the size of the
    agency.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyBoardWorkload | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> AgencyBoardWorkload | Error | None:
    """Who is carrying what across the agency's boards.

     One row per agency-side person (every non-client seat on a live board, and every assignee): open
    cards, cards past their due date, cards due in the next `due_soon_days`, and the minutes they logged
    in the last `logged_days`, plus an `unassigned` total. Heaviest first (most overdue, then most
    open). ANS-120.

    ⛔ ONE org, the acting one, where the caller must hold `agency.board.view`. "Open" is a card that is
    not archived on a board that is not archived. The query count is constant whatever the size of the
    agency.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyBoardWorkload | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[AgencyBoardWorkload | Error]:
    """Who is carrying what across the agency's boards.

     One row per agency-side person (every non-client seat on a live board, and every assignee): open
    cards, cards past their due date, cards due in the next `due_soon_days`, and the minutes they logged
    in the last `logged_days`, plus an `unassigned` total. Heaviest first (most overdue, then most
    open). ANS-120.

    ⛔ ONE org, the acting one, where the caller must hold `agency.board.view`. "Open" is a card that is
    not archived on a board that is not archived. The query count is constant whatever the size of the
    agency.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyBoardWorkload | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> AgencyBoardWorkload | Error | None:
    """Who is carrying what across the agency's boards.

     One row per agency-side person (every non-client seat on a live board, and every assignee): open
    cards, cards past their due date, cards due in the next `due_soon_days`, and the minutes they logged
    in the last `logged_days`, plus an `unassigned` total. Heaviest first (most overdue, then most
    open). ANS-120.

    ⛔ ONE org, the acting one, where the caller must hold `agency.board.view`. "Open" is a card that is
    not archived on a board that is not archived. The query count is constant whatever the size of the
    agency.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyBoardWorkload | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
