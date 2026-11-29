from http import HTTPStatus
from typing import Any, Dict, Optional, Union

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.get_mcp_o_auth_server_client_response_200 import GetMcpOAuthServerClientResponse200
from ...types import Response


def _get_kwargs(
    client_id: str,
) -> Dict[str, Any]:
    pass

    return {
        "method": "get",
        "url": "/mcp/gateway/oauth/server/client/{client_id}".format(
            client_id=client_id,
        ),
    }


def _parse_response(
    *, client: Union[AuthenticatedClient, Client], response: httpx.Response
) -> Optional[GetMcpOAuthServerClientResponse200]:
    if response.status_code == HTTPStatus.OK:
        response_200 = GetMcpOAuthServerClientResponse200.from_dict(response.json())

        return response_200
    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: Union[AuthenticatedClient, Client], response: httpx.Response
) -> Response[GetMcpOAuthServerClientResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    client_id: str,
    *,
    client: Union[AuthenticatedClient, Client],
) -> Response[GetMcpOAuthServerClientResponse200]:
    """get an MCP client registered with Windmill's OAuth server

     The name and redirect URIs a client registered itself with, for the consent page to
    show from the server rather than from the authorization URL.

    Args:
        client_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[GetMcpOAuthServerClientResponse200]
    """

    kwargs = _get_kwargs(
        client_id=client_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    client_id: str,
    *,
    client: Union[AuthenticatedClient, Client],
) -> Optional[GetMcpOAuthServerClientResponse200]:
    """get an MCP client registered with Windmill's OAuth server

     The name and redirect URIs a client registered itself with, for the consent page to
    show from the server rather than from the authorization URL.

    Args:
        client_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        GetMcpOAuthServerClientResponse200
    """

    return sync_detailed(
        client_id=client_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    client_id: str,
    *,
    client: Union[AuthenticatedClient, Client],
) -> Response[GetMcpOAuthServerClientResponse200]:
    """get an MCP client registered with Windmill's OAuth server

     The name and redirect URIs a client registered itself with, for the consent page to
    show from the server rather than from the authorization URL.

    Args:
        client_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[GetMcpOAuthServerClientResponse200]
    """

    kwargs = _get_kwargs(
        client_id=client_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    client_id: str,
    *,
    client: Union[AuthenticatedClient, Client],
) -> Optional[GetMcpOAuthServerClientResponse200]:
    """get an MCP client registered with Windmill's OAuth server

     The name and redirect URIs a client registered itself with, for the consent page to
    show from the server rather than from the authorization URL.

    Args:
        client_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        GetMcpOAuthServerClientResponse200
    """

    return (
        await asyncio_detailed(
            client_id=client_id,
            client=client,
        )
    ).parsed
