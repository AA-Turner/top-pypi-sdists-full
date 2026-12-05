from http import HTTPStatus
from typing import Any, Dict, List, Optional, Union

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.list_mcp_workspace_access_response_200_item import ListMcpWorkspaceAccessResponse200Item
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    super_admin: Union[Unset, None, bool] = UNSET,
    admin: Union[Unset, None, bool] = UNSET,
    with_counts: Union[Unset, None, bool] = UNSET,
) -> Dict[str, Any]:
    pass

    params: Dict[str, Any] = {}
    params["super_admin"] = super_admin

    params["admin"] = admin

    params["with_counts"] = with_counts

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    return {
        "method": "get",
        "url": "/mcp/gateway/oauth/server/workspace_access",
        "params": params,
    }


def _parse_response(
    *, client: Union[AuthenticatedClient, Client], response: httpx.Response
) -> Optional[List["ListMcpWorkspaceAccessResponse200Item"]]:
    if response.status_code == HTTPStatus.OK:
        response_200 = []
        _response_200 = response.json()
        for response_200_item_data in _response_200:
            response_200_item = ListMcpWorkspaceAccessResponse200Item.from_dict(response_200_item_data)

            response_200.append(response_200_item)

        return response_200
    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: Union[AuthenticatedClient, Client], response: httpx.Response
) -> Response[List["ListMcpWorkspaceAccessResponse200Item"]]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: Union[AuthenticatedClient, Client],
    super_admin: Union[Unset, None, bool] = UNSET,
    admin: Union[Unset, None, bool] = UNSET,
    with_counts: Union[Unset, None, bool] = UNSET,
) -> Response[List["ListMcpWorkspaceAccessResponse200Item"]]:
    """list what an MCP connection gets in each workspace

     For each workspace the caller is a member of, what a connection asking for everything gets
    there once their role and the workspace's rules have narrowed it.

    Args:
        super_admin (Union[Unset, None, bool]):
        admin (Union[Unset, None, bool]):
        with_counts (Union[Unset, None, bool]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[List['ListMcpWorkspaceAccessResponse200Item']]
    """

    kwargs = _get_kwargs(
        super_admin=super_admin,
        admin=admin,
        with_counts=with_counts,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: Union[AuthenticatedClient, Client],
    super_admin: Union[Unset, None, bool] = UNSET,
    admin: Union[Unset, None, bool] = UNSET,
    with_counts: Union[Unset, None, bool] = UNSET,
) -> Optional[List["ListMcpWorkspaceAccessResponse200Item"]]:
    """list what an MCP connection gets in each workspace

     For each workspace the caller is a member of, what a connection asking for everything gets
    there once their role and the workspace's rules have narrowed it.

    Args:
        super_admin (Union[Unset, None, bool]):
        admin (Union[Unset, None, bool]):
        with_counts (Union[Unset, None, bool]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        List['ListMcpWorkspaceAccessResponse200Item']
    """

    return sync_detailed(
        client=client,
        super_admin=super_admin,
        admin=admin,
        with_counts=with_counts,
    ).parsed


async def asyncio_detailed(
    *,
    client: Union[AuthenticatedClient, Client],
    super_admin: Union[Unset, None, bool] = UNSET,
    admin: Union[Unset, None, bool] = UNSET,
    with_counts: Union[Unset, None, bool] = UNSET,
) -> Response[List["ListMcpWorkspaceAccessResponse200Item"]]:
    """list what an MCP connection gets in each workspace

     For each workspace the caller is a member of, what a connection asking for everything gets
    there once their role and the workspace's rules have narrowed it.

    Args:
        super_admin (Union[Unset, None, bool]):
        admin (Union[Unset, None, bool]):
        with_counts (Union[Unset, None, bool]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[List['ListMcpWorkspaceAccessResponse200Item']]
    """

    kwargs = _get_kwargs(
        super_admin=super_admin,
        admin=admin,
        with_counts=with_counts,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: Union[AuthenticatedClient, Client],
    super_admin: Union[Unset, None, bool] = UNSET,
    admin: Union[Unset, None, bool] = UNSET,
    with_counts: Union[Unset, None, bool] = UNSET,
) -> Optional[List["ListMcpWorkspaceAccessResponse200Item"]]:
    """list what an MCP connection gets in each workspace

     For each workspace the caller is a member of, what a connection asking for everything gets
    there once their role and the workspace's rules have narrowed it.

    Args:
        super_admin (Union[Unset, None, bool]):
        admin (Union[Unset, None, bool]):
        with_counts (Union[Unset, None, bool]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        List['ListMcpWorkspaceAccessResponse200Item']
    """

    return (
        await asyncio_detailed(
            client=client,
            super_admin=super_admin,
            admin=admin,
            with_counts=with_counts,
        )
    ).parsed
