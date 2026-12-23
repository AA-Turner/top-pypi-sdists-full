from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mcp_connection_call_page import McpConnectionCallPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    connection_id: UUID,
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/mcp/connections/{connection_id}/calls".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | McpConnectionCallPage | None:
    if response.status_code == 200:
        response_200 = McpConnectionCallPage.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | McpConnectionCallPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | McpConnectionCallPage]:
    """List what one MCP key has done.

     The per-key action log, newest first: every tool call the key made, what happened (ran, dry run,
    sandboxed, confirmation required, spend blocked, refused, error) and what it cost. Arguments and
    full results are not returned (they stay in the audit log). RBAC + RLS scoped; a revoked or out-of-
    scope key is a `404`. Requires `mcp.manage`.

    Args:
        connection_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | McpConnectionCallPage]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        cursor=cursor,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | McpConnectionCallPage | None:
    """List what one MCP key has done.

     The per-key action log, newest first: every tool call the key made, what happened (ran, dry run,
    sandboxed, confirmation required, spend blocked, refused, error) and what it cost. Arguments and
    full results are not returned (they stay in the audit log). RBAC + RLS scoped; a revoked or out-of-
    scope key is a `404`. Requires `mcp.manage`.

    Args:
        connection_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | McpConnectionCallPage
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | McpConnectionCallPage]:
    """List what one MCP key has done.

     The per-key action log, newest first: every tool call the key made, what happened (ran, dry run,
    sandboxed, confirmation required, spend blocked, refused, error) and what it cost. Arguments and
    full results are not returned (they stay in the audit log). RBAC + RLS scoped; a revoked or out-of-
    scope key is a `404`. Requires `mcp.manage`.

    Args:
        connection_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | McpConnectionCallPage]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | McpConnectionCallPage | None:
    """List what one MCP key has done.

     The per-key action log, newest first: every tool call the key made, what happened (ran, dry run,
    sandboxed, confirmation required, spend blocked, refused, error) and what it cost. Arguments and
    full results are not returned (they stay in the audit log). RBAC + RLS scoped; a revoked or out-of-
    scope key is a `404`. Requires `mcp.manage`.

    Args:
        connection_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | McpConnectionCallPage
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
