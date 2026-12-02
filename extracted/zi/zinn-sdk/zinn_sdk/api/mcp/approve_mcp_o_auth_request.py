from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mcp_o_auth_approve_request import McpOAuthApproveRequest
from ...models.mcp_o_auth_redirect import McpOAuthRedirect
from ...types import Response


def _get_kwargs(
    request_id: str,
    *,
    body: McpOAuthApproveRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/mcp/oauth/requests/{request_id}/approve".format(
            request_id=quote(str(request_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | McpOAuthRedirect | None:
    if response.status_code == 200:
        response_200 = McpOAuthRedirect.from_dict(response.json())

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
) -> Response[Error | McpOAuthRedirect]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    request_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: McpOAuthApproveRequest,
) -> Response[Error | McpOAuthRedirect]:
    """Approve an AI app — creates the connection and returns the app's redirect.

     Creates an MCP connection (`kind: oauth`) in the chosen organization with the chosen permissions and
    returns the URL to send the browser back to, carrying a one-time code. The person must manage MCP
    connections in that organization and may grant only permissions they hold there (`403` otherwise); a
    request is approved once (`404` after). Audited as `mcp.connection.created`. Requires `mcp.manage`.

    Args:
        request_id (str):
        body (McpOAuthApproveRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | McpOAuthRedirect]
    """

    kwargs = _get_kwargs(
        request_id=request_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    request_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: McpOAuthApproveRequest,
) -> Error | McpOAuthRedirect | None:
    """Approve an AI app — creates the connection and returns the app's redirect.

     Creates an MCP connection (`kind: oauth`) in the chosen organization with the chosen permissions and
    returns the URL to send the browser back to, carrying a one-time code. The person must manage MCP
    connections in that organization and may grant only permissions they hold there (`403` otherwise); a
    request is approved once (`404` after). Audited as `mcp.connection.created`. Requires `mcp.manage`.

    Args:
        request_id (str):
        body (McpOAuthApproveRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | McpOAuthRedirect
    """

    return sync_detailed(
        request_id=request_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    request_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: McpOAuthApproveRequest,
) -> Response[Error | McpOAuthRedirect]:
    """Approve an AI app — creates the connection and returns the app's redirect.

     Creates an MCP connection (`kind: oauth`) in the chosen organization with the chosen permissions and
    returns the URL to send the browser back to, carrying a one-time code. The person must manage MCP
    connections in that organization and may grant only permissions they hold there (`403` otherwise); a
    request is approved once (`404` after). Audited as `mcp.connection.created`. Requires `mcp.manage`.

    Args:
        request_id (str):
        body (McpOAuthApproveRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | McpOAuthRedirect]
    """

    kwargs = _get_kwargs(
        request_id=request_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    request_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: McpOAuthApproveRequest,
) -> Error | McpOAuthRedirect | None:
    """Approve an AI app — creates the connection and returns the app's redirect.

     Creates an MCP connection (`kind: oauth`) in the chosen organization with the chosen permissions and
    returns the URL to send the browser back to, carrying a one-time code. The person must manage MCP
    connections in that organization and may grant only permissions they hold there (`403` otherwise); a
    request is approved once (`404` after). Audited as `mcp.connection.created`. Requires `mcp.manage`.

    Args:
        request_id (str):
        body (McpOAuthApproveRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | McpOAuthRedirect
    """

    return (
        await asyncio_detailed(
            request_id=request_id,
            client=client,
            body=body,
        )
    ).parsed
