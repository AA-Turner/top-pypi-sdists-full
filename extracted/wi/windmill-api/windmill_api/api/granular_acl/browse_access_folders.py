from http import HTTPStatus
from typing import Any, Dict, List, Optional, Union

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.browse_access_folders_response_200_item import BrowseAccessFoldersResponse200Item
from ...types import UNSET, Response


def _get_kwargs(
    workspace: str,
    *,
    principal: str,
) -> Dict[str, Any]:
    pass

    params: Dict[str, Any] = {}
    params["principal"] = principal

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    return {
        "method": "get",
        "url": "/w/{workspace}/access/browse_folders".format(
            workspace=workspace,
        ),
        "params": params,
    }


def _parse_response(
    *, client: Union[AuthenticatedClient, Client], response: httpx.Response
) -> Optional[List["BrowseAccessFoldersResponse200Item"]]:
    if response.status_code == HTTPStatus.OK:
        response_200 = []
        _response_200 = response.json()
        for response_200_item_data in _response_200:
            response_200_item = BrowseAccessFoldersResponse200Item.from_dict(response_200_item_data)

            response_200.append(response_200_item)

        return response_200
    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: Union[AuthenticatedClient, Client], response: httpx.Response
) -> Response[List["BrowseAccessFoldersResponse200Item"]]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    workspace: str,
    *,
    client: Union[AuthenticatedClient, Client],
    principal: str,
) -> Response[List["BrowseAccessFoldersResponse200Item"]]:
    """list the folders the caller can read, with the principal's direct grant on each

    Args:
        workspace (str):
        principal (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[List['BrowseAccessFoldersResponse200Item']]
    """

    kwargs = _get_kwargs(
        workspace=workspace,
        principal=principal,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    workspace: str,
    *,
    client: Union[AuthenticatedClient, Client],
    principal: str,
) -> Optional[List["BrowseAccessFoldersResponse200Item"]]:
    """list the folders the caller can read, with the principal's direct grant on each

    Args:
        workspace (str):
        principal (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        List['BrowseAccessFoldersResponse200Item']
    """

    return sync_detailed(
        workspace=workspace,
        client=client,
        principal=principal,
    ).parsed


async def asyncio_detailed(
    workspace: str,
    *,
    client: Union[AuthenticatedClient, Client],
    principal: str,
) -> Response[List["BrowseAccessFoldersResponse200Item"]]:
    """list the folders the caller can read, with the principal's direct grant on each

    Args:
        workspace (str):
        principal (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[List['BrowseAccessFoldersResponse200Item']]
    """

    kwargs = _get_kwargs(
        workspace=workspace,
        principal=principal,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    workspace: str,
    *,
    client: Union[AuthenticatedClient, Client],
    principal: str,
) -> Optional[List["BrowseAccessFoldersResponse200Item"]]:
    """list the folders the caller can read, with the principal's direct grant on each

    Args:
        workspace (str):
        principal (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        List['BrowseAccessFoldersResponse200Item']
    """

    return (
        await asyncio_detailed(
            workspace=workspace,
            client=client,
            principal=principal,
        )
    ).parsed
