from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.get_lead_store_share_outbound_refused_pool import GetLeadStoreShareOutboundRefusedPool
from ...models.get_lead_store_share_outbound_refused_project import GetLeadStoreShareOutboundRefusedProject
from ...models.lead_share_refused_set import LeadShareRefusedSet
from ...types import UNSET, Response


def _get_kwargs(
    *,
    project: GetLeadStoreShareOutboundRefusedProject,
    pool: GetLeadStoreShareOutboundRefusedPool,
    x_share_timestamp: str,
    x_share_signature: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Share-Timestamp"] = str(x_share_timestamp)

    headers["X-Share-Signature"] = str(x_share_signature)

    params: dict[str, Any] = {}

    json_project = project.value
    params["project"] = json_project

    json_pool = pool.value
    params["pool"] = json_pool

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/leadstore/share/outbound/refused",
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | LeadShareRefusedSet | None:
    if response.status_code == 200:
        response_200 = LeadShareRefusedSet.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = cast(Any, None)
        return response_400

    if response.status_code == 401:
        response_401 = cast(Any, None)
        return response_401

    if response.status_code == 403:
        response_403 = cast(Any, None)
        return response_403

    if response.status_code == 404:
        response_404 = cast(Any, None)
        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | LeadShareRefusedSet]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    project: GetLeadStoreShareOutboundRefusedProject,
    pool: GetLeadStoreShareOutboundRefusedPool,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Response[Any | LeadShareRefusedSet]:
    """A sister project reads one of its pools' refused countries and lead languages.

     Signed exactly like `/v1/leadstore/share/feed` (GET: timestamp, path and raw query). Only the
    signing project's own pools: another project's pool is a 400. A pool with no row answers empty lists
    (nothing refused).

    Args:
        project (GetLeadStoreShareOutboundRefusedProject):
        pool (GetLeadStoreShareOutboundRefusedPool):
        x_share_timestamp (str):
        x_share_signature (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | LeadShareRefusedSet]
    """

    kwargs = _get_kwargs(
        project=project,
        pool=pool,
        x_share_timestamp=x_share_timestamp,
        x_share_signature=x_share_signature,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    project: GetLeadStoreShareOutboundRefusedProject,
    pool: GetLeadStoreShareOutboundRefusedPool,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Any | LeadShareRefusedSet | None:
    """A sister project reads one of its pools' refused countries and lead languages.

     Signed exactly like `/v1/leadstore/share/feed` (GET: timestamp, path and raw query). Only the
    signing project's own pools: another project's pool is a 400. A pool with no row answers empty lists
    (nothing refused).

    Args:
        project (GetLeadStoreShareOutboundRefusedProject):
        pool (GetLeadStoreShareOutboundRefusedPool):
        x_share_timestamp (str):
        x_share_signature (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | LeadShareRefusedSet
    """

    return sync_detailed(
        client=client,
        project=project,
        pool=pool,
        x_share_timestamp=x_share_timestamp,
        x_share_signature=x_share_signature,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    project: GetLeadStoreShareOutboundRefusedProject,
    pool: GetLeadStoreShareOutboundRefusedPool,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Response[Any | LeadShareRefusedSet]:
    """A sister project reads one of its pools' refused countries and lead languages.

     Signed exactly like `/v1/leadstore/share/feed` (GET: timestamp, path and raw query). Only the
    signing project's own pools: another project's pool is a 400. A pool with no row answers empty lists
    (nothing refused).

    Args:
        project (GetLeadStoreShareOutboundRefusedProject):
        pool (GetLeadStoreShareOutboundRefusedPool):
        x_share_timestamp (str):
        x_share_signature (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | LeadShareRefusedSet]
    """

    kwargs = _get_kwargs(
        project=project,
        pool=pool,
        x_share_timestamp=x_share_timestamp,
        x_share_signature=x_share_signature,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    project: GetLeadStoreShareOutboundRefusedProject,
    pool: GetLeadStoreShareOutboundRefusedPool,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Any | LeadShareRefusedSet | None:
    """A sister project reads one of its pools' refused countries and lead languages.

     Signed exactly like `/v1/leadstore/share/feed` (GET: timestamp, path and raw query). Only the
    signing project's own pools: another project's pool is a 400. A pool with no row answers empty lists
    (nothing refused).

    Args:
        project (GetLeadStoreShareOutboundRefusedProject):
        pool (GetLeadStoreShareOutboundRefusedPool):
        x_share_timestamp (str):
        x_share_signature (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | LeadShareRefusedSet
    """

    return (
        await asyncio_detailed(
            client=client,
            project=project,
            pool=pool,
            x_share_timestamp=x_share_timestamp,
            x_share_signature=x_share_signature,
        )
    ).parsed
