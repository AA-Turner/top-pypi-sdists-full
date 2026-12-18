from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agency_board_card_search_page import AgencyBoardCardSearchPage
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    archived: bool | Unset = False,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["q"] = q

    params["archived"] = archived

    params["limit"] = limit

    params["cursor"] = cursor

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/agency/board-cards",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AgencyBoardCardSearchPage | Error | None:
    if response.status_code == 200:
        response_200 = AgencyBoardCardSearchPage.from_dict(response.json())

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
) -> Response[AgencyBoardCardSearchPage | Error]:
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
    q: str | Unset = UNSET,
    archived: bool | Unset = False,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Response[AgencyBoardCardSearchPage | Error]:
    """Find cards across all of the agency's boards, or list every archived card.

     One search over every board of ONE agency org, the acting one, where the caller must hold
    `agency.board.view`. Without `archived`: live cards on live, unarchived boards whose title or body
    contains `q` (case-insensitive; every live card when `q` is empty). With `archived=1`: every
    archived card on a board that is not deleted, which is the cross-board half of the dashboard's
    Archived screen (restore with `restoreAgencyBoardCard`). Cards of a deleted board never appear:
    restore the board from Recently deleted first. Newest first, keyset-paginated; each row carries its
    board and column names..

    Args:
        org_id (UUID | Unset):
        q (str | Unset):
        archived (bool | Unset):  Default: False.
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyBoardCardSearchPage | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        q=q,
        archived=archived,
        limit=limit,
        cursor=cursor,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    archived: bool | Unset = False,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> AgencyBoardCardSearchPage | Error | None:
    """Find cards across all of the agency's boards, or list every archived card.

     One search over every board of ONE agency org, the acting one, where the caller must hold
    `agency.board.view`. Without `archived`: live cards on live, unarchived boards whose title or body
    contains `q` (case-insensitive; every live card when `q` is empty). With `archived=1`: every
    archived card on a board that is not deleted, which is the cross-board half of the dashboard's
    Archived screen (restore with `restoreAgencyBoardCard`). Cards of a deleted board never appear:
    restore the board from Recently deleted first. Newest first, keyset-paginated; each row carries its
    board and column names..

    Args:
        org_id (UUID | Unset):
        q (str | Unset):
        archived (bool | Unset):  Default: False.
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyBoardCardSearchPage | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        q=q,
        archived=archived,
        limit=limit,
        cursor=cursor,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    archived: bool | Unset = False,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Response[AgencyBoardCardSearchPage | Error]:
    """Find cards across all of the agency's boards, or list every archived card.

     One search over every board of ONE agency org, the acting one, where the caller must hold
    `agency.board.view`. Without `archived`: live cards on live, unarchived boards whose title or body
    contains `q` (case-insensitive; every live card when `q` is empty). With `archived=1`: every
    archived card on a board that is not deleted, which is the cross-board half of the dashboard's
    Archived screen (restore with `restoreAgencyBoardCard`). Cards of a deleted board never appear:
    restore the board from Recently deleted first. Newest first, keyset-paginated; each row carries its
    board and column names..

    Args:
        org_id (UUID | Unset):
        q (str | Unset):
        archived (bool | Unset):  Default: False.
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyBoardCardSearchPage | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        q=q,
        archived=archived,
        limit=limit,
        cursor=cursor,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    archived: bool | Unset = False,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> AgencyBoardCardSearchPage | Error | None:
    """Find cards across all of the agency's boards, or list every archived card.

     One search over every board of ONE agency org, the acting one, where the caller must hold
    `agency.board.view`. Without `archived`: live cards on live, unarchived boards whose title or body
    contains `q` (case-insensitive; every live card when `q` is empty). With `archived=1`: every
    archived card on a board that is not deleted, which is the cross-board half of the dashboard's
    Archived screen (restore with `restoreAgencyBoardCard`). Cards of a deleted board never appear:
    restore the board from Recently deleted first. Newest first, keyset-paginated; each row carries its
    board and column names..

    Args:
        org_id (UUID | Unset):
        q (str | Unset):
        archived (bool | Unset):  Default: False.
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyBoardCardSearchPage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            q=q,
            archived=archived,
            limit=limit,
            cursor=cursor,
        )
    ).parsed
