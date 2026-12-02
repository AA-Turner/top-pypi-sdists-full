from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agent_activity_page import AgentActivityPage
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    action: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    params["action"] = action

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/agent/activity",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AgentActivityPage | Error | None:
    if response.status_code == 200:
        response_200 = AgentActivityPage.from_dict(response.json())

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
) -> Response[AgentActivityPage | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    action: str | Unset = UNSET,
) -> Response[AgentActivityPage | Error]:
    """The platform agent's action history (staff).

     Every action the admin-profile MCP agent took, newest first — including the ones that were refused
    (missing scope, disabled write tool, unknown tool). Read from a separate audit actor namespace
    (`agent:<connectionId>`), so no customer MCP activity can appear here. Requires staff +
    `platform.observability.read`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        action (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgentActivityPage | Error]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        action=action,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    action: str | Unset = UNSET,
) -> AgentActivityPage | Error | None:
    """The platform agent's action history (staff).

     Every action the admin-profile MCP agent took, newest first — including the ones that were refused
    (missing scope, disabled write tool, unknown tool). Read from a separate audit actor namespace
    (`agent:<connectionId>`), so no customer MCP activity can appear here. Requires staff +
    `platform.observability.read`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        action (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgentActivityPage | Error
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        action=action,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    action: str | Unset = UNSET,
) -> Response[AgentActivityPage | Error]:
    """The platform agent's action history (staff).

     Every action the admin-profile MCP agent took, newest first — including the ones that were refused
    (missing scope, disabled write tool, unknown tool). Read from a separate audit actor namespace
    (`agent:<connectionId>`), so no customer MCP activity can appear here. Requires staff +
    `platform.observability.read`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        action (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgentActivityPage | Error]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        action=action,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    action: str | Unset = UNSET,
) -> AgentActivityPage | Error | None:
    """The platform agent's action history (staff).

     Every action the admin-profile MCP agent took, newest first — including the ones that were refused
    (missing scope, disabled write tool, unknown tool). Read from a separate audit actor namespace
    (`agent:<connectionId>`), so no customer MCP activity can appear here. Requires staff +
    `platform.observability.read`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        action (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgentActivityPage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            action=action,
        )
    ).parsed
