from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_reverse_dns_list import ComputeReverseDnsList
from ...models.compute_reverse_dns_request import ComputeReverseDnsRequest
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    *,
    body: ComputeReverseDnsRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/compute/servers/{server_id}/reverse-dns".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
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
    body: ComputeReverseDnsRequest,
) -> Response[ComputeReverseDnsList | Error]:
    """Point one address's PTR at a hostname, or reset it.

     ⛔ `ip` is required and is never inferred from the machine: a machine has an IPv4 and an IPv6 address
    with **different** default states, so "set the PTR of this server" is not a well-formed request. An
    empty `hostname` resets that address to the provider's own default, which is a real thing to want
    and is not the same as leaving it alone.

    ⛔⛔ **The hostname must resolve forward to this address, and that is checked before anything is
    written.** Receiving mail servers check forward-confirmed reverse DNS, so a PTR whose name does not
    point back is *worse* than the supplier's default: it looks configured on the screen and still fails
    delivery. A name that does not resolve at all is refused too — "we could not look it up" is not
    evidence the record exists.

    An `ip` the machine does not hold is `422`, and that refusal is the tenancy boundary: the provider
    would happily set a PTR for any address on the account, including another customer's. Requires
    `sites.restart`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeReverseDnsRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeReverseDnsList | Error]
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
    body: ComputeReverseDnsRequest,
) -> ComputeReverseDnsList | Error | None:
    """Point one address's PTR at a hostname, or reset it.

     ⛔ `ip` is required and is never inferred from the machine: a machine has an IPv4 and an IPv6 address
    with **different** default states, so "set the PTR of this server" is not a well-formed request. An
    empty `hostname` resets that address to the provider's own default, which is a real thing to want
    and is not the same as leaving it alone.

    ⛔⛔ **The hostname must resolve forward to this address, and that is checked before anything is
    written.** Receiving mail servers check forward-confirmed reverse DNS, so a PTR whose name does not
    point back is *worse* than the supplier's default: it looks configured on the screen and still fails
    delivery. A name that does not resolve at all is refused too — "we could not look it up" is not
    evidence the record exists.

    An `ip` the machine does not hold is `422`, and that refusal is the tenancy boundary: the provider
    would happily set a PTR for any address on the account, including another customer's. Requires
    `sites.restart`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeReverseDnsRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeReverseDnsList | Error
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
    body: ComputeReverseDnsRequest,
) -> Response[ComputeReverseDnsList | Error]:
    """Point one address's PTR at a hostname, or reset it.

     ⛔ `ip` is required and is never inferred from the machine: a machine has an IPv4 and an IPv6 address
    with **different** default states, so "set the PTR of this server" is not a well-formed request. An
    empty `hostname` resets that address to the provider's own default, which is a real thing to want
    and is not the same as leaving it alone.

    ⛔⛔ **The hostname must resolve forward to this address, and that is checked before anything is
    written.** Receiving mail servers check forward-confirmed reverse DNS, so a PTR whose name does not
    point back is *worse* than the supplier's default: it looks configured on the screen and still fails
    delivery. A name that does not resolve at all is refused too — "we could not look it up" is not
    evidence the record exists.

    An `ip` the machine does not hold is `422`, and that refusal is the tenancy boundary: the provider
    would happily set a PTR for any address on the account, including another customer's. Requires
    `sites.restart`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeReverseDnsRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeReverseDnsList | Error]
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
    body: ComputeReverseDnsRequest,
) -> ComputeReverseDnsList | Error | None:
    """Point one address's PTR at a hostname, or reset it.

     ⛔ `ip` is required and is never inferred from the machine: a machine has an IPv4 and an IPv6 address
    with **different** default states, so "set the PTR of this server" is not a well-formed request. An
    empty `hostname` resets that address to the provider's own default, which is a real thing to want
    and is not the same as leaving it alone.

    ⛔⛔ **The hostname must resolve forward to this address, and that is checked before anything is
    written.** Receiving mail servers check forward-confirmed reverse DNS, so a PTR whose name does not
    point back is *worse* than the supplier's default: it looks configured on the screen and still fails
    delivery. A name that does not resolve at all is refused too — "we could not look it up" is not
    evidence the record exists.

    An `ip` the machine does not hold is `422`, and that refusal is the tenancy boundary: the provider
    would happily set a PTR for any address on the account, including another customer's. Requires
    `sites.restart`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeReverseDnsRequest):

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
            body=body,
        )
    ).parsed
