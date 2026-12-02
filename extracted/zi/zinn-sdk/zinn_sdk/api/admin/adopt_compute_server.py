from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_compute_server_envelope import AdminComputeServerEnvelope
from ...models.compute_adopt_server_request import ComputeAdoptServerRequest
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: ComputeAdoptServerRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/compute/adopt",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminComputeServerEnvelope | Error | None:
    if response.status_code == 201:
        response_201 = AdminComputeServerEnvelope.from_dict(response.json())

        return response_201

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
) -> Response[AdminComputeServerEnvelope | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ComputeAdoptServerRequest,
) -> Response[AdminComputeServerEnvelope | Error]:
    """Take an existing provider machine into an organisation.

     Creates the platform's row for a machine that already exists and is already running, so the customer
    can operate it from their own panel instead of the provider's.

    ⛔⛔ **`abuse.manage`, the same key as approving an organisation to run machines**, and deliberately
    not a read key. Adopting places a real, running, billable machine into a tenant: from that moment
    its owner can power it off, resize it, rebuild it and delete every website on it. Choosing which
    customer that is, is the trust decision here.

    ⛔ Refused when the platform already holds the machine in **any** organisation — checked across
    tenants, because a per-organisation check would let one physical machine be adopted twice and each
    customer would then be operating the other's server. Also refused when the provider has no machine
    with that id, which would otherwise create a row whose every control returns `404`.

    The row is created `active`, not `pending`: the machine is already built, and a pending row renders
    as "we are still making this" and refuses every control.

    Args:
        body (ComputeAdoptServerRequest): Take an existing provider machine into an organisation.

            ⛔⛔ **Refused when the platform already holds that machine, in ANY organisation.** The
            check is across tenants rather than within one: a per-organisation check would let the
            same physical machine be adopted twice, and every control on both screens would then
            operate the other customer's server.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminComputeServerEnvelope | Error]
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
    body: ComputeAdoptServerRequest,
) -> AdminComputeServerEnvelope | Error | None:
    """Take an existing provider machine into an organisation.

     Creates the platform's row for a machine that already exists and is already running, so the customer
    can operate it from their own panel instead of the provider's.

    ⛔⛔ **`abuse.manage`, the same key as approving an organisation to run machines**, and deliberately
    not a read key. Adopting places a real, running, billable machine into a tenant: from that moment
    its owner can power it off, resize it, rebuild it and delete every website on it. Choosing which
    customer that is, is the trust decision here.

    ⛔ Refused when the platform already holds the machine in **any** organisation — checked across
    tenants, because a per-organisation check would let one physical machine be adopted twice and each
    customer would then be operating the other's server. Also refused when the provider has no machine
    with that id, which would otherwise create a row whose every control returns `404`.

    The row is created `active`, not `pending`: the machine is already built, and a pending row renders
    as "we are still making this" and refuses every control.

    Args:
        body (ComputeAdoptServerRequest): Take an existing provider machine into an organisation.

            ⛔⛔ **Refused when the platform already holds that machine, in ANY organisation.** The
            check is across tenants rather than within one: a per-organisation check would let the
            same physical machine be adopted twice, and every control on both screens would then
            operate the other customer's server.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminComputeServerEnvelope | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ComputeAdoptServerRequest,
) -> Response[AdminComputeServerEnvelope | Error]:
    """Take an existing provider machine into an organisation.

     Creates the platform's row for a machine that already exists and is already running, so the customer
    can operate it from their own panel instead of the provider's.

    ⛔⛔ **`abuse.manage`, the same key as approving an organisation to run machines**, and deliberately
    not a read key. Adopting places a real, running, billable machine into a tenant: from that moment
    its owner can power it off, resize it, rebuild it and delete every website on it. Choosing which
    customer that is, is the trust decision here.

    ⛔ Refused when the platform already holds the machine in **any** organisation — checked across
    tenants, because a per-organisation check would let one physical machine be adopted twice and each
    customer would then be operating the other's server. Also refused when the provider has no machine
    with that id, which would otherwise create a row whose every control returns `404`.

    The row is created `active`, not `pending`: the machine is already built, and a pending row renders
    as "we are still making this" and refuses every control.

    Args:
        body (ComputeAdoptServerRequest): Take an existing provider machine into an organisation.

            ⛔⛔ **Refused when the platform already holds that machine, in ANY organisation.** The
            check is across tenants rather than within one: a per-organisation check would let the
            same physical machine be adopted twice, and every control on both screens would then
            operate the other customer's server.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminComputeServerEnvelope | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ComputeAdoptServerRequest,
) -> AdminComputeServerEnvelope | Error | None:
    """Take an existing provider machine into an organisation.

     Creates the platform's row for a machine that already exists and is already running, so the customer
    can operate it from their own panel instead of the provider's.

    ⛔⛔ **`abuse.manage`, the same key as approving an organisation to run machines**, and deliberately
    not a read key. Adopting places a real, running, billable machine into a tenant: from that moment
    its owner can power it off, resize it, rebuild it and delete every website on it. Choosing which
    customer that is, is the trust decision here.

    ⛔ Refused when the platform already holds the machine in **any** organisation — checked across
    tenants, because a per-organisation check would let one physical machine be adopted twice and each
    customer would then be operating the other's server. Also refused when the provider has no machine
    with that id, which would otherwise create a row whose every control returns `404`.

    The row is created `active`, not `pending`: the machine is already built, and a pending row renders
    as "we are still making this" and refuses every control.

    Args:
        body (ComputeAdoptServerRequest): Take an existing provider machine into an organisation.

            ⛔⛔ **Refused when the platform already holds that machine, in ANY organisation.** The
            check is across tenants rather than within one: a per-organisation check would let the
            same physical machine be adopted twice, and every control on both screens would then
            operate the other customer's server.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminComputeServerEnvelope | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
