from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mcp_connection_create import McpConnectionCreate
from ...models.mcp_connection_created import McpConnectionCreated
from ...types import Response


def _get_kwargs(
    *,
    body: McpConnectionCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/mcp/connections",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | McpConnectionCreated | None:
    if response.status_code == 201:
        response_201 = McpConnectionCreated.from_dict(response.json())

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
) -> Response[Error | McpConnectionCreated]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: McpConnectionCreate,
) -> Response[Error | McpConnectionCreated]:
    """Create an MCP connection (Connect AI tool).

     Mints a per-tool MCP connection and returns the full `zmcp_…` token **once** (only its hash is
    stored) plus a paste-ready client config snippet. The requested `scopes` must be permissions the
    caller already holds in the target org — an unheld scope is a `403` (a connection can never out-
    scope its creator), an unknown one a `422`. A scope that `GET /v1/mcp/scopes` does not offer to AI
    connections is also a `422`: holding a permission is not enough to hand it to an assistant. An
    optional spend cap bounds AI-triggered paid actions. Requires `mcp.manage`.

    Args:
        body (McpConnectionCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | McpConnectionCreated]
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
    body: McpConnectionCreate,
) -> Error | McpConnectionCreated | None:
    """Create an MCP connection (Connect AI tool).

     Mints a per-tool MCP connection and returns the full `zmcp_…` token **once** (only its hash is
    stored) plus a paste-ready client config snippet. The requested `scopes` must be permissions the
    caller already holds in the target org — an unheld scope is a `403` (a connection can never out-
    scope its creator), an unknown one a `422`. A scope that `GET /v1/mcp/scopes` does not offer to AI
    connections is also a `422`: holding a permission is not enough to hand it to an assistant. An
    optional spend cap bounds AI-triggered paid actions. Requires `mcp.manage`.

    Args:
        body (McpConnectionCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | McpConnectionCreated
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: McpConnectionCreate,
) -> Response[Error | McpConnectionCreated]:
    """Create an MCP connection (Connect AI tool).

     Mints a per-tool MCP connection and returns the full `zmcp_…` token **once** (only its hash is
    stored) plus a paste-ready client config snippet. The requested `scopes` must be permissions the
    caller already holds in the target org — an unheld scope is a `403` (a connection can never out-
    scope its creator), an unknown one a `422`. A scope that `GET /v1/mcp/scopes` does not offer to AI
    connections is also a `422`: holding a permission is not enough to hand it to an assistant. An
    optional spend cap bounds AI-triggered paid actions. Requires `mcp.manage`.

    Args:
        body (McpConnectionCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | McpConnectionCreated]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: McpConnectionCreate,
) -> Error | McpConnectionCreated | None:
    """Create an MCP connection (Connect AI tool).

     Mints a per-tool MCP connection and returns the full `zmcp_…` token **once** (only its hash is
    stored) plus a paste-ready client config snippet. The requested `scopes` must be permissions the
    caller already holds in the target org — an unheld scope is a `403` (a connection can never out-
    scope its creator), an unknown one a `422`. A scope that `GET /v1/mcp/scopes` does not offer to AI
    connections is also a `422`: holding a permission is not enough to hand it to an assistant. An
    optional spend cap bounds AI-triggered paid actions. Requires `mcp.manage`.

    Args:
        body (McpConnectionCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | McpConnectionCreated
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
