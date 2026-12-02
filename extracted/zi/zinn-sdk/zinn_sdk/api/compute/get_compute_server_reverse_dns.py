from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_reverse_dns_list import ComputeReverseDnsList
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/compute/servers/{server_id}/reverse-dns".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeReverseDnsList | Error | None:
    if response.status_code == 200:
        response_200 = ComputeReverseDnsList.from_dict(response.json())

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
) -> Response[ComputeReverseDnsList | Error]:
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
) -> Response[ComputeReverseDnsList | Error]:
    """The PTR of every public address on a machine.

     ⭐ **The highest-value control on a machine we source ourselves**, and the platform had none anywhere
    before it. A freshly built machine's IPv4 PTR is the *supplier's* own hostname, which does two
    things at once: it **names our supplier** to anyone who runs `dig -x`, and it **breaks outbound
    mail**, because every receiving mail server of consequence checks forward-confirmed reverse DNS.

    ⛔⛔ **A blank `hostname` means the address has NO PTR at all — it does not mean "the default".**
    Measured across every machine on our own account: each IPv4 carries a supplier default and each IPv6
    carries nothing. Render the two differently, or you tell a customer their IPv6 leaks when it does
    not, and hide the address that does.

    Read live on every request and never cached: a PTR can be changed at the provider, and a cached one
    is a claim about the past presented as the present. Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeReverseDnsList | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ComputeReverseDnsList | Error | None:
    """The PTR of every public address on a machine.

     ⭐ **The highest-value control on a machine we source ourselves**, and the platform had none anywhere
    before it. A freshly built machine's IPv4 PTR is the *supplier's* own hostname, which does two
    things at once: it **names our supplier** to anyone who runs `dig -x`, and it **breaks outbound
    mail**, because every receiving mail server of consequence checks forward-confirmed reverse DNS.

    ⛔⛔ **A blank `hostname` means the address has NO PTR at all — it does not mean "the default".**
    Measured across every machine on our own account: each IPv4 carries a supplier default and each IPv6
    carries nothing. Render the two differently, or you tell a customer their IPv6 leaks when it does
    not, and hide the address that does.

    Read live on every request and never cached: a PTR can be changed at the provider, and a cached one
    is a claim about the past presented as the present. Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeReverseDnsList | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ComputeReverseDnsList | Error]:
    """The PTR of every public address on a machine.

     ⭐ **The highest-value control on a machine we source ourselves**, and the platform had none anywhere
    before it. A freshly built machine's IPv4 PTR is the *supplier's* own hostname, which does two
    things at once: it **names our supplier** to anyone who runs `dig -x`, and it **breaks outbound
    mail**, because every receiving mail server of consequence checks forward-confirmed reverse DNS.

    ⛔⛔ **A blank `hostname` means the address has NO PTR at all — it does not mean "the default".**
    Measured across every machine on our own account: each IPv4 carries a supplier default and each IPv6
    carries nothing. Render the two differently, or you tell a customer their IPv6 leaks when it does
    not, and hide the address that does.

    Read live on every request and never cached: a PTR can be changed at the provider, and a cached one
    is a claim about the past presented as the present. Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeReverseDnsList | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ComputeReverseDnsList | Error | None:
    """The PTR of every public address on a machine.

     ⭐ **The highest-value control on a machine we source ourselves**, and the platform had none anywhere
    before it. A freshly built machine's IPv4 PTR is the *supplier's* own hostname, which does two
    things at once: it **names our supplier** to anyone who runs `dig -x`, and it **breaks outbound
    mail**, because every receiving mail server of consequence checks forward-confirmed reverse DNS.

    ⛔⛔ **A blank `hostname` means the address has NO PTR at all — it does not mean "the default".**
    Measured across every machine on our own account: each IPv4 carries a supplier default and each IPv6
    carries nothing. Render the two differently, or you tell a customer their IPv6 leaks when it does
    not, and hide the address that does.

    Read live on every request and never cached: a PTR can be changed at the provider, and a cached one
    is a claim about the past presented as the present. Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeReverseDnsList | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
        )
    ).parsed
