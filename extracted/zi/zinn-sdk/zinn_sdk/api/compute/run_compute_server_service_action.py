from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_service_action_request import ComputeServiceActionRequest
from ...models.compute_service_action_result import ComputeServiceActionResult
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    *,
    body: ComputeServiceActionRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/{server_id}/services/action".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeServiceActionResult | Error | None:
    if response.status_code == 200:
        response_200 = ComputeServiceActionResult.from_dict(response.json())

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
) -> Response[ComputeServiceActionResult | Error]:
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
    body: ComputeServiceActionRequest,
) -> Response[ComputeServiceActionResult | Error]:
    """Start, stop or restart one service inside a server.

     Acts on a single service unit inside the machine - Apache, MariaDB, ProFTPD - while the machine
    itself stays up. This is the difference between a customer whose site is down fixing it themselves
    in ten seconds and a customer opening a ticket.

    ⛔ **Not the same blast radius as `setComputeServerPower`.** That one moves the whole machine; this
    moves one unit inside a machine that keeps running. Stopping a web server or a database still takes
    every website on that box off the air, so the operation is audit-logged with the real actor.

    ⛔ **`unit` must be a service the machine is currently running.** The engine checks the name against
    the machine's own live service list before sending anything, so an arbitrary systemd unit -
    `sshd.service`, a firewall, the enrolment agent - is refused with a `422` that names what is
    available instead. The list this endpoint's sibling `listComputeServerServices` returns is exactly
    the set that may be named here.

    The response carries the provider's own confirmation sentence, which is worth showing to the
    customer verbatim. `404` for a server that is not the caller's; `422` for a machine that is not
    `active`, a unit it does not run, or a verb outside start/stop/restart. Requires `sites.view`
    **and** `sites.restart`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServiceActionRequest): What to do to one service inside the machine.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServiceActionResult | Error]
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
    body: ComputeServiceActionRequest,
) -> ComputeServiceActionResult | Error | None:
    """Start, stop or restart one service inside a server.

     Acts on a single service unit inside the machine - Apache, MariaDB, ProFTPD - while the machine
    itself stays up. This is the difference between a customer whose site is down fixing it themselves
    in ten seconds and a customer opening a ticket.

    ⛔ **Not the same blast radius as `setComputeServerPower`.** That one moves the whole machine; this
    moves one unit inside a machine that keeps running. Stopping a web server or a database still takes
    every website on that box off the air, so the operation is audit-logged with the real actor.

    ⛔ **`unit` must be a service the machine is currently running.** The engine checks the name against
    the machine's own live service list before sending anything, so an arbitrary systemd unit -
    `sshd.service`, a firewall, the enrolment agent - is refused with a `422` that names what is
    available instead. The list this endpoint's sibling `listComputeServerServices` returns is exactly
    the set that may be named here.

    The response carries the provider's own confirmation sentence, which is worth showing to the
    customer verbatim. `404` for a server that is not the caller's; `422` for a machine that is not
    `active`, a unit it does not run, or a verb outside start/stop/restart. Requires `sites.view`
    **and** `sites.restart`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServiceActionRequest): What to do to one service inside the machine.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServiceActionResult | Error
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
    body: ComputeServiceActionRequest,
) -> Response[ComputeServiceActionResult | Error]:
    """Start, stop or restart one service inside a server.

     Acts on a single service unit inside the machine - Apache, MariaDB, ProFTPD - while the machine
    itself stays up. This is the difference between a customer whose site is down fixing it themselves
    in ten seconds and a customer opening a ticket.

    ⛔ **Not the same blast radius as `setComputeServerPower`.** That one moves the whole machine; this
    moves one unit inside a machine that keeps running. Stopping a web server or a database still takes
    every website on that box off the air, so the operation is audit-logged with the real actor.

    ⛔ **`unit` must be a service the machine is currently running.** The engine checks the name against
    the machine's own live service list before sending anything, so an arbitrary systemd unit -
    `sshd.service`, a firewall, the enrolment agent - is refused with a `422` that names what is
    available instead. The list this endpoint's sibling `listComputeServerServices` returns is exactly
    the set that may be named here.

    The response carries the provider's own confirmation sentence, which is worth showing to the
    customer verbatim. `404` for a server that is not the caller's; `422` for a machine that is not
    `active`, a unit it does not run, or a verb outside start/stop/restart. Requires `sites.view`
    **and** `sites.restart`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServiceActionRequest): What to do to one service inside the machine.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServiceActionResult | Error]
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
    body: ComputeServiceActionRequest,
) -> ComputeServiceActionResult | Error | None:
    """Start, stop or restart one service inside a server.

     Acts on a single service unit inside the machine - Apache, MariaDB, ProFTPD - while the machine
    itself stays up. This is the difference between a customer whose site is down fixing it themselves
    in ten seconds and a customer opening a ticket.

    ⛔ **Not the same blast radius as `setComputeServerPower`.** That one moves the whole machine; this
    moves one unit inside a machine that keeps running. Stopping a web server or a database still takes
    every website on that box off the air, so the operation is audit-logged with the real actor.

    ⛔ **`unit` must be a service the machine is currently running.** The engine checks the name against
    the machine's own live service list before sending anything, so an arbitrary systemd unit -
    `sshd.service`, a firewall, the enrolment agent - is refused with a `422` that names what is
    available instead. The list this endpoint's sibling `listComputeServerServices` returns is exactly
    the set that may be named here.

    The response carries the provider's own confirmation sentence, which is worth showing to the
    customer verbatim. `404` for a server that is not the caller's; `422` for a machine that is not
    `active`, a unit it does not run, or a verb outside start/stop/restart. Requires `sites.view`
    **and** `sites.restart`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServiceActionRequest): What to do to one service inside the machine.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServiceActionResult | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
        )
    ).parsed
