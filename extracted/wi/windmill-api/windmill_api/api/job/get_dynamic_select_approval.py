from http import HTTPStatus
from typing import Any, Dict, Optional, Union

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.get_dynamic_select_approval_response_200 import GetDynamicSelectApprovalResponse200
from ...models.get_dynamic_select_approval_runnable_kind import GetDynamicSelectApprovalRunnableKind
from ...types import UNSET, Response


def _get_kwargs(
    workspace: str,
    *,
    path: str,
    runnable_kind: GetDynamicSelectApprovalRunnableKind,
) -> Dict[str, Any]:
    pass

    params: Dict[str, Any] = {}
    params["path"] = path

    json_runnable_kind = runnable_kind.value

    params["runnable_kind"] = json_runnable_kind

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    return {
        "method": "get",
        "url": "/w/{workspace}/jobs/dynamic_select_approval".format(
            workspace=workspace,
        ),
        "params": params,
    }


def _parse_response(
    *, client: Union[AuthenticatedClient, Client], response: httpx.Response
) -> Optional[GetDynamicSelectApprovalResponse200]:
    if response.status_code == HTTPStatus.OK:
        response_200 = GetDynamicSelectApprovalResponse200.from_dict(response.json())

        return response_200
    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: Union[AuthenticatedClient, Client], response: httpx.Response
) -> Response[GetDynamicSelectApprovalResponse200]:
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
    path: str,
    runnable_kind: GetDynamicSelectApprovalRunnableKind,
) -> Response[GetDynamicSelectApprovalResponse200]:
    """get whether the caller approved a deployed runnable's dynamic select functions

     A deployed runnable's dynamic select functions run as their caller when a form opens, so a caller
    who did not deploy its current version approves that version first. Returns the code that would run,
    for the caller to read before approving.

    Args:
        workspace (str):
        path (str):
        runnable_kind (GetDynamicSelectApprovalRunnableKind):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[GetDynamicSelectApprovalResponse200]
    """

    kwargs = _get_kwargs(
        workspace=workspace,
        path=path,
        runnable_kind=runnable_kind,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    workspace: str,
    *,
    client: Union[AuthenticatedClient, Client],
    path: str,
    runnable_kind: GetDynamicSelectApprovalRunnableKind,
) -> Optional[GetDynamicSelectApprovalResponse200]:
    """get whether the caller approved a deployed runnable's dynamic select functions

     A deployed runnable's dynamic select functions run as their caller when a form opens, so a caller
    who did not deploy its current version approves that version first. Returns the code that would run,
    for the caller to read before approving.

    Args:
        workspace (str):
        path (str):
        runnable_kind (GetDynamicSelectApprovalRunnableKind):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        GetDynamicSelectApprovalResponse200
    """

    return sync_detailed(
        workspace=workspace,
        client=client,
        path=path,
        runnable_kind=runnable_kind,
    ).parsed


async def asyncio_detailed(
    workspace: str,
    *,
    client: Union[AuthenticatedClient, Client],
    path: str,
    runnable_kind: GetDynamicSelectApprovalRunnableKind,
) -> Response[GetDynamicSelectApprovalResponse200]:
    """get whether the caller approved a deployed runnable's dynamic select functions

     A deployed runnable's dynamic select functions run as their caller when a form opens, so a caller
    who did not deploy its current version approves that version first. Returns the code that would run,
    for the caller to read before approving.

    Args:
        workspace (str):
        path (str):
        runnable_kind (GetDynamicSelectApprovalRunnableKind):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[GetDynamicSelectApprovalResponse200]
    """

    kwargs = _get_kwargs(
        workspace=workspace,
        path=path,
        runnable_kind=runnable_kind,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    workspace: str,
    *,
    client: Union[AuthenticatedClient, Client],
    path: str,
    runnable_kind: GetDynamicSelectApprovalRunnableKind,
) -> Optional[GetDynamicSelectApprovalResponse200]:
    """get whether the caller approved a deployed runnable's dynamic select functions

     A deployed runnable's dynamic select functions run as their caller when a form opens, so a caller
    who did not deploy its current version approves that version first. Returns the code that would run,
    for the caller to read before approving.

    Args:
        workspace (str):
        path (str):
        runnable_kind (GetDynamicSelectApprovalRunnableKind):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        GetDynamicSelectApprovalResponse200
    """

    return (
        await asyncio_detailed(
            workspace=workspace,
            client=client,
            path=path,
            runnable_kind=runnable_kind,
        )
    ).parsed
