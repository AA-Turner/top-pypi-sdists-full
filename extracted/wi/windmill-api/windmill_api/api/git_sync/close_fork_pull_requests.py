from http import HTTPStatus
from typing import Any, Dict, List, Optional, Union

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.close_fork_pull_requests_response_200_item import CloseForkPullRequestsResponse200Item
from ...types import Response


def _get_kwargs(
    workspace: str,
) -> Dict[str, Any]:
    pass

    return {
        "method": "post",
        "url": "/w/{workspace}/git_sync/close_fork_pull_requests".format(
            workspace=workspace,
        ),
    }


def _parse_response(
    *, client: Union[AuthenticatedClient, Client], response: httpx.Response
) -> Optional[List["CloseForkPullRequestsResponse200Item"]]:
    if response.status_code == HTTPStatus.OK:
        response_200 = []
        _response_200 = response.json()
        for response_200_item_data in _response_200:
            response_200_item = CloseForkPullRequestsResponse200Item.from_dict(response_200_item_data)

            response_200.append(response_200_item)

        return response_200
    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: Union[AuthenticatedClient, Client], response: httpx.Response
) -> Response[List["CloseForkPullRequestsResponse200Item"]]:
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
) -> Response[List["CloseForkPullRequestsResponse200Item"]]:
    """Close this fork's pull requests once it is deployed

     Closes, with a comment, the open pull requests from the branch this fork deploys to, once the fork
    has nothing left to deploy to its parent as the caller sees it. Closes nothing after a partial
    deploy, or for a caller who cannot see every change. The parent's own git sync carries the deployed
    changes to the repository. Skips dev workspaces. Operators are refused.

    Args:
        workspace (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[List['CloseForkPullRequestsResponse200Item']]
    """

    kwargs = _get_kwargs(
        workspace=workspace,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    workspace: str,
    *,
    client: Union[AuthenticatedClient, Client],
) -> Optional[List["CloseForkPullRequestsResponse200Item"]]:
    """Close this fork's pull requests once it is deployed

     Closes, with a comment, the open pull requests from the branch this fork deploys to, once the fork
    has nothing left to deploy to its parent as the caller sees it. Closes nothing after a partial
    deploy, or for a caller who cannot see every change. The parent's own git sync carries the deployed
    changes to the repository. Skips dev workspaces. Operators are refused.

    Args:
        workspace (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        List['CloseForkPullRequestsResponse200Item']
    """

    return sync_detailed(
        workspace=workspace,
        client=client,
    ).parsed


async def asyncio_detailed(
    workspace: str,
    *,
    client: Union[AuthenticatedClient, Client],
) -> Response[List["CloseForkPullRequestsResponse200Item"]]:
    """Close this fork's pull requests once it is deployed

     Closes, with a comment, the open pull requests from the branch this fork deploys to, once the fork
    has nothing left to deploy to its parent as the caller sees it. Closes nothing after a partial
    deploy, or for a caller who cannot see every change. The parent's own git sync carries the deployed
    changes to the repository. Skips dev workspaces. Operators are refused.

    Args:
        workspace (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[List['CloseForkPullRequestsResponse200Item']]
    """

    kwargs = _get_kwargs(
        workspace=workspace,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    workspace: str,
    *,
    client: Union[AuthenticatedClient, Client],
) -> Optional[List["CloseForkPullRequestsResponse200Item"]]:
    """Close this fork's pull requests once it is deployed

     Closes, with a comment, the open pull requests from the branch this fork deploys to, once the fork
    has nothing left to deploy to its parent as the caller sees it. Closes nothing after a partial
    deploy, or for a caller who cannot see every change. The parent's own git sync carries the deployed
    changes to the repository. Skips dev workspaces. Operators are refused.

    Args:
        workspace (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        List['CloseForkPullRequestsResponse200Item']
    """

    return (
        await asyncio_detailed(
            workspace=workspace,
            client=client,
        )
    ).parsed
