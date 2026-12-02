from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_named_firewall import ComputeNamedFirewall
from ...models.compute_named_firewall_follower_request import ComputeNamedFirewallFollowerRequest
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    firewall_id: UUID,
    *,
    body: ComputeNamedFirewallFollowerRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/firewalls/{firewall_id}/attach".format(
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
    body: ComputeNamedFirewallFollowerRequest,
) -> Response[ComputeNamedFirewall | Error]:
    """Make a server follow a named firewall.

     The firewall's rules replace the machine's own rule set now, and every later edit of the firewall is
    applied to it too. A machine follows at most one named firewall: attaching another moves it.
    Requires `sites.restart`.

    Args:
        firewall_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeNamedFirewallFollowerRequest):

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
    body: ComputeNamedFirewallFollowerRequest,
) -> ComputeNamedFirewall | Error | None:
    """Make a server follow a named firewall.

     The firewall's rules replace the machine's own rule set now, and every later edit of the firewall is
    applied to it too. A machine follows at most one named firewall: attaching another moves it.
    Requires `sites.restart`.

    Args:
        firewall_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeNamedFirewallFollowerRequest):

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
    body: ComputeNamedFirewallFollowerRequest,
) -> Response[ComputeNamedFirewall | Error]:
    """Make a server follow a named firewall.

     The firewall's rules replace the machine's own rule set now, and every later edit of the firewall is
    applied to it too. A machine follows at most one named firewall: attaching another moves it.
    Requires `sites.restart`.

    Args:
        firewall_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeNamedFirewallFollowerRequest):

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
    body: ComputeNamedFirewallFollowerRequest,
) -> ComputeNamedFirewall | Error | None:
    """Make a server follow a named firewall.

     The firewall's rules replace the machine's own rule set now, and every later edit of the firewall is
    applied to it too. A machine follows at most one named firewall: attaching another moves it.
    Requires `sites.restart`.

    Args:
        firewall_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeNamedFirewallFollowerRequest):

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
