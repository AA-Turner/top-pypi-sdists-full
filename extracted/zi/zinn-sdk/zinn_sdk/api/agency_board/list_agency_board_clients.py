from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agency_board_client_page import AgencyBoardClientPage
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    q: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["q"] = q

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["limit"] = limit

    params["cursor"] = cursor

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/agency/board-clients",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AgencyBoardClientPage | Error | None:
    if response.status_code == 200:
        response_200 = AgencyBoardClientPage.from_dict(response.json())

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
) -> Response[AgencyBoardClientPage | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Response[AgencyBoardClientPage | Error]:
    """The organisations a board may be for.

     The client organisations this agency can attach to a board — its own client accounts, searchable by
    name. Backs the picker on board creation and the "attach a client" control on a board that has none.

    ⛔ The population is exactly `orgs_for(org.read)`, the same set `GET /v1/orgs` returns, so this
    endpoint exposes nothing new: "search" means everything tenancy already lets this caller read, never
    another tenant's organisations. The acting org is excluded, because a board cannot be its own
    client.

    ⭐ Requires `org.read` **as well as** `agency.board.manage`, so a caller who cannot read
    organisations gets a `403` with a reason rather than an empty page — an empty picker and "you have
    no clients" are otherwise indistinguishable, and the reassuring reading is the wrong one.

    Args:
        q (str | Unset):
        org_id (UUID | Unset):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyBoardClientPage | Error]
    """

    kwargs = _get_kwargs(
        q=q,
        org_id=org_id,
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
    q: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> AgencyBoardClientPage | Error | None:
    """The organisations a board may be for.

     The client organisations this agency can attach to a board — its own client accounts, searchable by
    name. Backs the picker on board creation and the "attach a client" control on a board that has none.

    ⛔ The population is exactly `orgs_for(org.read)`, the same set `GET /v1/orgs` returns, so this
    endpoint exposes nothing new: "search" means everything tenancy already lets this caller read, never
    another tenant's organisations. The acting org is excluded, because a board cannot be its own
    client.

    ⭐ Requires `org.read` **as well as** `agency.board.manage`, so a caller who cannot read
    organisations gets a `403` with a reason rather than an empty page — an empty picker and "you have
    no clients" are otherwise indistinguishable, and the reassuring reading is the wrong one.

    Args:
        q (str | Unset):
        org_id (UUID | Unset):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyBoardClientPage | Error
    """

    return sync_detailed(
        client=client,
        q=q,
        org_id=org_id,
        limit=limit,
        cursor=cursor,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Response[AgencyBoardClientPage | Error]:
    """The organisations a board may be for.

     The client organisations this agency can attach to a board — its own client accounts, searchable by
    name. Backs the picker on board creation and the "attach a client" control on a board that has none.

    ⛔ The population is exactly `orgs_for(org.read)`, the same set `GET /v1/orgs` returns, so this
    endpoint exposes nothing new: "search" means everything tenancy already lets this caller read, never
    another tenant's organisations. The acting org is excluded, because a board cannot be its own
    client.

    ⭐ Requires `org.read` **as well as** `agency.board.manage`, so a caller who cannot read
    organisations gets a `403` with a reason rather than an empty page — an empty picker and "you have
    no clients" are otherwise indistinguishable, and the reassuring reading is the wrong one.

    Args:
        q (str | Unset):
        org_id (UUID | Unset):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyBoardClientPage | Error]
    """

    kwargs = _get_kwargs(
        q=q,
        org_id=org_id,
        limit=limit,
        cursor=cursor,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> AgencyBoardClientPage | Error | None:
    """The organisations a board may be for.

     The client organisations this agency can attach to a board — its own client accounts, searchable by
    name. Backs the picker on board creation and the "attach a client" control on a board that has none.

    ⛔ The population is exactly `orgs_for(org.read)`, the same set `GET /v1/orgs` returns, so this
    endpoint exposes nothing new: "search" means everything tenancy already lets this caller read, never
    another tenant's organisations. The acting org is excluded, because a board cannot be its own
    client.

    ⭐ Requires `org.read` **as well as** `agency.board.manage`, so a caller who cannot read
    organisations gets a `403` with a reason rather than an empty page — an empty picker and "you have
    no clients" are otherwise indistinguishable, and the reassuring reading is the wrong one.

    Args:
        q (str | Unset):
        org_id (UUID | Unset):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyBoardClientPage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            q=q,
            org_id=org_id,
            limit=limit,
            cursor=cursor,
        )
    ).parsed
