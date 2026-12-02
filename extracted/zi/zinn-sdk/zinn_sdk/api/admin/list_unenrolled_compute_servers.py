from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_unenrolled_servers import ComputeUnenrolledServers
from ...models.error import Error
from ...models.list_unenrolled_compute_servers_target import ListUnenrolledComputeServersTarget
from ...types import UNSET, Response


def _get_kwargs(
    *,
    target: ListUnenrolledComputeServersTarget,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_target = target.value
    params["target"] = json_target

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/compute/discover",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeUnenrolledServers | Error | None:
    if response.status_code == 200:
        response_200 = ComputeUnenrolledServers.from_dict(response.json())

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
) -> Response[ComputeUnenrolledServers | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    target: ListUnenrolledComputeServersTarget,
) -> Response[ComputeUnenrolledServers | Error]:
    """Machines at a provider, enrolled or not.

     Every machine on a range's provider account, with whether the platform already holds a row for it
    and which organisation owns it.

    ⛔⛔ **Staff-only, and structurally so — this reads the WHOLE reseller account.** It is the one call
    that deliberately does what the customer-facing listing forbids: the provider's list is every
    customer's machines. That is correct here, because an operator is asking "what do we own that the
    platform does not know about?", and it never reaches a tenant-scoped surface.

    ⭐ It exists because the answer was **everything**. A machine bought outside the cart — at the
    provider's own panel, or inherited with an account — has no row here, and every customer-facing
    compute route is addressed by our identifier. With no rows, a whole product line is built, routed,
    tested and unreachable. Requires `abuse.manage`.

    Args:
        target (ListUnenrolledComputeServersTarget):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeUnenrolledServers | Error]
    """

    kwargs = _get_kwargs(
        target=target,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    target: ListUnenrolledComputeServersTarget,
) -> ComputeUnenrolledServers | Error | None:
    """Machines at a provider, enrolled or not.

     Every machine on a range's provider account, with whether the platform already holds a row for it
    and which organisation owns it.

    ⛔⛔ **Staff-only, and structurally so — this reads the WHOLE reseller account.** It is the one call
    that deliberately does what the customer-facing listing forbids: the provider's list is every
    customer's machines. That is correct here, because an operator is asking "what do we own that the
    platform does not know about?", and it never reaches a tenant-scoped surface.

    ⭐ It exists because the answer was **everything**. A machine bought outside the cart — at the
    provider's own panel, or inherited with an account — has no row here, and every customer-facing
    compute route is addressed by our identifier. With no rows, a whole product line is built, routed,
    tested and unreachable. Requires `abuse.manage`.

    Args:
        target (ListUnenrolledComputeServersTarget):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeUnenrolledServers | Error
    """

    return sync_detailed(
        client=client,
        target=target,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    target: ListUnenrolledComputeServersTarget,
) -> Response[ComputeUnenrolledServers | Error]:
    """Machines at a provider, enrolled or not.

     Every machine on a range's provider account, with whether the platform already holds a row for it
    and which organisation owns it.

    ⛔⛔ **Staff-only, and structurally so — this reads the WHOLE reseller account.** It is the one call
    that deliberately does what the customer-facing listing forbids: the provider's list is every
    customer's machines. That is correct here, because an operator is asking "what do we own that the
    platform does not know about?", and it never reaches a tenant-scoped surface.

    ⭐ It exists because the answer was **everything**. A machine bought outside the cart — at the
    provider's own panel, or inherited with an account — has no row here, and every customer-facing
    compute route is addressed by our identifier. With no rows, a whole product line is built, routed,
    tested and unreachable. Requires `abuse.manage`.

    Args:
        target (ListUnenrolledComputeServersTarget):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeUnenrolledServers | Error]
    """

    kwargs = _get_kwargs(
        target=target,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    target: ListUnenrolledComputeServersTarget,
) -> ComputeUnenrolledServers | Error | None:
    """Machines at a provider, enrolled or not.

     Every machine on a range's provider account, with whether the platform already holds a row for it
    and which organisation owns it.

    ⛔⛔ **Staff-only, and structurally so — this reads the WHOLE reseller account.** It is the one call
    that deliberately does what the customer-facing listing forbids: the provider's list is every
    customer's machines. That is correct here, because an operator is asking "what do we own that the
    platform does not know about?", and it never reaches a tenant-scoped surface.

    ⭐ It exists because the answer was **everything**. A machine bought outside the cart — at the
    provider's own panel, or inherited with an account — has no row here, and every customer-facing
    compute route is addressed by our identifier. With no rows, a whole product line is built, routed,
    tested and unreachable. Requires `abuse.manage`.

    Args:
        target (ListUnenrolledComputeServersTarget):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeUnenrolledServers | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            target=target,
        )
    ).parsed
