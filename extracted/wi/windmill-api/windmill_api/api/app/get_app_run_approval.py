from http import HTTPStatus
from typing import Any, Dict, Optional, Union

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.get_app_run_approval_response_200 import GetAppRunApprovalResponse200
from ...types import Response


def _get_kwargs(
    workspace: str,
    path: str,
) -> Dict[str, Any]:
    pass

    return {
        "method": "get",
        "url": "/w/{workspace}/apps/run_approval/p/{path}".format(
            workspace=workspace,
            path=path,
        ),
    }


def _parse_response(
    *, client: Union[AuthenticatedClient, Client], response: httpx.Response
) -> Optional[GetAppRunApprovalResponse200]:
    if response.status_code == HTTPStatus.OK:
        response_200 = GetAppRunApprovalResponse200.from_dict(response.json())

        return response_200
    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: Union[AuthenticatedClient, Client], response: httpx.Response
) -> Response[GetAppRunApprovalResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    workspace: str,
    path: str,
    *,
    client: Union[AuthenticatedClient, Client],
) -> Response[GetAppRunApprovalResponse200]:
    """what a viewer approves before an app's runnables run as them

     An app in Viewer mode runs its runnables as whoever opens it, and a raw app's frontend SDK token
    acts as them. Each viewer approves each deployed version once, with its settings and the version of
    each script or flow its settings name, unless they or a current workspace admin deployed each of
    those.

    Args:
        workspace (str):
        path (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[GetAppRunApprovalResponse200]
    """

    kwargs = _get_kwargs(
        workspace=workspace,
        path=path,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    workspace: str,
    path: str,
    *,
    client: Union[AuthenticatedClient, Client],
) -> Optional[GetAppRunApprovalResponse200]:
    """what a viewer approves before an app's runnables run as them

     An app in Viewer mode runs its runnables as whoever opens it, and a raw app's frontend SDK token
    acts as them. Each viewer approves each deployed version once, with its settings and the version of
    each script or flow its settings name, unless they or a current workspace admin deployed each of
    those.

    Args:
        workspace (str):
        path (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        GetAppRunApprovalResponse200
    """

    return sync_detailed(
        workspace=workspace,
        path=path,
        client=client,
    ).parsed


async def asyncio_detailed(
    workspace: str,
    path: str,
    *,
    client: Union[AuthenticatedClient, Client],
) -> Response[GetAppRunApprovalResponse200]:
    """what a viewer approves before an app's runnables run as them

     An app in Viewer mode runs its runnables as whoever opens it, and a raw app's frontend SDK token
    acts as them. Each viewer approves each deployed version once, with its settings and the version of
    each script or flow its settings name, unless they or a current workspace admin deployed each of
    those.

    Args:
        workspace (str):
        path (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[GetAppRunApprovalResponse200]
    """

    kwargs = _get_kwargs(
        workspace=workspace,
        path=path,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    workspace: str,
    path: str,
    *,
    client: Union[AuthenticatedClient, Client],
) -> Optional[GetAppRunApprovalResponse200]:
    """what a viewer approves before an app's runnables run as them

     An app in Viewer mode runs its runnables as whoever opens it, and a raw app's frontend SDK token
    acts as them. Each viewer approves each deployed version once, with its settings and the version of
    each script or flow its settings name, unless they or a current workspace admin deployed each of
    those.

    Args:
        workspace (str):
        path (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        GetAppRunApprovalResponse200
    """

    return (
        await asyncio_detailed(
            workspace=workspace,
            path=path,
            client=client,
        )
    ).parsed
