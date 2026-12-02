from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server_firewall import ComputeServerFirewall
from ...models.compute_server_set_firewall_request import ComputeServerSetFirewallRequest
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    *,
    body: ComputeServerSetFirewallRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/compute/servers/{server_id}/firewall".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeServerFirewall | Error | None:
    if response.status_code == 200:
        response_200 = ComputeServerFirewall.from_dict(response.json())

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
) -> Response[ComputeServerFirewall | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeServerSetFirewallRequest,
) -> Response[ComputeServerFirewall | Error]:
    """Replace a server's firewall rules.

     ⭐ **PUT, and the verb is the contract**: this replaces the entire rule set. The provider's write is
    atomic, and an add/remove surface layered over an atomic replace is how two people editing at once
    discard each other's rule with both requests reporting success.

    ⛔⛔ **This can lock the customer out of their own machine.** A set with no inbound SSH is applied
    exactly as asked and their next connection is refused. That is why `openComputeServerConsole`
    exists, and why a client should say so beside this control.

    Refused when more than one firewall is applied to the machine: the effective policy is their union,
    so editing one and reporting the result would be false in the dangerous direction. The whole rule
    set is audit-logged, not a count — when a customer reports being locked out, "12 rules were set"
    answers nothing. Requires `sites.restart`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerSetFirewallRequest): ⛔ **Whole-set replacement, never add or remove.**
            The provider's write is atomic, and a per-rule surface layered over an atomic replace is
            how two people editing at once silently discard each other's rule while both requests
            report success.

            ⛔⛔ **This can lock a customer out of their own machine.** A set with no inbound SSH is
            applied exactly as asked; the out-of-band console is the way back in.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerFirewall | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeServerSetFirewallRequest,
) -> ComputeServerFirewall | Error | None:
    """Replace a server's firewall rules.

     ⭐ **PUT, and the verb is the contract**: this replaces the entire rule set. The provider's write is
    atomic, and an add/remove surface layered over an atomic replace is how two people editing at once
    discard each other's rule with both requests reporting success.

    ⛔⛔ **This can lock the customer out of their own machine.** A set with no inbound SSH is applied
    exactly as asked and their next connection is refused. That is why `openComputeServerConsole`
    exists, and why a client should say so beside this control.

    Refused when more than one firewall is applied to the machine: the effective policy is their union,
    so editing one and reporting the result would be false in the dangerous direction. The whole rule
    set is audit-logged, not a count — when a customer reports being locked out, "12 rules were set"
    answers nothing. Requires `sites.restart`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerSetFirewallRequest): ⛔ **Whole-set replacement, never add or remove.**
            The provider's write is atomic, and a per-rule surface layered over an atomic replace is
            how two people editing at once silently discard each other's rule while both requests
            report success.

            ⛔⛔ **This can lock a customer out of their own machine.** A set with no inbound SSH is
            applied exactly as asked; the out-of-band console is the way back in.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerFirewall | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeServerSetFirewallRequest,
) -> Response[ComputeServerFirewall | Error]:
    """Replace a server's firewall rules.

     ⭐ **PUT, and the verb is the contract**: this replaces the entire rule set. The provider's write is
    atomic, and an add/remove surface layered over an atomic replace is how two people editing at once
    discard each other's rule with both requests reporting success.

    ⛔⛔ **This can lock the customer out of their own machine.** A set with no inbound SSH is applied
    exactly as asked and their next connection is refused. That is why `openComputeServerConsole`
    exists, and why a client should say so beside this control.

    Refused when more than one firewall is applied to the machine: the effective policy is their union,
    so editing one and reporting the result would be false in the dangerous direction. The whole rule
    set is audit-logged, not a count — when a customer reports being locked out, "12 rules were set"
    answers nothing. Requires `sites.restart`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerSetFirewallRequest): ⛔ **Whole-set replacement, never add or remove.**
            The provider's write is atomic, and a per-rule surface layered over an atomic replace is
            how two people editing at once silently discard each other's rule while both requests
            report success.

            ⛔⛔ **This can lock a customer out of their own machine.** A set with no inbound SSH is
            applied exactly as asked; the out-of-band console is the way back in.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerFirewall | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeServerSetFirewallRequest,
) -> ComputeServerFirewall | Error | None:
    """Replace a server's firewall rules.

     ⭐ **PUT, and the verb is the contract**: this replaces the entire rule set. The provider's write is
    atomic, and an add/remove surface layered over an atomic replace is how two people editing at once
    discard each other's rule with both requests reporting success.

    ⛔⛔ **This can lock the customer out of their own machine.** A set with no inbound SSH is applied
    exactly as asked and their next connection is refused. That is why `openComputeServerConsole`
    exists, and why a client should say so beside this control.

    Refused when more than one firewall is applied to the machine: the effective policy is their union,
    so editing one and reporting the result would be false in the dangerous direction. The whole rule
    set is audit-logged, not a count — when a customer reports being locked out, "12 rules were set"
    answers nothing. Requires `sites.restart`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerSetFirewallRequest): ⛔ **Whole-set replacement, never add or remove.**
            The provider's write is atomic, and a per-rule surface layered over an atomic replace is
            how two people editing at once silently discard each other's rule while both requests
            report success.

            ⛔⛔ **This can lock a customer out of their own machine.** A set with no inbound SSH is
            applied exactly as asked; the out-of-band console is the way back in.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerFirewall | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
        )
    ).parsed
