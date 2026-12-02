from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_edge_policy import ResellerEdgePolicy
from ...models.reseller_edge_policy_write import ResellerEdgePolicyWrite
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    *,
    body: ResellerEdgePolicyWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/reseller/edge-policy/clients/{org_id}".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResellerEdgePolicy | None:
    if response.status_code == 200:
        response_200 = ResellerEdgePolicy.from_dict(response.json())

        return response_200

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ResellerEdgePolicy]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerEdgePolicyWrite,
) -> Response[Error | ResellerEdgePolicy]:
    """Turn networks on and off for one client.

     Per-client control inside what you already offer. This can only narrow **further**: a network you
    have turned off for everybody stays off for this client whatever you send here. Unlike your own
    policy, turning off every network for one client is allowed — that client simply creates no new
    sites — and their running sites are untouched. An org id that is not one of your clients is a 404.
    Requires `reseller.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerEdgePolicyWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerEdgePolicy]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerEdgePolicyWrite,
) -> Error | ResellerEdgePolicy | None:
    """Turn networks on and off for one client.

     Per-client control inside what you already offer. This can only narrow **further**: a network you
    have turned off for everybody stays off for this client whatever you send here. Unlike your own
    policy, turning off every network for one client is allowed — that client simply creates no new
    sites — and their running sites are untouched. An org id that is not one of your clients is a 404.
    Requires `reseller.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerEdgePolicyWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerEdgePolicy
    """

    return sync_detailed(
        org_id=org_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerEdgePolicyWrite,
) -> Response[Error | ResellerEdgePolicy]:
    """Turn networks on and off for one client.

     Per-client control inside what you already offer. This can only narrow **further**: a network you
    have turned off for everybody stays off for this client whatever you send here. Unlike your own
    policy, turning off every network for one client is allowed — that client simply creates no new
    sites — and their running sites are untouched. An org id that is not one of your clients is a 404.
    Requires `reseller.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerEdgePolicyWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerEdgePolicy]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerEdgePolicyWrite,
) -> Error | ResellerEdgePolicy | None:
    """Turn networks on and off for one client.

     Per-client control inside what you already offer. This can only narrow **further**: a network you
    have turned off for everybody stays off for this client whatever you send here. Unlike your own
    policy, turning off every network for one client is allowed — that client simply creates no new
    sites — and their running sites are untouched. An org id that is not one of your clients is a 404.
    Requires `reseller.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerEdgePolicyWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerEdgePolicy
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
            body=body,
        )
    ).parsed
