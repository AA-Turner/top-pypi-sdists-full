from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agency_board import AgencyBoard
from ...models.agency_board_create import AgencyBoardCreate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AgencyBoardCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/agency/boards",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AgencyBoard | Error | None:
    if response.status_code == 201:
        response_201 = AgencyBoard.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AgencyBoard | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AgencyBoardCreate,
) -> Response[AgencyBoard | Error]:
    """Create a project board.

     Creates the board **and a working default pipeline** — Requests · Backlog · In progress · Review ·
    Done — with *Requests* marked as the client intake column and *Requests*, *In progress* and *Done*
    already client-visible. ⛔ Not a placeholder (§2.41): the board is usable by an agency and by its
    client the moment it exists, rather than after a configuration step nobody documents.

    Requires the `agency_project_board` entitlement on the acting org.

    Args:
        body (AgencyBoardCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyBoard | Error]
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
    body: AgencyBoardCreate,
) -> AgencyBoard | Error | None:
    """Create a project board.

     Creates the board **and a working default pipeline** — Requests · Backlog · In progress · Review ·
    Done — with *Requests* marked as the client intake column and *Requests*, *In progress* and *Done*
    already client-visible. ⛔ Not a placeholder (§2.41): the board is usable by an agency and by its
    client the moment it exists, rather than after a configuration step nobody documents.

    Requires the `agency_project_board` entitlement on the acting org.

    Args:
        body (AgencyBoardCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyBoard | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AgencyBoardCreate,
) -> Response[AgencyBoard | Error]:
    """Create a project board.

     Creates the board **and a working default pipeline** — Requests · Backlog · In progress · Review ·
    Done — with *Requests* marked as the client intake column and *Requests*, *In progress* and *Done*
    already client-visible. ⛔ Not a placeholder (§2.41): the board is usable by an agency and by its
    client the moment it exists, rather than after a configuration step nobody documents.

    Requires the `agency_project_board` entitlement on the acting org.

    Args:
        body (AgencyBoardCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyBoard | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AgencyBoardCreate,
) -> AgencyBoard | Error | None:
    """Create a project board.

     Creates the board **and a working default pipeline** — Requests · Backlog · In progress · Review ·
    Done — with *Requests* marked as the client intake column and *Requests*, *In progress* and *Done*
    already client-visible. ⛔ Not a placeholder (§2.41): the board is usable by an agency and by its
    client the moment it exists, rather than after a configuration step nobody documents.

    Requires the `agency_project_board` entitlement on the acting org.

    Args:
        body (AgencyBoardCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyBoard | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
