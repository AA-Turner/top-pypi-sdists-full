from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_cluster import ComputeCluster
from ...models.compute_create_cluster_request import ComputeCreateClusterRequest
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: ComputeCreateClusterRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/clusters",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ComputeCluster | Error | None:
    if response.status_code == 202:
        response_202 = ComputeCluster.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ComputeCluster | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ComputeCreateClusterRequest,
) -> Response[ComputeCluster | Error]:
    """Create a k3s cluster, optionally with Argo CD.

     **202.** One control-plane machine and `worker_count` workers, each an ordinary pay-by-the-hour
    server, built into a private network. Kubernetes comes from the k3s stable channel and Argo CD from
    its stable manifests; the versions actually installed are read back from the cluster.

    ⛔ The balance must cover every machine's runway before anything is built. Quote it first with
    `quoteComputeCluster`. Requires `billing.payment.manage`.

    Args:
        body (ComputeCreateClusterRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeCluster | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: ComputeCreateClusterRequest,
) -> ComputeCluster | Error | None:
    """Create a k3s cluster, optionally with Argo CD.

     **202.** One control-plane machine and `worker_count` workers, each an ordinary pay-by-the-hour
    server, built into a private network. Kubernetes comes from the k3s stable channel and Argo CD from
    its stable manifests; the versions actually installed are read back from the cluster.

    ⛔ The balance must cover every machine's runway before anything is built. Quote it first with
    `quoteComputeCluster`. Requires `billing.payment.manage`.

    Args:
        body (ComputeCreateClusterRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeCluster | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ComputeCreateClusterRequest,
) -> Response[ComputeCluster | Error]:
    """Create a k3s cluster, optionally with Argo CD.

     **202.** One control-plane machine and `worker_count` workers, each an ordinary pay-by-the-hour
    server, built into a private network. Kubernetes comes from the k3s stable channel and Argo CD from
    its stable manifests; the versions actually installed are read back from the cluster.

    ⛔ The balance must cover every machine's runway before anything is built. Quote it first with
    `quoteComputeCluster`. Requires `billing.payment.manage`.

    Args:
        body (ComputeCreateClusterRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeCluster | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ComputeCreateClusterRequest,
) -> ComputeCluster | Error | None:
    """Create a k3s cluster, optionally with Argo CD.

     **202.** One control-plane machine and `worker_count` workers, each an ordinary pay-by-the-hour
    server, built into a private network. Kubernetes comes from the k3s stable channel and Argo CD from
    its stable manifests; the versions actually installed are read back from the cluster.

    ⛔ The balance must cover every machine's runway before anything is built. Quote it first with
    `quoteComputeCluster`. Requires `billing.payment.manage`.

    Args:
        body (ComputeCreateClusterRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeCluster | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
