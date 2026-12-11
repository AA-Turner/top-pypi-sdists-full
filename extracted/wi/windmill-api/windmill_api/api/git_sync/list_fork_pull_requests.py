from http import HTTPStatus
from typing import Any, Dict, List, Optional, Union

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.list_fork_pull_requests_response_200_item import ListForkPullRequestsResponse200Item
from ...types import UNSET, Response, Unset


def _get_kwargs(
    workspace: str,
    *,
    fresh: Union[Unset, None, bool] = UNSET,
) -> Dict[str, Any]:
    pass

    params: Dict[str, Any] = {}
    params["fresh"] = fresh

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    return {
        "method": "get",
        "url": "/w/{workspace}/git_sync/fork_pull_requests".format(
            workspace=workspace,
        ),
        "params": params,
    }


def _parse_response(
    *, client: Union[AuthenticatedClient, Client], response: httpx.Response
) -> Optional[List["ListForkPullRequestsResponse200Item"]]:
    if response.status_code == HTTPStatus.OK:
        response_200 = []
        _response_200 = response.json()
        for response_200_item_data in _response_200:
            response_200_item = ListForkPullRequestsResponse200Item.from_dict(response_200_item_data)

            response_200.append(response_200_item)

        return response_200
    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: Union[AuthenticatedClient, Client], response: httpx.Response
) -> Response[List["ListForkPullRequestsResponse200Item"]]:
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
    fresh: Union[Unset, None, bool] = UNSET,
) -> Response[List["ListForkPullRequestsResponse200Item"]]:
    """Pull requests opened from this fork's branch

     For each git-sync repository of this fork or dev workspace that Windmill holds a credential for, the
    pull/merge requests whose head is the branch the workspace deploys to: every open one, then the most
    recently updated of any state. Empty for a workspace that is neither a fork nor a dev workspace.
    Operators are refused. Answers are cached per workspace for a few minutes unless `fresh` is set.

    Args:
        workspace (str):
        fresh (Union[Unset, None, bool]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[List['ListForkPullRequestsResponse200Item']]
    """

    kwargs = _get_kwargs(
        workspace=workspace,
        fresh=fresh,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    workspace: str,
    *,
    client: Union[AuthenticatedClient, Client],
    fresh: Union[Unset, None, bool] = UNSET,
) -> Optional[List["ListForkPullRequestsResponse200Item"]]:
    """Pull requests opened from this fork's branch

     For each git-sync repository of this fork or dev workspace that Windmill holds a credential for, the
    pull/merge requests whose head is the branch the workspace deploys to: every open one, then the most
    recently updated of any state. Empty for a workspace that is neither a fork nor a dev workspace.
    Operators are refused. Answers are cached per workspace for a few minutes unless `fresh` is set.

    Args:
        workspace (str):
        fresh (Union[Unset, None, bool]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        List['ListForkPullRequestsResponse200Item']
    """

    return sync_detailed(
        workspace=workspace,
        client=client,
        fresh=fresh,
    ).parsed


async def asyncio_detailed(
    workspace: str,
    *,
    client: Union[AuthenticatedClient, Client],
    fresh: Union[Unset, None, bool] = UNSET,
) -> Response[List["ListForkPullRequestsResponse200Item"]]:
    """Pull requests opened from this fork's branch

     For each git-sync repository of this fork or dev workspace that Windmill holds a credential for, the
    pull/merge requests whose head is the branch the workspace deploys to: every open one, then the most
    recently updated of any state. Empty for a workspace that is neither a fork nor a dev workspace.
    Operators are refused. Answers are cached per workspace for a few minutes unless `fresh` is set.

    Args:
        workspace (str):
        fresh (Union[Unset, None, bool]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[List['ListForkPullRequestsResponse200Item']]
    """

    kwargs = _get_kwargs(
        workspace=workspace,
        fresh=fresh,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    workspace: str,
    *,
    client: Union[AuthenticatedClient, Client],
    fresh: Union[Unset, None, bool] = UNSET,
) -> Optional[List["ListForkPullRequestsResponse200Item"]]:
    """Pull requests opened from this fork's branch

     For each git-sync repository of this fork or dev workspace that Windmill holds a credential for, the
    pull/merge requests whose head is the branch the workspace deploys to: every open one, then the most
    recently updated of any state. Empty for a workspace that is neither a fork nor a dev workspace.
    Operators are refused. Answers are cached per workspace for a few minutes unless `fresh` is set.

    Args:
        workspace (str):
        fresh (Union[Unset, None, bool]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        List['ListForkPullRequestsResponse200Item']
    """

    return (
        await asyncio_detailed(
            workspace=workspace,
            client=client,
            fresh=fresh,
        )
    ).parsed
