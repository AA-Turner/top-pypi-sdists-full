from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agency_board_page import AgencyBoardPage
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    client_org_id: UUID | Unset = UNSET,
    include_archived: bool | Unset = False,
    deleted: bool | Unset = False,
    q: str | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_client_org_id: str | Unset = UNSET
    if not isinstance(client_org_id, Unset):
        json_client_org_id = str(client_org_id)
    params["client_org_id"] = json_client_org_id

    params["include_archived"] = include_archived

    params["deleted"] = deleted

    params["q"] = q

    params["limit"] = limit

    params["cursor"] = cursor

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/agency/boards",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AgencyBoardPage | Error | None:
    if response.status_code == 200:
        response_200 = AgencyBoardPage.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AgencyBoardPage | Error]:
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
    client_org_id: UUID | Unset = UNSET,
    include_archived: bool | Unset = False,
    deleted: bool | Unset = False,
    q: str | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Response[AgencyBoardPage | Error]:
    """The agency's project boards.

     Boards this agency runs client work on. Archived boards are excluded unless `include_archived` is
    set — a board carries the client's question history and the record of what was delivered, so it is
    archived rather than deleted.

    Args:
        org_id (UUID | Unset):
        client_org_id (UUID | Unset):
        include_archived (bool | Unset):  Default: False.
        deleted (bool | Unset):  Default: False.
        q (str | Unset):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyBoardPage | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        client_org_id=client_org_id,
        include_archived=include_archived,
        deleted=deleted,
        q=q,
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
    client_org_id: UUID | Unset = UNSET,
    include_archived: bool | Unset = False,
    deleted: bool | Unset = False,
    q: str | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> AgencyBoardPage | Error | None:
    """The agency's project boards.

     Boards this agency runs client work on. Archived boards are excluded unless `include_archived` is
    set — a board carries the client's question history and the record of what was delivered, so it is
    archived rather than deleted.

    Args:
        org_id (UUID | Unset):
        client_org_id (UUID | Unset):
        include_archived (bool | Unset):  Default: False.
        deleted (bool | Unset):  Default: False.
        q (str | Unset):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyBoardPage | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        client_org_id=client_org_id,
        include_archived=include_archived,
        deleted=deleted,
        q=q,
        limit=limit,
        cursor=cursor,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    client_org_id: UUID | Unset = UNSET,
    include_archived: bool | Unset = False,
    deleted: bool | Unset = False,
    q: str | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Response[AgencyBoardPage | Error]:
    """The agency's project boards.

     Boards this agency runs client work on. Archived boards are excluded unless `include_archived` is
    set — a board carries the client's question history and the record of what was delivered, so it is
    archived rather than deleted.

    Args:
        org_id (UUID | Unset):
        client_org_id (UUID | Unset):
        include_archived (bool | Unset):  Default: False.
        deleted (bool | Unset):  Default: False.
        q (str | Unset):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyBoardPage | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        client_org_id=client_org_id,
        include_archived=include_archived,
        deleted=deleted,
        q=q,
        limit=limit,
        cursor=cursor,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    client_org_id: UUID | Unset = UNSET,
    include_archived: bool | Unset = False,
    deleted: bool | Unset = False,
    q: str | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> AgencyBoardPage | Error | None:
    """The agency's project boards.

     Boards this agency runs client work on. Archived boards are excluded unless `include_archived` is
    set — a board carries the client's question history and the record of what was delivered, so it is
    archived rather than deleted.

    Args:
        org_id (UUID | Unset):
        client_org_id (UUID | Unset):
        include_archived (bool | Unset):  Default: False.
        deleted (bool | Unset):  Default: False.
        q (str | Unset):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyBoardPage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            client_org_id=client_org_id,
            include_archived=include_archived,
            deleted=deleted,
            q=q,
            limit=limit,
            cursor=cursor,
        )
    ).parsed
