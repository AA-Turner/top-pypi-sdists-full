from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_named_firewall import ComputeNamedFirewall
from ...models.compute_update_named_firewall_request import ComputeUpdateNamedFirewallRequest
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    firewall_id: UUID,
    *,
    body: ComputeUpdateNamedFirewallRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/compute/firewalls/{firewall_id}".format(
            firewall_id=quote(str(firewall_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeNamedFirewall | Error | None:
    if response.status_code == 200:
        response_200 = ComputeNamedFirewall.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ComputeNamedFirewall | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    firewall_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeUpdateNamedFirewallRequest,
) -> Response[ComputeNamedFirewall | Error]:
    """Rename a named firewall or replace its rules.

     ⭐ `rules` replaces the whole set, never adds or removes one. When the rules change, every machine
    following the firewall is marked pending (`applied_at: null`) and a durable background job writes
    the new set to each of them, a bounded number at a time; read the firewall again to watch them catch
    up.

    ⛔⛔ **This can lock you out of every machine that follows it.** A set with no inbound SSH is applied
    exactly as asked; each machine's console still works. The whole rule set is audit-logged. Requires
    `sites.restart`.

    Args:
        firewall_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeUpdateNamedFirewallRequest): Send `name`, `rules` or both. `rules` replaces
            the whole set.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeNamedFirewall | Error]
    """

    kwargs = _get_kwargs(
        firewall_id=firewall_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    firewall_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeUpdateNamedFirewallRequest,
) -> ComputeNamedFirewall | Error | None:
    """Rename a named firewall or replace its rules.

     ⭐ `rules` replaces the whole set, never adds or removes one. When the rules change, every machine
    following the firewall is marked pending (`applied_at: null`) and a durable background job writes
    the new set to each of them, a bounded number at a time; read the firewall again to watch them catch
    up.

    ⛔⛔ **This can lock you out of every machine that follows it.** A set with no inbound SSH is applied
    exactly as asked; each machine's console still works. The whole rule set is audit-logged. Requires
    `sites.restart`.

    Args:
        firewall_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeUpdateNamedFirewallRequest): Send `name`, `rules` or both. `rules` replaces
            the whole set.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeNamedFirewall | Error
    """

    return sync_detailed(
        firewall_id=firewall_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    firewall_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeUpdateNamedFirewallRequest,
) -> Response[ComputeNamedFirewall | Error]:
    """Rename a named firewall or replace its rules.

     ⭐ `rules` replaces the whole set, never adds or removes one. When the rules change, every machine
    following the firewall is marked pending (`applied_at: null`) and a durable background job writes
    the new set to each of them, a bounded number at a time; read the firewall again to watch them catch
    up.

    ⛔⛔ **This can lock you out of every machine that follows it.** A set with no inbound SSH is applied
    exactly as asked; each machine's console still works. The whole rule set is audit-logged. Requires
    `sites.restart`.

    Args:
        firewall_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeUpdateNamedFirewallRequest): Send `name`, `rules` or both. `rules` replaces
            the whole set.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeNamedFirewall | Error]
    """

    kwargs = _get_kwargs(
        firewall_id=firewall_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    firewall_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeUpdateNamedFirewallRequest,
) -> ComputeNamedFirewall | Error | None:
    """Rename a named firewall or replace its rules.

     ⭐ `rules` replaces the whole set, never adds or removes one. When the rules change, every machine
    following the firewall is marked pending (`applied_at: null`) and a durable background job writes
    the new set to each of them, a bounded number at a time; read the firewall again to watch them catch
    up.

    ⛔⛔ **This can lock you out of every machine that follows it.** A set with no inbound SSH is applied
    exactly as asked; each machine's console still works. The whole rule set is audit-logged. Requires
    `sites.restart`.

    Args:
        firewall_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeUpdateNamedFirewallRequest): Send `name`, `rules` or both. `rules` replaces
            the whole set.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeNamedFirewall | Error
    """

    return (
        await asyncio_detailed(
            firewall_id=firewall_id,
            client=client,
            body=body,
        )
    ).parsed
