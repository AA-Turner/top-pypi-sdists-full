from http import HTTPStatus
from typing import Any, Dict, Optional, Union

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    worker_group: Union[Unset, None, str] = UNSET,
    namespace: Union[Unset, None, str] = UNSET,
    deployment: Union[Unset, None, str] = UNSET,
) -> Dict[str, Any]:
    pass

    params: Dict[str, Any] = {}
    params["worker_group"] = worker_group

    params["namespace"] = namespace

    params["deployment"] = deployment

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    return {
        "method": "get",
        "url": "/configs/native_kubernetes_autoscaling_healthcheck",
        "params": params,
    }


def _parse_response(*, client: Union[AuthenticatedClient, Client], response: httpx.Response) -> Optional[Any]:
    if response.status_code == HTTPStatus.OK:
        return None
    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: Union[AuthenticatedClient, Client], response: httpx.Response) -> Response[Any]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: Union[AuthenticatedClient, Client],
    worker_group: Union[Unset, None, str] = UNSET,
    namespace: Union[Unset, None, str] = UNSET,
    deployment: Union[Unset, None, str] = UNSET,
) -> Response[Any]:
    """Check Kubernetes autoscaling health for a worker group

    Args:
        worker_group (Union[Unset, None, str]):
        namespace (Union[Unset, None, str]):
        deployment (Union[Unset, None, str]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        worker_group=worker_group,
        namespace=namespace,
        deployment=deployment,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


async def asyncio_detailed(
    *,
    client: Union[AuthenticatedClient, Client],
    worker_group: Union[Unset, None, str] = UNSET,
    namespace: Union[Unset, None, str] = UNSET,
    deployment: Union[Unset, None, str] = UNSET,
) -> Response[Any]:
    """Check Kubernetes autoscaling health for a worker group

    Args:
        worker_group (Union[Unset, None, str]):
        namespace (Union[Unset, None, str]):
        deployment (Union[Unset, None, str]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        worker_group=worker_group,
        namespace=namespace,
        deployment=deployment,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)
