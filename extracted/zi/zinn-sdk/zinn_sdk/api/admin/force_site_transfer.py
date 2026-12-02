from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_site_transfer import AdminSiteTransfer
from ...models.error import Error
from ...models.force_site_transfer import ForceSiteTransfer
from ...types import Response


def _get_kwargs(
    transfer_id: UUID,
    *,
    body: ForceSiteTransfer,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/transfers/{transfer_id}/force".format(
            transfer_id=quote(str(transfer_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminSiteTransfer | Error | None:
    if response.status_code == 200:
        response_200 = AdminSiteTransfer.from_dict(response.json())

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
) -> Response[AdminSiteTransfer | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    transfer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ForceSiteTransfer,
) -> Response[AdminSiteTransfer | Error]:
    """Complete a pending site transfer past a refusal.

     The staff override. Consent is two-sided by design and the guard refuses on arrears — both correct,
    and both produce cases support cannot otherwise resolve: a customer who has lost access to the
    sending organization and needs their own site back, a bereavement, a company dissolution, an agency
    that has stopped answering.

    ⛔ **It skips the refusal, never the check.** The guard still runs and its verdict is still recorded
    on the transfer, so a forced handover says exactly what it overrode.

    `reason` is **mandatory** and at least 8 characters. It is written to the transfer row and to the
    audit log — two records with two readers: the row answers *"why does this site belong to them?"*,
    the audit entry answers *"who did this?"*.

    `422` when the transfer is not pending, or when the move itself could not complete — in which case
    nothing was moved and the reason is recorded against the transfer. Requires staff membership and
    `sites.transfer`.

    Args:
        transfer_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ForceSiteTransfer):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminSiteTransfer | Error]
    """

    kwargs = _get_kwargs(
        transfer_id=transfer_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    transfer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ForceSiteTransfer,
) -> AdminSiteTransfer | Error | None:
    """Complete a pending site transfer past a refusal.

     The staff override. Consent is two-sided by design and the guard refuses on arrears — both correct,
    and both produce cases support cannot otherwise resolve: a customer who has lost access to the
    sending organization and needs their own site back, a bereavement, a company dissolution, an agency
    that has stopped answering.

    ⛔ **It skips the refusal, never the check.** The guard still runs and its verdict is still recorded
    on the transfer, so a forced handover says exactly what it overrode.

    `reason` is **mandatory** and at least 8 characters. It is written to the transfer row and to the
    audit log — two records with two readers: the row answers *"why does this site belong to them?"*,
    the audit entry answers *"who did this?"*.

    `422` when the transfer is not pending, or when the move itself could not complete — in which case
    nothing was moved and the reason is recorded against the transfer. Requires staff membership and
    `sites.transfer`.

    Args:
        transfer_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ForceSiteTransfer):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminSiteTransfer | Error
    """

    return sync_detailed(
        transfer_id=transfer_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    transfer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ForceSiteTransfer,
) -> Response[AdminSiteTransfer | Error]:
    """Complete a pending site transfer past a refusal.

     The staff override. Consent is two-sided by design and the guard refuses on arrears — both correct,
    and both produce cases support cannot otherwise resolve: a customer who has lost access to the
    sending organization and needs their own site back, a bereavement, a company dissolution, an agency
    that has stopped answering.

    ⛔ **It skips the refusal, never the check.** The guard still runs and its verdict is still recorded
    on the transfer, so a forced handover says exactly what it overrode.

    `reason` is **mandatory** and at least 8 characters. It is written to the transfer row and to the
    audit log — two records with two readers: the row answers *"why does this site belong to them?"*,
    the audit entry answers *"who did this?"*.

    `422` when the transfer is not pending, or when the move itself could not complete — in which case
    nothing was moved and the reason is recorded against the transfer. Requires staff membership and
    `sites.transfer`.

    Args:
        transfer_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ForceSiteTransfer):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminSiteTransfer | Error]
    """

    kwargs = _get_kwargs(
        transfer_id=transfer_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    transfer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ForceSiteTransfer,
) -> AdminSiteTransfer | Error | None:
    """Complete a pending site transfer past a refusal.

     The staff override. Consent is two-sided by design and the guard refuses on arrears — both correct,
    and both produce cases support cannot otherwise resolve: a customer who has lost access to the
    sending organization and needs their own site back, a bereavement, a company dissolution, an agency
    that has stopped answering.

    ⛔ **It skips the refusal, never the check.** The guard still runs and its verdict is still recorded
    on the transfer, so a forced handover says exactly what it overrode.

    `reason` is **mandatory** and at least 8 characters. It is written to the transfer row and to the
    audit log — two records with two readers: the row answers *"why does this site belong to them?"*,
    the audit entry answers *"who did this?"*.

    `422` when the transfer is not pending, or when the move itself could not complete — in which case
    nothing was moved and the reason is recorded against the transfer. Requires staff membership and
    `sites.transfer`.

    Args:
        transfer_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ForceSiteTransfer):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminSiteTransfer | Error
    """

    return (
        await asyncio_detailed(
            transfer_id=transfer_id,
            client=client,
            body=body,
        )
    ).parsed
