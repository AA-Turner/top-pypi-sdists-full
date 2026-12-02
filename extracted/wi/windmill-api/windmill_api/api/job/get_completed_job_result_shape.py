from http import HTTPStatus
from typing import Any, Dict, Optional, Union

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.get_completed_job_result_shape_response_200 import GetCompletedJobResultShapeResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    workspace: str,
    id: str,
    *,
    json_path: Union[Unset, None, str] = UNSET,
) -> Dict[str, Any]:
    pass

    params: Dict[str, Any] = {}
    params["json_path"] = json_path

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    return {
        "method": "get",
        "url": "/w/{workspace}/jobs_u/completed/get_result_shape/{id}".format(
            workspace=workspace,
            id=id,
        ),
        "params": params,
    }


def _parse_response(
    *, client: Union[AuthenticatedClient, Client], response: httpx.Response
) -> Optional[GetCompletedJobResultShapeResponse200]:
    if response.status_code == HTTPStatus.OK:
        response_200 = GetCompletedJobResultShapeResponse200.from_dict(response.json())

        return response_200
    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: Union[AuthenticatedClient, Client], response: httpx.Response
) -> Response[GetCompletedJobResultShapeResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    workspace: str,
    id: str,
    *,
    client: Union[AuthenticatedClient, Client],
    json_path: Union[Unset, None, str] = UNSET,
) -> Response[GetCompletedJobResultShapeResponse200]:
    """get the outline of a completed job's result

     The JSON length and keys of a completed job's result, or of the value at `json_path`
    in it, and the same for each of the first 100 elements of a list. Lets a viewer offer
    the parts of a result too large to send inline without reading all of it.

    Args:
        workspace (str):
        id (str):
        json_path (Union[Unset, None, str]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[GetCompletedJobResultShapeResponse200]
    """

    kwargs = _get_kwargs(
        workspace=workspace,
        id=id,
        json_path=json_path,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    workspace: str,
    id: str,
    *,
    client: Union[AuthenticatedClient, Client],
    json_path: Union[Unset, None, str] = UNSET,
) -> Optional[GetCompletedJobResultShapeResponse200]:
    """get the outline of a completed job's result

     The JSON length and keys of a completed job's result, or of the value at `json_path`
    in it, and the same for each of the first 100 elements of a list. Lets a viewer offer
    the parts of a result too large to send inline without reading all of it.

    Args:
        workspace (str):
        id (str):
        json_path (Union[Unset, None, str]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        GetCompletedJobResultShapeResponse200
    """

    return sync_detailed(
        workspace=workspace,
        id=id,
        client=client,
        json_path=json_path,
    ).parsed


async def asyncio_detailed(
    workspace: str,
    id: str,
    *,
    client: Union[AuthenticatedClient, Client],
    json_path: Union[Unset, None, str] = UNSET,
) -> Response[GetCompletedJobResultShapeResponse200]:
    """get the outline of a completed job's result

     The JSON length and keys of a completed job's result, or of the value at `json_path`
    in it, and the same for each of the first 100 elements of a list. Lets a viewer offer
    the parts of a result too large to send inline without reading all of it.

    Args:
        workspace (str):
        id (str):
        json_path (Union[Unset, None, str]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[GetCompletedJobResultShapeResponse200]
    """

    kwargs = _get_kwargs(
        workspace=workspace,
        id=id,
        json_path=json_path,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    workspace: str,
    id: str,
    *,
    client: Union[AuthenticatedClient, Client],
    json_path: Union[Unset, None, str] = UNSET,
) -> Optional[GetCompletedJobResultShapeResponse200]:
    """get the outline of a completed job's result

     The JSON length and keys of a completed job's result, or of the value at `json_path`
    in it, and the same for each of the first 100 elements of a list. Lets a viewer offer
    the parts of a result too large to send inline without reading all of it.

    Args:
        workspace (str):
        id (str):
        json_path (Union[Unset, None, str]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        GetCompletedJobResultShapeResponse200
    """

    return (
        await asyncio_detailed(
            workspace=workspace,
            id=id,
            client=client,
            json_path=json_path,
        )
    ).parsed
