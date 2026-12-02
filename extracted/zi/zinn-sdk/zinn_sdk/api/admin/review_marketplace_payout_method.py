from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_payout_method import AdminPayoutMethod
from ...models.admin_payout_method_review import AdminPayoutMethodReview
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    method_id: UUID,
    *,
    body: AdminPayoutMethodReview,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/marketplace/payout-methods/{method_id}".format(
            method_id=quote(str(method_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminPayoutMethod | Error | None:
    if response.status_code == 200:
        response_200 = AdminPayoutMethod.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminPayoutMethod | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    method_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminPayoutMethodReview,
) -> Response[AdminPayoutMethod | Error]:
    """Verify, refuse, or record the change notice for a payout destination.

     ⛔⛔ **This is the act that replaces wallet whitelisting.** docs/82 §7d records the owner ruling that
    whitelisting stays off — it and automated payouts are mutually exclusive, because a marketplace pays
    new sellers to new addresses continuously — and then states the consequence: *"The destination must
    come from a verified `VendorPayoutMethod` row … §7c is what replaces whitelisting; it is now the
    only thing standing where the provider's control used to be."*

    `verify` also **starts the 48-hour cooling-off** (§7c rule 3), so the reviewer is not only approving
    an address, they are starting the clock that protects the seller from an account takeover. It
    refuses unless the proof kind is recorded.

    `notified` records §7c rule 2 — that the change notice went to the seller's **old** contact details,
    *"which is what makes an unauthorised change visible to the real owner"*. Recorded rather than
    assumed: an unrecorded notice cannot be shown to an owner who says they never received one.

    ⛔ The destination is masked in the response here too. A reviewer decides from the proof document,
    opened through the audited, separately-permissioned document endpoint — not from an address on a
    list screen.

    Args:
        method_id (UUID):
        body (AdminPayoutMethodReview):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPayoutMethod | Error]
    """

    kwargs = _get_kwargs(
        method_id=method_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    method_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminPayoutMethodReview,
) -> AdminPayoutMethod | Error | None:
    """Verify, refuse, or record the change notice for a payout destination.

     ⛔⛔ **This is the act that replaces wallet whitelisting.** docs/82 §7d records the owner ruling that
    whitelisting stays off — it and automated payouts are mutually exclusive, because a marketplace pays
    new sellers to new addresses continuously — and then states the consequence: *"The destination must
    come from a verified `VendorPayoutMethod` row … §7c is what replaces whitelisting; it is now the
    only thing standing where the provider's control used to be."*

    `verify` also **starts the 48-hour cooling-off** (§7c rule 3), so the reviewer is not only approving
    an address, they are starting the clock that protects the seller from an account takeover. It
    refuses unless the proof kind is recorded.

    `notified` records §7c rule 2 — that the change notice went to the seller's **old** contact details,
    *"which is what makes an unauthorised change visible to the real owner"*. Recorded rather than
    assumed: an unrecorded notice cannot be shown to an owner who says they never received one.

    ⛔ The destination is masked in the response here too. A reviewer decides from the proof document,
    opened through the audited, separately-permissioned document endpoint — not from an address on a
    list screen.

    Args:
        method_id (UUID):
        body (AdminPayoutMethodReview):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPayoutMethod | Error
    """

    return sync_detailed(
        method_id=method_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    method_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminPayoutMethodReview,
) -> Response[AdminPayoutMethod | Error]:
    """Verify, refuse, or record the change notice for a payout destination.

     ⛔⛔ **This is the act that replaces wallet whitelisting.** docs/82 §7d records the owner ruling that
    whitelisting stays off — it and automated payouts are mutually exclusive, because a marketplace pays
    new sellers to new addresses continuously — and then states the consequence: *"The destination must
    come from a verified `VendorPayoutMethod` row … §7c is what replaces whitelisting; it is now the
    only thing standing where the provider's control used to be."*

    `verify` also **starts the 48-hour cooling-off** (§7c rule 3), so the reviewer is not only approving
    an address, they are starting the clock that protects the seller from an account takeover. It
    refuses unless the proof kind is recorded.

    `notified` records §7c rule 2 — that the change notice went to the seller's **old** contact details,
    *"which is what makes an unauthorised change visible to the real owner"*. Recorded rather than
    assumed: an unrecorded notice cannot be shown to an owner who says they never received one.

    ⛔ The destination is masked in the response here too. A reviewer decides from the proof document,
    opened through the audited, separately-permissioned document endpoint — not from an address on a
    list screen.

    Args:
        method_id (UUID):
        body (AdminPayoutMethodReview):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPayoutMethod | Error]
    """

    kwargs = _get_kwargs(
        method_id=method_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    method_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminPayoutMethodReview,
) -> AdminPayoutMethod | Error | None:
    """Verify, refuse, or record the change notice for a payout destination.

     ⛔⛔ **This is the act that replaces wallet whitelisting.** docs/82 §7d records the owner ruling that
    whitelisting stays off — it and automated payouts are mutually exclusive, because a marketplace pays
    new sellers to new addresses continuously — and then states the consequence: *"The destination must
    come from a verified `VendorPayoutMethod` row … §7c is what replaces whitelisting; it is now the
    only thing standing where the provider's control used to be."*

    `verify` also **starts the 48-hour cooling-off** (§7c rule 3), so the reviewer is not only approving
    an address, they are starting the clock that protects the seller from an account takeover. It
    refuses unless the proof kind is recorded.

    `notified` records §7c rule 2 — that the change notice went to the seller's **old** contact details,
    *"which is what makes an unauthorised change visible to the real owner"*. Recorded rather than
    assumed: an unrecorded notice cannot be shown to an owner who says they never received one.

    ⛔ The destination is masked in the response here too. A reviewer decides from the proof document,
    opened through the audited, separately-permissioned document endpoint — not from an address on a
    list screen.

    Args:
        method_id (UUID):
        body (AdminPayoutMethodReview):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPayoutMethod | Error
    """

    return (
        await asyncio_detailed(
            method_id=method_id,
            client=client,
            body=body,
        )
    ).parsed
