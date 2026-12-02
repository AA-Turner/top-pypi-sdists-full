from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server_backups import ComputeServerBackups
from ...models.compute_server_set_backups_request import ComputeServerSetBackupsRequest
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    *,
    body: ComputeServerSetBackupsRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/{server_id}/backups".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeServerBackups | Error | None:
    if response.status_code == 200:
        response_200 = ComputeServerBackups.from_dict(response.json())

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
) -> Response[ComputeServerBackups | Error]:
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
    body: ComputeServerSetBackupsRequest,
) -> Response[ComputeServerBackups | Error]:
    """Turn a server's automatic backups on or off.

     ⛔⛔ **Chargeable one way and destructive the other.** Enabling costs a percentage of the machine's
    price for as long as it runs — a recurring change to what the customer pays. Disabling **deletes the
    restore points that already exist**, at the provider, with no undo anywhere. Both belong behind a
    confirmation that says which one is happening.

    The response is the arrangement **re-read from the provider**, never an echo of the request: an
    asynchronous write followed by an immediate synchronous read has been measured on a real machine
    reporting "saved" over the old value.

    `503` on a range whose provider exposes no verb for this — that is a permanent property of the
    range, not a temporary failure, and a client should render the statement rather than invite a retry.
    Requires `billing.payment.manage`.

    **Billing (s1014 L35, owner ruling 2026-10-23).** On a range we run on our own account, switching on
    adds the price the `GET` shows (the range's `ComputeAddonOffer` row: the provider's cost plus its
    markup, charm-rounded, in the machine's billing currency) to what the machine is billed: its hourly
    rate on a pay-by-the-hour machine, its subscription from the next renewal on a monthly or yearly
    one. Switching off takes exactly that off. `422` `refusal.compute.accountHoldBackupsSnapshots` when
    the account is not in good standing (`…Unpaid`, with an Open Billing action, when paying lifts the
    hold); `503` `refusal.compute.backupsSnapshotsCannotPriced` when no price can be stated. Both change
    nothing and charge nothing.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerSetBackupsRequest): ⛔⛔ **Chargeable in one direction and destructive in
            the other.** Enabling automatic backups costs a percentage of the machine's price for as
            long as it is on; disabling **deletes the existing restore points** at the provider,
            irreversibly. Both belong behind a confirmation that says which.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerBackups | Error]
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
    body: ComputeServerSetBackupsRequest,
) -> ComputeServerBackups | Error | None:
    """Turn a server's automatic backups on or off.

     ⛔⛔ **Chargeable one way and destructive the other.** Enabling costs a percentage of the machine's
    price for as long as it runs — a recurring change to what the customer pays. Disabling **deletes the
    restore points that already exist**, at the provider, with no undo anywhere. Both belong behind a
    confirmation that says which one is happening.

    The response is the arrangement **re-read from the provider**, never an echo of the request: an
    asynchronous write followed by an immediate synchronous read has been measured on a real machine
    reporting "saved" over the old value.

    `503` on a range whose provider exposes no verb for this — that is a permanent property of the
    range, not a temporary failure, and a client should render the statement rather than invite a retry.
    Requires `billing.payment.manage`.

    **Billing (s1014 L35, owner ruling 2026-10-23).** On a range we run on our own account, switching on
    adds the price the `GET` shows (the range's `ComputeAddonOffer` row: the provider's cost plus its
    markup, charm-rounded, in the machine's billing currency) to what the machine is billed: its hourly
    rate on a pay-by-the-hour machine, its subscription from the next renewal on a monthly or yearly
    one. Switching off takes exactly that off. `422` `refusal.compute.accountHoldBackupsSnapshots` when
    the account is not in good standing (`…Unpaid`, with an Open Billing action, when paying lifts the
    hold); `503` `refusal.compute.backupsSnapshotsCannotPriced` when no price can be stated. Both change
    nothing and charge nothing.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerSetBackupsRequest): ⛔⛔ **Chargeable in one direction and destructive in
            the other.** Enabling automatic backups costs a percentage of the machine's price for as
            long as it is on; disabling **deletes the existing restore points** at the provider,
            irreversibly. Both belong behind a confirmation that says which.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerBackups | Error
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
    body: ComputeServerSetBackupsRequest,
) -> Response[ComputeServerBackups | Error]:
    """Turn a server's automatic backups on or off.

     ⛔⛔ **Chargeable one way and destructive the other.** Enabling costs a percentage of the machine's
    price for as long as it runs — a recurring change to what the customer pays. Disabling **deletes the
    restore points that already exist**, at the provider, with no undo anywhere. Both belong behind a
    confirmation that says which one is happening.

    The response is the arrangement **re-read from the provider**, never an echo of the request: an
    asynchronous write followed by an immediate synchronous read has been measured on a real machine
    reporting "saved" over the old value.

    `503` on a range whose provider exposes no verb for this — that is a permanent property of the
    range, not a temporary failure, and a client should render the statement rather than invite a retry.
    Requires `billing.payment.manage`.

    **Billing (s1014 L35, owner ruling 2026-10-23).** On a range we run on our own account, switching on
    adds the price the `GET` shows (the range's `ComputeAddonOffer` row: the provider's cost plus its
    markup, charm-rounded, in the machine's billing currency) to what the machine is billed: its hourly
    rate on a pay-by-the-hour machine, its subscription from the next renewal on a monthly or yearly
    one. Switching off takes exactly that off. `422` `refusal.compute.accountHoldBackupsSnapshots` when
    the account is not in good standing (`…Unpaid`, with an Open Billing action, when paying lifts the
    hold); `503` `refusal.compute.backupsSnapshotsCannotPriced` when no price can be stated. Both change
    nothing and charge nothing.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerSetBackupsRequest): ⛔⛔ **Chargeable in one direction and destructive in
            the other.** Enabling automatic backups costs a percentage of the machine's price for as
            long as it is on; disabling **deletes the existing restore points** at the provider,
            irreversibly. Both belong behind a confirmation that says which.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerBackups | Error]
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
    body: ComputeServerSetBackupsRequest,
) -> ComputeServerBackups | Error | None:
    """Turn a server's automatic backups on or off.

     ⛔⛔ **Chargeable one way and destructive the other.** Enabling costs a percentage of the machine's
    price for as long as it runs — a recurring change to what the customer pays. Disabling **deletes the
    restore points that already exist**, at the provider, with no undo anywhere. Both belong behind a
    confirmation that says which one is happening.

    The response is the arrangement **re-read from the provider**, never an echo of the request: an
    asynchronous write followed by an immediate synchronous read has been measured on a real machine
    reporting "saved" over the old value.

    `503` on a range whose provider exposes no verb for this — that is a permanent property of the
    range, not a temporary failure, and a client should render the statement rather than invite a retry.
    Requires `billing.payment.manage`.

    **Billing (s1014 L35, owner ruling 2026-10-23).** On a range we run on our own account, switching on
    adds the price the `GET` shows (the range's `ComputeAddonOffer` row: the provider's cost plus its
    markup, charm-rounded, in the machine's billing currency) to what the machine is billed: its hourly
    rate on a pay-by-the-hour machine, its subscription from the next renewal on a monthly or yearly
    one. Switching off takes exactly that off. `422` `refusal.compute.accountHoldBackupsSnapshots` when
    the account is not in good standing (`…Unpaid`, with an Open Billing action, when paying lifts the
    hold); `503` `refusal.compute.backupsSnapshotsCannotPriced` when no price can be stated. Both change
    nothing and charge nothing.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerSetBackupsRequest): ⛔⛔ **Chargeable in one direction and destructive in
            the other.** Enabling automatic backups costs a percentage of the machine's price for as
            long as it is on; disabling **deletes the existing restore points** at the provider,
            irreversibly. Both belong behind a confirmation that says which.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerBackups | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
        )
    ).parsed
