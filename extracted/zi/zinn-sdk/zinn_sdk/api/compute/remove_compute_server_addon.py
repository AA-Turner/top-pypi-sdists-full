from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.remove_compute_server_addon_response_200 import RemoveComputeServerAddonResponse200
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    purchase_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/compute/servers/{server_id}/plan/{purchase_id}".format(
            server_id=quote(str(server_id), safe=""),
            purchase_id=quote(str(purchase_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RemoveComputeServerAddonResponse200 | None:
    if response.status_code == 200:
        response_200 = RemoveComputeServerAddonResponse200.from_dict(response.json())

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
) -> Response[Error | RemoveComputeServerAddonResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    server_id: UUID,
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | RemoveComputeServerAddonResponse200]:
    """Stop paying for one option — where the provider permits it.

     ⛔⛔ **Not a delete at the provider, and the response says so.** this platform charges the option's
    term up front and refund nothing, so this stops the *renewal*: the thing stays attached and the
    customer keeps what they paid for until the contract expires. The purchase comes back as
    `cancelling`, never `ended`, precisely so no screen can claim otherwise.

    ⛔ **`422` on the VPS range, always.** A VPS add-on is a sub-contract of the machine and this
    platform exposes no way to cancel one - not through the reseller API, not through the contract (the
    write is accepted and ignored), and not in their own control panel, where the row carries no action
    at all and is labelled "renews with" the machine. Read `addons_removable` from
    `getComputeServerPlan` and do not offer the control at all rather than inviting a refusal. Requires
    `billing.payment.manage`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        purchase_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RemoveComputeServerAddonResponse200]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        purchase_id=purchase_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | RemoveComputeServerAddonResponse200 | None:
    """Stop paying for one option — where the provider permits it.

     ⛔⛔ **Not a delete at the provider, and the response says so.** this platform charges the option's
    term up front and refund nothing, so this stops the *renewal*: the thing stays attached and the
    customer keeps what they paid for until the contract expires. The purchase comes back as
    `cancelling`, never `ended`, precisely so no screen can claim otherwise.

    ⛔ **`422` on the VPS range, always.** A VPS add-on is a sub-contract of the machine and this
    platform exposes no way to cancel one - not through the reseller API, not through the contract (the
    write is accepted and ignored), and not in their own control panel, where the row carries no action
    at all and is labelled "renews with" the machine. Read `addons_removable` from
    `getComputeServerPlan` and do not offer the control at all rather than inviting a refusal. Requires
    `billing.payment.manage`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        purchase_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RemoveComputeServerAddonResponse200
    """

    return sync_detailed(
        server_id=server_id,
        purchase_id=purchase_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | RemoveComputeServerAddonResponse200]:
    """Stop paying for one option — where the provider permits it.

     ⛔⛔ **Not a delete at the provider, and the response says so.** this platform charges the option's
    term up front and refund nothing, so this stops the *renewal*: the thing stays attached and the
    customer keeps what they paid for until the contract expires. The purchase comes back as
    `cancelling`, never `ended`, precisely so no screen can claim otherwise.

    ⛔ **`422` on the VPS range, always.** A VPS add-on is a sub-contract of the machine and this
    platform exposes no way to cancel one - not through the reseller API, not through the contract (the
    write is accepted and ignored), and not in their own control panel, where the row carries no action
    at all and is labelled "renews with" the machine. Read `addons_removable` from
    `getComputeServerPlan` and do not offer the control at all rather than inviting a refusal. Requires
    `billing.payment.manage`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        purchase_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RemoveComputeServerAddonResponse200]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        purchase_id=purchase_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | RemoveComputeServerAddonResponse200 | None:
    """Stop paying for one option — where the provider permits it.

     ⛔⛔ **Not a delete at the provider, and the response says so.** this platform charges the option's
    term up front and refund nothing, so this stops the *renewal*: the thing stays attached and the
    customer keeps what they paid for until the contract expires. The purchase comes back as
    `cancelling`, never `ended`, precisely so no screen can claim otherwise.

    ⛔ **`422` on the VPS range, always.** A VPS add-on is a sub-contract of the machine and this
    platform exposes no way to cancel one - not through the reseller API, not through the contract (the
    write is accepted and ignored), and not in their own control panel, where the row carries no action
    at all and is labelled "renews with" the machine. Read `addons_removable` from
    `getComputeServerPlan` and do not offer the control at all rather than inviting a refusal. Requires
    `billing.payment.manage`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        purchase_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RemoveComputeServerAddonResponse200
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            purchase_id=purchase_id,
            client=client,
        )
    ).parsed
