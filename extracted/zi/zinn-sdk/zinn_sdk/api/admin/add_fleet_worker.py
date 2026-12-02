from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.fleet_host_provision import FleetHostProvision
from ...models.fleet_host_provision_create import FleetHostProvisionCreate
from ...types import Response


def _get_kwargs(
    *,
    body: FleetHostProvisionCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/fleet/workers",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | FleetHostProvision | None:
    if response.status_code == 202:
        response_202 = FleetHostProvision.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | FleetHostProvision]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: FleetHostProvisionCreate,
) -> Response[Error | FleetHostProvision]:
    """Add a server to the fleet (staff, audit-logged).

     Declares a NEW worker host and starts the durable add-server workflow: it claims a licence seat,
    writes the `Worker` row, mints the box's enrolment token **straight into Vault** (`secret/worker-
    host/<hostname>` — no human ever sees it), then waits for the box's own agent to enrol and
    heartbeat. If the box never phones home, the whole thing is **rolled back** rather than left
    advertising capacity it cannot serve. Requires staff + `fleet.manage`.

    Returns **202**, not 201: the request row exists immediately, the box does not. Poll `GET
    /v1/admin/fleet/host-provisions` for the outcome.

    `409` if a worker or an in-flight request already claims the hostname; `503` if the workflow service
    is unreachable — in which case nothing was declared and no licence seat was consumed.

    Args:
        body (FleetHostProvisionCreate): Declare a NEW worker host. ⛔ `pool` and `capacity` are
            required and have no defaults: `Worker.serves_pool` matches EXACTLY, so a box with the
            wrong (or a blank) pool costs money monthly and can never receive a customer, and a box at
            capacity 0 is invisible to placement while looking healthy on every tile.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FleetHostProvision]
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
    body: FleetHostProvisionCreate,
) -> Error | FleetHostProvision | None:
    """Add a server to the fleet (staff, audit-logged).

     Declares a NEW worker host and starts the durable add-server workflow: it claims a licence seat,
    writes the `Worker` row, mints the box's enrolment token **straight into Vault** (`secret/worker-
    host/<hostname>` — no human ever sees it), then waits for the box's own agent to enrol and
    heartbeat. If the box never phones home, the whole thing is **rolled back** rather than left
    advertising capacity it cannot serve. Requires staff + `fleet.manage`.

    Returns **202**, not 201: the request row exists immediately, the box does not. Poll `GET
    /v1/admin/fleet/host-provisions` for the outcome.

    `409` if a worker or an in-flight request already claims the hostname; `503` if the workflow service
    is unreachable — in which case nothing was declared and no licence seat was consumed.

    Args:
        body (FleetHostProvisionCreate): Declare a NEW worker host. ⛔ `pool` and `capacity` are
            required and have no defaults: `Worker.serves_pool` matches EXACTLY, so a box with the
            wrong (or a blank) pool costs money monthly and can never receive a customer, and a box at
            capacity 0 is invisible to placement while looking healthy on every tile.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FleetHostProvision
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: FleetHostProvisionCreate,
) -> Response[Error | FleetHostProvision]:
    """Add a server to the fleet (staff, audit-logged).

     Declares a NEW worker host and starts the durable add-server workflow: it claims a licence seat,
    writes the `Worker` row, mints the box's enrolment token **straight into Vault** (`secret/worker-
    host/<hostname>` — no human ever sees it), then waits for the box's own agent to enrol and
    heartbeat. If the box never phones home, the whole thing is **rolled back** rather than left
    advertising capacity it cannot serve. Requires staff + `fleet.manage`.

    Returns **202**, not 201: the request row exists immediately, the box does not. Poll `GET
    /v1/admin/fleet/host-provisions` for the outcome.

    `409` if a worker or an in-flight request already claims the hostname; `503` if the workflow service
    is unreachable — in which case nothing was declared and no licence seat was consumed.

    Args:
        body (FleetHostProvisionCreate): Declare a NEW worker host. ⛔ `pool` and `capacity` are
            required and have no defaults: `Worker.serves_pool` matches EXACTLY, so a box with the
            wrong (or a blank) pool costs money monthly and can never receive a customer, and a box at
            capacity 0 is invisible to placement while looking healthy on every tile.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FleetHostProvision]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: FleetHostProvisionCreate,
) -> Error | FleetHostProvision | None:
    """Add a server to the fleet (staff, audit-logged).

     Declares a NEW worker host and starts the durable add-server workflow: it claims a licence seat,
    writes the `Worker` row, mints the box's enrolment token **straight into Vault** (`secret/worker-
    host/<hostname>` — no human ever sees it), then waits for the box's own agent to enrol and
    heartbeat. If the box never phones home, the whole thing is **rolled back** rather than left
    advertising capacity it cannot serve. Requires staff + `fleet.manage`.

    Returns **202**, not 201: the request row exists immediately, the box does not. Poll `GET
    /v1/admin/fleet/host-provisions` for the outcome.

    `409` if a worker or an in-flight request already claims the hostname; `503` if the workflow service
    is unreachable — in which case nothing was declared and no licence seat was consumed.

    Args:
        body (FleetHostProvisionCreate): Declare a NEW worker host. ⛔ `pool` and `capacity` are
            required and have no defaults: `Worker.serves_pool` matches EXACTLY, so a box with the
            wrong (or a blank) pool costs money monthly and can never receive a customer, and a box at
            capacity 0 is invisible to placement while looking healthy on every tile.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FleetHostProvision
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
