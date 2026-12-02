from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.cancel_compute_server_add_on_response_200 import CancelComputeServerAddOnResponse200
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/compute/servers/{server_id}/add-on".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CancelComputeServerAddOnResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = CancelComputeServerAddOnResponse200.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CancelComputeServerAddOnResponse200 | Error]:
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
) -> Response[CancelComputeServerAddOnResponse200 | Error]:
    """Cancel this machine's add-on and release its licence.

     Stops the charge and gives the licence back to the vendor.

    Requires `sites.view` and `billing.payment.manage`, the same pair as buying one. Through a staff-
    arranged delegation, `billing.entitlement.manage` in the delegated account is enough, on the same
    terms as buying (`docs/1104` §7). ⛔ Not `sites.delete`: cancelling destroys no customer data, it
    stops a cost — and putting it behind the wipe key would stop a customer turning off something they
    are paying for. ⛔⛔ And not `billing.entitlement.manage`, which is what it was until 2026-08-17: no
    customer role holds that key, so the customer paying $29 a month for the managed service was the one
    person who could not stop paying it.

    The machine's recurring price falls by the add-on's amount **from the next period**. The period
    already paid for is honoured rather than clawed back.

    ⛔ **The vendor is released before our row is marked**, deliberately. If the vendor call fails we
    keep an active row and go on paying, which is visible and swept for; the other order loses the
    licence from our side while the vendor keeps billing it — an orphan no sweep can find, because the
    row naming the address is gone.

    ⭐ For a pooled licence (LiteSpeed) the seat goes to `releasing`, not `free`: the serial is IP-bound
    and the release is manual in the vendor's own portal, so returning it to stock would hand the next
    customer a serial still locked to somebody else.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CancelComputeServerAddOnResponse200 | Error]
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
) -> CancelComputeServerAddOnResponse200 | Error | None:
    """Cancel this machine's add-on and release its licence.

     Stops the charge and gives the licence back to the vendor.

    Requires `sites.view` and `billing.payment.manage`, the same pair as buying one. Through a staff-
    arranged delegation, `billing.entitlement.manage` in the delegated account is enough, on the same
    terms as buying (`docs/1104` §7). ⛔ Not `sites.delete`: cancelling destroys no customer data, it
    stops a cost — and putting it behind the wipe key would stop a customer turning off something they
    are paying for. ⛔⛔ And not `billing.entitlement.manage`, which is what it was until 2026-08-17: no
    customer role holds that key, so the customer paying $29 a month for the managed service was the one
    person who could not stop paying it.

    The machine's recurring price falls by the add-on's amount **from the next period**. The period
    already paid for is honoured rather than clawed back.

    ⛔ **The vendor is released before our row is marked**, deliberately. If the vendor call fails we
    keep an active row and go on paying, which is visible and swept for; the other order loses the
    licence from our side while the vendor keeps billing it — an orphan no sweep can find, because the
    row naming the address is gone.

    ⭐ For a pooled licence (LiteSpeed) the seat goes to `releasing`, not `free`: the serial is IP-bound
    and the release is manual in the vendor's own portal, so returning it to stock would hand the next
    customer a serial still locked to somebody else.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CancelComputeServerAddOnResponse200 | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[CancelComputeServerAddOnResponse200 | Error]:
    """Cancel this machine's add-on and release its licence.

     Stops the charge and gives the licence back to the vendor.

    Requires `sites.view` and `billing.payment.manage`, the same pair as buying one. Through a staff-
    arranged delegation, `billing.entitlement.manage` in the delegated account is enough, on the same
    terms as buying (`docs/1104` §7). ⛔ Not `sites.delete`: cancelling destroys no customer data, it
    stops a cost — and putting it behind the wipe key would stop a customer turning off something they
    are paying for. ⛔⛔ And not `billing.entitlement.manage`, which is what it was until 2026-08-17: no
    customer role holds that key, so the customer paying $29 a month for the managed service was the one
    person who could not stop paying it.

    The machine's recurring price falls by the add-on's amount **from the next period**. The period
    already paid for is honoured rather than clawed back.

    ⛔ **The vendor is released before our row is marked**, deliberately. If the vendor call fails we
    keep an active row and go on paying, which is visible and swept for; the other order loses the
    licence from our side while the vendor keeps billing it — an orphan no sweep can find, because the
    row naming the address is gone.

    ⭐ For a pooled licence (LiteSpeed) the seat goes to `releasing`, not `free`: the serial is IP-bound
    and the release is manual in the vendor's own portal, so returning it to stock would hand the next
    customer a serial still locked to somebody else.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CancelComputeServerAddOnResponse200 | Error]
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
) -> CancelComputeServerAddOnResponse200 | Error | None:
    """Cancel this machine's add-on and release its licence.

     Stops the charge and gives the licence back to the vendor.

    Requires `sites.view` and `billing.payment.manage`, the same pair as buying one. Through a staff-
    arranged delegation, `billing.entitlement.manage` in the delegated account is enough, on the same
    terms as buying (`docs/1104` §7). ⛔ Not `sites.delete`: cancelling destroys no customer data, it
    stops a cost — and putting it behind the wipe key would stop a customer turning off something they
    are paying for. ⛔⛔ And not `billing.entitlement.manage`, which is what it was until 2026-08-17: no
    customer role holds that key, so the customer paying $29 a month for the managed service was the one
    person who could not stop paying it.

    The machine's recurring price falls by the add-on's amount **from the next period**. The period
    already paid for is honoured rather than clawed back.

    ⛔ **The vendor is released before our row is marked**, deliberately. If the vendor call fails we
    keep an active row and go on paying, which is visible and swept for; the other order loses the
    licence from our side while the vendor keeps billing it — an orphan no sweep can find, because the
    row naming the address is gone.

    ⭐ For a pooled licence (LiteSpeed) the seat goes to `releasing`, not `free`: the serial is IP-bound
    and the release is manual in the vendor's own portal, so returning it to stock would hand the next
    customer a serial still locked to somebody else.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CancelComputeServerAddOnResponse200 | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
        )
    ).parsed
