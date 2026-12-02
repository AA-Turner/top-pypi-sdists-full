from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_renew_request import ComputeRenewRequest
from ...models.compute_server import ComputeServer
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    *,
    body: ComputeRenewRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/{server_id}/renew".format(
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

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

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
    body: ComputeRenewRequest,
) -> Response[ComputeServer | Error]:
    """Extend a server's term (refused until paid through checkout).

     ⛔ **Refused with `409` (`refusal.compute.renewViaCheckout`) and changes nothing.** This used to buy
    more months at the provider and grow `term_months` with no order, payment, invoice or tax, and the
    rebill then found the period already covered and never charged for it (RENEWCHARGE-r1, 2026-11-21).
    A customer renews through checkout instead: `/billing/renew/{subscriptionId}` in the dashboard,
    which takes the one unpaid renewal order (`POST /v1/subscriptions/{subscriptionId}/renew-now`) to
    payment; nothing is bought at a provider before that payment settles.

    `404` for a server that is not the caller's; `422` for a term outside 1…36 months, a pay-by-the-hour
    machine, or a machine that is not `active`; `409` otherwise. Requires `sites.view` **and**
    `billing.payment.manage`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeRenewRequest): How much longer to buy.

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
    body: ComputeRenewRequest,
) -> ComputeServer | Error | None:
    """Extend a server's term (refused until paid through checkout).

     ⛔ **Refused with `409` (`refusal.compute.renewViaCheckout`) and changes nothing.** This used to buy
    more months at the provider and grow `term_months` with no order, payment, invoice or tax, and the
    rebill then found the period already covered and never charged for it (RENEWCHARGE-r1, 2026-11-21).
    A customer renews through checkout instead: `/billing/renew/{subscriptionId}` in the dashboard,
    which takes the one unpaid renewal order (`POST /v1/subscriptions/{subscriptionId}/renew-now`) to
    payment; nothing is bought at a provider before that payment settles.

    `404` for a server that is not the caller's; `422` for a term outside 1…36 months, a pay-by-the-hour
    machine, or a machine that is not `active`; `409` otherwise. Requires `sites.view` **and**
    `billing.payment.manage`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeRenewRequest): How much longer to buy.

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
    body: ComputeRenewRequest,
) -> Response[ComputeServer | Error]:
    """Extend a server's term (refused until paid through checkout).

     ⛔ **Refused with `409` (`refusal.compute.renewViaCheckout`) and changes nothing.** This used to buy
    more months at the provider and grow `term_months` with no order, payment, invoice or tax, and the
    rebill then found the period already covered and never charged for it (RENEWCHARGE-r1, 2026-11-21).
    A customer renews through checkout instead: `/billing/renew/{subscriptionId}` in the dashboard,
    which takes the one unpaid renewal order (`POST /v1/subscriptions/{subscriptionId}/renew-now`) to
    payment; nothing is bought at a provider before that payment settles.

    `404` for a server that is not the caller's; `422` for a term outside 1…36 months, a pay-by-the-hour
    machine, or a machine that is not `active`; `409` otherwise. Requires `sites.view` **and**
    `billing.payment.manage`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeRenewRequest): How much longer to buy.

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
    body: ComputeRenewRequest,
) -> ComputeServer | Error | None:
    """Extend a server's term (refused until paid through checkout).

     ⛔ **Refused with `409` (`refusal.compute.renewViaCheckout`) and changes nothing.** This used to buy
    more months at the provider and grow `term_months` with no order, payment, invoice or tax, and the
    rebill then found the period already covered and never charged for it (RENEWCHARGE-r1, 2026-11-21).
    A customer renews through checkout instead: `/billing/renew/{subscriptionId}` in the dashboard,
    which takes the one unpaid renewal order (`POST /v1/subscriptions/{subscriptionId}/renew-now`) to
    payment; nothing is bought at a provider before that payment settles.

    `404` for a server that is not the caller's; `422` for a term outside 1…36 months, a pay-by-the-hour
    machine, or a machine that is not `active`; `409` otherwise. Requires `sites.view` **and**
    `billing.payment.manage`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeRenewRequest): How much longer to buy.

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
