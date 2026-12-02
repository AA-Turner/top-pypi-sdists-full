from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.wallet_correction import WalletCorrection
from ...models.wallet_correction_request import WalletCorrectionRequest
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    *,
    body: WalletCorrectionRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/customers/{org_id}/wallet/corrections".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | WalletCorrection | None:
    if response.status_code == 200:
        response_200 = WalletCorrection.from_dict(response.json())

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
) -> Response[Error | WalletCorrection]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WalletCorrectionRequest,
) -> Response[Error | WalletCorrection]:
    """Take back credit granted by mistake.

     ⚖️ **Owner ruling 2026-09-08.** A staff member who typed £1,000 for £10 had no way back:
    `grantSubscription` refuses a non-positive amount, the grant ledger is append-only, and credit may
    never be refunded to a card. So a typo became a permanent gift. This writes an audit-logged debit
    with a mandatory reason that can never push the balance below zero.

    ⛔ **This is not a refund and cannot become one.** No money leaves the platform and no gateway is
    reachable from this path — that is what keeps it clear of the 2026-08-22 ruling that credit is never
    returnable, which is about paying credit back *out*.

    ⛔ **All or nothing.** Asking to remove more than the balance holds is refused with a `422` naming
    what is actually there; it never removes what it can. Staff correcting 50.00 against a balance of
    30.00 have made a mistake about the account, and a partial removal would leave them believing it
    landed in full.

    The customer is e-mailed, in their own language, with the reason given — and both movements stay on
    their statement, so nothing is erased. Requires staff `billing.entitlement.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (WalletCorrectionRequest): A staff correction of a credit grant (⚖️ owner ruling
            2026-09-08).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WalletCorrection]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WalletCorrectionRequest,
) -> Error | WalletCorrection | None:
    """Take back credit granted by mistake.

     ⚖️ **Owner ruling 2026-09-08.** A staff member who typed £1,000 for £10 had no way back:
    `grantSubscription` refuses a non-positive amount, the grant ledger is append-only, and credit may
    never be refunded to a card. So a typo became a permanent gift. This writes an audit-logged debit
    with a mandatory reason that can never push the balance below zero.

    ⛔ **This is not a refund and cannot become one.** No money leaves the platform and no gateway is
    reachable from this path — that is what keeps it clear of the 2026-08-22 ruling that credit is never
    returnable, which is about paying credit back *out*.

    ⛔ **All or nothing.** Asking to remove more than the balance holds is refused with a `422` naming
    what is actually there; it never removes what it can. Staff correcting 50.00 against a balance of
    30.00 have made a mistake about the account, and a partial removal would leave them believing it
    landed in full.

    The customer is e-mailed, in their own language, with the reason given — and both movements stay on
    their statement, so nothing is erased. Requires staff `billing.entitlement.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (WalletCorrectionRequest): A staff correction of a credit grant (⚖️ owner ruling
            2026-09-08).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WalletCorrection
    """

    return sync_detailed(
        org_id=org_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WalletCorrectionRequest,
) -> Response[Error | WalletCorrection]:
    """Take back credit granted by mistake.

     ⚖️ **Owner ruling 2026-09-08.** A staff member who typed £1,000 for £10 had no way back:
    `grantSubscription` refuses a non-positive amount, the grant ledger is append-only, and credit may
    never be refunded to a card. So a typo became a permanent gift. This writes an audit-logged debit
    with a mandatory reason that can never push the balance below zero.

    ⛔ **This is not a refund and cannot become one.** No money leaves the platform and no gateway is
    reachable from this path — that is what keeps it clear of the 2026-08-22 ruling that credit is never
    returnable, which is about paying credit back *out*.

    ⛔ **All or nothing.** Asking to remove more than the balance holds is refused with a `422` naming
    what is actually there; it never removes what it can. Staff correcting 50.00 against a balance of
    30.00 have made a mistake about the account, and a partial removal would leave them believing it
    landed in full.

    The customer is e-mailed, in their own language, with the reason given — and both movements stay on
    their statement, so nothing is erased. Requires staff `billing.entitlement.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (WalletCorrectionRequest): A staff correction of a credit grant (⚖️ owner ruling
            2026-09-08).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WalletCorrection]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WalletCorrectionRequest,
) -> Error | WalletCorrection | None:
    """Take back credit granted by mistake.

     ⚖️ **Owner ruling 2026-09-08.** A staff member who typed £1,000 for £10 had no way back:
    `grantSubscription` refuses a non-positive amount, the grant ledger is append-only, and credit may
    never be refunded to a card. So a typo became a permanent gift. This writes an audit-logged debit
    with a mandatory reason that can never push the balance below zero.

    ⛔ **This is not a refund and cannot become one.** No money leaves the platform and no gateway is
    reachable from this path — that is what keeps it clear of the 2026-08-22 ruling that credit is never
    returnable, which is about paying credit back *out*.

    ⛔ **All or nothing.** Asking to remove more than the balance holds is refused with a `422` naming
    what is actually there; it never removes what it can. Staff correcting 50.00 against a balance of
    30.00 have made a mistake about the account, and a partial removal would leave them believing it
    landed in full.

    The customer is e-mailed, in their own language, with the reason given — and both movements stay on
    their statement, so nothing is erased. Requires staff `billing.entitlement.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (WalletCorrectionRequest): A staff correction of a credit grant (⚖️ owner ruling
            2026-09-08).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WalletCorrection
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
            body=body,
        )
    ).parsed
