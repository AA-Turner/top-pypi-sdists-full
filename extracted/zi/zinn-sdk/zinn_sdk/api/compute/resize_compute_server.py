from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_resize_request import ComputeResizeRequest
from ...models.compute_server import ComputeServer
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    *,
    body: ComputeResizeRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/{server_id}/resize".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ComputeServer | Error | None:
    if response.status_code == 200:
        response_200 = ComputeServer.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = ComputeServer.from_dict(response.json())

        return response_202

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
) -> Response[ComputeServer | Error]:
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
    body: ComputeResizeRequest,
) -> Response[ComputeServer | Error]:
    """Move a server onto another machine size.

     Performs the upgrade and returns the server's new state. ⛔ **This charges immediately at every
    provider we support**, so it is only ever reached from a quote the customer has read
    (`quoteComputeServerResize`). The engine attaches an idempotency key derived from the server and the
    target size, so a retry cannot buy the resize twice.

    ⛔⛔ **A size whose disk is smaller than what the machine is already using is refused with a `422`,
    and that is a data-loss gate rather than a tidiness check.** The provider's endpoint is an *upgrade*
    endpoint and usually refuses a shrink, but "usually" is not a promise to make about a customer's
    files. Before a shrink the engine reads the machine's live disk usage and requires the target to be
    strictly larger. It **fails closed**: if the provider does not answer, or answers `-1` ("did not
    say"), the resize is refused rather than attempted — `-1 < anything` would otherwise read as "plenty
    of room". Growing is never gated, never pays for the extra read, and never fails because usage
    statistics were unavailable. RAM is not gated: running with less memory loses nothing on disk and is
    the customer's call.

    `404` for a server that is not the caller's; `422` for a size the provider does not offer, a machine
    that is not `active` — an order still running would have two writers, and a failed or released one
    has nothing to write to — or a shrink below the disk in use; `422`
    `refusal.compute.accountHoldResize` when the account is on hold (§2.46, checked before anything
    moves; staff organisations are exempt), or `refusal.compute.accountHoldResizeUnpaid` when paying
    lifts the hold (its `refusal.action` opens Billing; the plain key's opens Support). A TERM machine's
    resize that neither Zinn® credit nor a stored method can pay answers `422` `PAYMENT_METHOD_REQUIRED`
    with `error.payment` (the change's order) BEFORE the machine stops: pay that order in the pay step,
    then repeat the same request, which replays the paid order and charges nothing further (P1-089). The
    MCP `compute_server_resize` tool runs this same path and returns the order's pay link. Requires
    `sites.view` **and** `billing.payment.manage` — ⛔ **not** `sites.create`, which is what this was
    until #1682.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeResizeRequest): The machine size to move to. Send `plan_code` on an own-
            account range (W43-48): several plans are built on one machine type there, so a type alone
            is refused when it is ambiguous. At least one of the two is required.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServer | Error]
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
    body: ComputeResizeRequest,
) -> ComputeServer | Error | None:
    """Move a server onto another machine size.

     Performs the upgrade and returns the server's new state. ⛔ **This charges immediately at every
    provider we support**, so it is only ever reached from a quote the customer has read
    (`quoteComputeServerResize`). The engine attaches an idempotency key derived from the server and the
    target size, so a retry cannot buy the resize twice.

    ⛔⛔ **A size whose disk is smaller than what the machine is already using is refused with a `422`,
    and that is a data-loss gate rather than a tidiness check.** The provider's endpoint is an *upgrade*
    endpoint and usually refuses a shrink, but "usually" is not a promise to make about a customer's
    files. Before a shrink the engine reads the machine's live disk usage and requires the target to be
    strictly larger. It **fails closed**: if the provider does not answer, or answers `-1` ("did not
    say"), the resize is refused rather than attempted — `-1 < anything` would otherwise read as "plenty
    of room". Growing is never gated, never pays for the extra read, and never fails because usage
    statistics were unavailable. RAM is not gated: running with less memory loses nothing on disk and is
    the customer's call.

    `404` for a server that is not the caller's; `422` for a size the provider does not offer, a machine
    that is not `active` — an order still running would have two writers, and a failed or released one
    has nothing to write to — or a shrink below the disk in use; `422`
    `refusal.compute.accountHoldResize` when the account is on hold (§2.46, checked before anything
    moves; staff organisations are exempt), or `refusal.compute.accountHoldResizeUnpaid` when paying
    lifts the hold (its `refusal.action` opens Billing; the plain key's opens Support). A TERM machine's
    resize that neither Zinn® credit nor a stored method can pay answers `422` `PAYMENT_METHOD_REQUIRED`
    with `error.payment` (the change's order) BEFORE the machine stops: pay that order in the pay step,
    then repeat the same request, which replays the paid order and charges nothing further (P1-089). The
    MCP `compute_server_resize` tool runs this same path and returns the order's pay link. Requires
    `sites.view` **and** `billing.payment.manage` — ⛔ **not** `sites.create`, which is what this was
    until #1682.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeResizeRequest): The machine size to move to. Send `plan_code` on an own-
            account range (W43-48): several plans are built on one machine type there, so a type alone
            is refused when it is ambiguous. At least one of the two is required.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServer | Error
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
    body: ComputeResizeRequest,
) -> Response[ComputeServer | Error]:
    """Move a server onto another machine size.

     Performs the upgrade and returns the server's new state. ⛔ **This charges immediately at every
    provider we support**, so it is only ever reached from a quote the customer has read
    (`quoteComputeServerResize`). The engine attaches an idempotency key derived from the server and the
    target size, so a retry cannot buy the resize twice.

    ⛔⛔ **A size whose disk is smaller than what the machine is already using is refused with a `422`,
    and that is a data-loss gate rather than a tidiness check.** The provider's endpoint is an *upgrade*
    endpoint and usually refuses a shrink, but "usually" is not a promise to make about a customer's
    files. Before a shrink the engine reads the machine's live disk usage and requires the target to be
    strictly larger. It **fails closed**: if the provider does not answer, or answers `-1` ("did not
    say"), the resize is refused rather than attempted — `-1 < anything` would otherwise read as "plenty
    of room". Growing is never gated, never pays for the extra read, and never fails because usage
    statistics were unavailable. RAM is not gated: running with less memory loses nothing on disk and is
    the customer's call.

    `404` for a server that is not the caller's; `422` for a size the provider does not offer, a machine
    that is not `active` — an order still running would have two writers, and a failed or released one
    has nothing to write to — or a shrink below the disk in use; `422`
    `refusal.compute.accountHoldResize` when the account is on hold (§2.46, checked before anything
    moves; staff organisations are exempt), or `refusal.compute.accountHoldResizeUnpaid` when paying
    lifts the hold (its `refusal.action` opens Billing; the plain key's opens Support). A TERM machine's
    resize that neither Zinn® credit nor a stored method can pay answers `422` `PAYMENT_METHOD_REQUIRED`
    with `error.payment` (the change's order) BEFORE the machine stops: pay that order in the pay step,
    then repeat the same request, which replays the paid order and charges nothing further (P1-089). The
    MCP `compute_server_resize` tool runs this same path and returns the order's pay link. Requires
    `sites.view` **and** `billing.payment.manage` — ⛔ **not** `sites.create`, which is what this was
    until #1682.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeResizeRequest): The machine size to move to. Send `plan_code` on an own-
            account range (W43-48): several plans are built on one machine type there, so a type alone
            is refused when it is ambiguous. At least one of the two is required.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServer | Error]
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
    body: ComputeResizeRequest,
) -> ComputeServer | Error | None:
    """Move a server onto another machine size.

     Performs the upgrade and returns the server's new state. ⛔ **This charges immediately at every
    provider we support**, so it is only ever reached from a quote the customer has read
    (`quoteComputeServerResize`). The engine attaches an idempotency key derived from the server and the
    target size, so a retry cannot buy the resize twice.

    ⛔⛔ **A size whose disk is smaller than what the machine is already using is refused with a `422`,
    and that is a data-loss gate rather than a tidiness check.** The provider's endpoint is an *upgrade*
    endpoint and usually refuses a shrink, but "usually" is not a promise to make about a customer's
    files. Before a shrink the engine reads the machine's live disk usage and requires the target to be
    strictly larger. It **fails closed**: if the provider does not answer, or answers `-1` ("did not
    say"), the resize is refused rather than attempted — `-1 < anything` would otherwise read as "plenty
    of room". Growing is never gated, never pays for the extra read, and never fails because usage
    statistics were unavailable. RAM is not gated: running with less memory loses nothing on disk and is
    the customer's call.

    `404` for a server that is not the caller's; `422` for a size the provider does not offer, a machine
    that is not `active` — an order still running would have two writers, and a failed or released one
    has nothing to write to — or a shrink below the disk in use; `422`
    `refusal.compute.accountHoldResize` when the account is on hold (§2.46, checked before anything
    moves; staff organisations are exempt), or `refusal.compute.accountHoldResizeUnpaid` when paying
    lifts the hold (its `refusal.action` opens Billing; the plain key's opens Support). A TERM machine's
    resize that neither Zinn® credit nor a stored method can pay answers `422` `PAYMENT_METHOD_REQUIRED`
    with `error.payment` (the change's order) BEFORE the machine stops: pay that order in the pay step,
    then repeat the same request, which replays the paid order and charges nothing further (P1-089). The
    MCP `compute_server_resize` tool runs this same path and returns the order's pay link. Requires
    `sites.view` **and** `billing.payment.manage` — ⛔ **not** `sites.create`, which is what this was
    until #1682.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeResizeRequest): The machine size to move to. Send `plan_code` on an own-
            account range (W43-48): several plans are built on one machine type there, so a type alone
            is refused when it is ambiguous. At least one of the two is required.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServer | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
        )
    ).parsed
