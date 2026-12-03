from http import HTTPStatus
from typing import Any, Dict, Optional, Union

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.browse_access_items_response_200 import BrowseAccessItemsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    workspace: str,
    *,
    principal: str,
    prefix: Union[Unset, None, str] = UNSET,
    kind: Union[Unset, None, str] = UNSET,
    search: Union[Unset, None, str] = UNSET,
    offset: Union[Unset, None, int] = UNSET,
) -> Dict[str, Any]:
    pass

    params: Dict[str, Any] = {}
    params["principal"] = principal

    params["prefix"] = prefix

    params["kind"] = kind

    params["search"] = search

    params["offset"] = offset

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    return {
        "method": "get",
        "url": "/w/{workspace}/access/browse_items".format(
            workspace=workspace,
        ),
        "params": params,
    }


def _parse_response(
    *, client: Union[AuthenticatedClient, Client], response: httpx.Response
) -> Optional[BrowseAccessItemsResponse200]:
    if response.status_code == HTTPStatus.OK:
        response_200 = BrowseAccessItemsResponse200.from_dict(response.json())

        return response_200
    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: Union[AuthenticatedClient, Client], response: httpx.Response
) -> Response[BrowseAccessItemsResponse200]:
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
    prefix: Union[Unset, None, str] = UNSET,
    kind: Union[Unset, None, str] = UNSET,
    search: Union[Unset, None, str] = UNSET,
    offset: Union[Unset, None, int] = UNSET,
) -> Response[BrowseAccessItemsResponse200]:
    """list items the caller can read, with the principal's direct grant on each

    Args:
        workspace (str):
        principal (str):
        prefix (Union[Unset, None, str]):
        kind (Union[Unset, None, str]):
        search (Union[Unset, None, str]):
        offset (Union[Unset, None, int]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BrowseAccessItemsResponse200]
    """

    kwargs = _get_kwargs(
        workspace=workspace,
        principal=principal,
        prefix=prefix,
        kind=kind,
        search=search,
        offset=offset,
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
    prefix: Union[Unset, None, str] = UNSET,
    kind: Union[Unset, None, str] = UNSET,
    search: Union[Unset, None, str] = UNSET,
    offset: Union[Unset, None, int] = UNSET,
) -> Optional[BrowseAccessItemsResponse200]:
    """list items the caller can read, with the principal's direct grant on each

    Args:
        workspace (str):
        principal (str):
        prefix (Union[Unset, None, str]):
        kind (Union[Unset, None, str]):
        search (Union[Unset, None, str]):
        offset (Union[Unset, None, int]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BrowseAccessItemsResponse200
    """

    return sync_detailed(
        workspace=workspace,
        client=client,
        principal=principal,
        prefix=prefix,
        kind=kind,
        search=search,
        offset=offset,
    ).parsed


async def asyncio_detailed(
    workspace: str,
    *,
    client: Union[AuthenticatedClient, Client],
    principal: str,
    prefix: Union[Unset, None, str] = UNSET,
    kind: Union[Unset, None, str] = UNSET,
    search: Union[Unset, None, str] = UNSET,
    offset: Union[Unset, None, int] = UNSET,
) -> Response[BrowseAccessItemsResponse200]:
    """list items the caller can read, with the principal's direct grant on each

    Args:
        workspace (str):
        principal (str):
        prefix (Union[Unset, None, str]):
        kind (Union[Unset, None, str]):
        search (Union[Unset, None, str]):
        offset (Union[Unset, None, int]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BrowseAccessItemsResponse200]
    """

    kwargs = _get_kwargs(
        workspace=workspace,
        principal=principal,
        prefix=prefix,
        kind=kind,
        search=search,
        offset=offset,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    workspace: str,
    *,
    client: Union[AuthenticatedClient, Client],
    principal: str,
    prefix: Union[Unset, None, str] = UNSET,
    kind: Union[Unset, None, str] = UNSET,
    search: Union[Unset, None, str] = UNSET,
    offset: Union[Unset, None, int] = UNSET,
) -> Optional[BrowseAccessItemsResponse200]:
    """list items the caller can read, with the principal's direct grant on each

    Args:
        workspace (str):
        principal (str):
        prefix (Union[Unset, None, str]):
        kind (Union[Unset, None, str]):
        search (Union[Unset, None, str]):
        offset (Union[Unset, None, int]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BrowseAccessItemsResponse200
    """

    return (
        await asyncio_detailed(
            workspace=workspace,
            client=client,
            principal=principal,
            prefix=prefix,
            kind=kind,
            search=search,
            offset=offset,
        )
    ).parsed
