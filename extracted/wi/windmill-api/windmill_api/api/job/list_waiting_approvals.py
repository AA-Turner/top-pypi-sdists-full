from http import HTTPStatus
from typing import Any, Dict, Optional, Union

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.list_waiting_approvals_response_200 import ListWaitingApprovalsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    workspace: str,
    *,
    all_: Union[Unset, None, bool] = UNSET,
) -> Dict[str, Any]:
    pass

    params: Dict[str, Any] = {}
    params["all"] = all_

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    return {
        "method": "get",
        "url": "/w/{workspace}/jobs/approvals/waiting".format(
            workspace=workspace,
        ),
        "params": params,
    }


def _parse_response(
    *, client: Union[AuthenticatedClient, Client], response: httpx.Response
) -> Optional[ListWaitingApprovalsResponse200]:
    if response.status_code == HTTPStatus.OK:
        response_200 = ListWaitingApprovalsResponse200.from_dict(response.json())

        return response_200
    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: Union[AuthenticatedClient, Client], response: httpx.Response
) -> Response[ListWaitingApprovalsResponse200]:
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
    all_: Union[Unset, None, bool] = UNSET,
) -> Response[ListWaitingApprovalsResponse200]:
    """list the runs waiting for an approval the caller can give

     Runs suspended on an approval step the caller can approve, by the same check the approval itself
    runs, newest first, excluding steps the caller already approved. A step that does not require login
    is listed only to callers who can read its run.

    Args:
        workspace (str):
        all_ (Union[Unset, None, bool]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ListWaitingApprovalsResponse200]
    """

    kwargs = _get_kwargs(
        workspace=workspace,
        all_=all_,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    workspace: str,
    *,
    client: Union[AuthenticatedClient, Client],
    all_: Union[Unset, None, bool] = UNSET,
) -> Optional[ListWaitingApprovalsResponse200]:
    """list the runs waiting for an approval the caller can give

     Runs suspended on an approval step the caller can approve, by the same check the approval itself
    runs, newest first, excluding steps the caller already approved. A step that does not require login
    is listed only to callers who can read its run.

    Args:
        workspace (str):
        all_ (Union[Unset, None, bool]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ListWaitingApprovalsResponse200
    """

    return sync_detailed(
        workspace=workspace,
        client=client,
        all_=all_,
    ).parsed


async def asyncio_detailed(
    workspace: str,
    *,
    client: Union[AuthenticatedClient, Client],
    all_: Union[Unset, None, bool] = UNSET,
) -> Response[ListWaitingApprovalsResponse200]:
    """list the runs waiting for an approval the caller can give

     Runs suspended on an approval step the caller can approve, by the same check the approval itself
    runs, newest first, excluding steps the caller already approved. A step that does not require login
    is listed only to callers who can read its run.

    Args:
        workspace (str):
        all_ (Union[Unset, None, bool]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ListWaitingApprovalsResponse200]
    """

    kwargs = _get_kwargs(
        workspace=workspace,
        all_=all_,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    workspace: str,
    *,
    client: Union[AuthenticatedClient, Client],
    all_: Union[Unset, None, bool] = UNSET,
) -> Optional[ListWaitingApprovalsResponse200]:
    """list the runs waiting for an approval the caller can give

     Runs suspended on an approval step the caller can approve, by the same check the approval itself
    runs, newest first, excluding steps the caller already approved. A step that does not require login
    is listed only to callers who can read its run.

    Args:
        workspace (str):
        all_ (Union[Unset, None, bool]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ListWaitingApprovalsResponse200
    """

    return (
        await asyncio_detailed(
            workspace=workspace,
            client=client,
            all_=all_,
        )
    ).parsed
