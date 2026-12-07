from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.carry_marketplace_vendor_identity_check_response_200 import (
    CarryMarketplaceVendorIdentityCheckResponse200,
)
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    subject_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/vendor/verification/subjects/{subject_id}/identity-carryover".format(
            subject_id=quote(str(subject_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CarryMarketplaceVendorIdentityCheckResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = CarryMarketplaceVendorIdentityCheckResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CarryMarketplaceVendorIdentityCheckResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    subject_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[CarryMarketplaceVendorIdentityCheckResponse200 | Error]:
    """Use this person's existing Zinn Hub® identity check instead of a new Stripe Identity check.

     Carry-over. Asks Zinn Hub® (signed) for the latest verified Stripe Identity check of the account
    with the signed-in user's CONFIRMED e-mail, and applies it to this person when it passes the carry
    rule. No paid session is opened. Offered only while `identity_carryover_available` is true on the
    verification file. `carried` false comes with a `code`: `not_found`, `lookup_failed`,
    `not_verified`, `name_mismatch`, `too_old`, `document_expired`, `not_document_selfie`,
    `already_used`. 409 `carryoverUnavailable` (switched off, or the e-mail is not confirmed); 429
    `carryoverTooMany` (more than 5 asks a day). Every ask and answer is audit-logged.

    Args:
        subject_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CarryMarketplaceVendorIdentityCheckResponse200 | Error]
    """

    kwargs = _get_kwargs(
        subject_id=subject_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    subject_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> CarryMarketplaceVendorIdentityCheckResponse200 | Error | None:
    """Use this person's existing Zinn Hub® identity check instead of a new Stripe Identity check.

     Carry-over. Asks Zinn Hub® (signed) for the latest verified Stripe Identity check of the account
    with the signed-in user's CONFIRMED e-mail, and applies it to this person when it passes the carry
    rule. No paid session is opened. Offered only while `identity_carryover_available` is true on the
    verification file. `carried` false comes with a `code`: `not_found`, `lookup_failed`,
    `not_verified`, `name_mismatch`, `too_old`, `document_expired`, `not_document_selfie`,
    `already_used`. 409 `carryoverUnavailable` (switched off, or the e-mail is not confirmed); 429
    `carryoverTooMany` (more than 5 asks a day). Every ask and answer is audit-logged.

    Args:
        subject_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CarryMarketplaceVendorIdentityCheckResponse200 | Error
    """

    return sync_detailed(
        subject_id=subject_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    subject_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[CarryMarketplaceVendorIdentityCheckResponse200 | Error]:
    """Use this person's existing Zinn Hub® identity check instead of a new Stripe Identity check.

     Carry-over. Asks Zinn Hub® (signed) for the latest verified Stripe Identity check of the account
    with the signed-in user's CONFIRMED e-mail, and applies it to this person when it passes the carry
    rule. No paid session is opened. Offered only while `identity_carryover_available` is true on the
    verification file. `carried` false comes with a `code`: `not_found`, `lookup_failed`,
    `not_verified`, `name_mismatch`, `too_old`, `document_expired`, `not_document_selfie`,
    `already_used`. 409 `carryoverUnavailable` (switched off, or the e-mail is not confirmed); 429
    `carryoverTooMany` (more than 5 asks a day). Every ask and answer is audit-logged.

    Args:
        subject_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CarryMarketplaceVendorIdentityCheckResponse200 | Error]
    """

    kwargs = _get_kwargs(
        subject_id=subject_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    subject_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> CarryMarketplaceVendorIdentityCheckResponse200 | Error | None:
    """Use this person's existing Zinn Hub® identity check instead of a new Stripe Identity check.

     Carry-over. Asks Zinn Hub® (signed) for the latest verified Stripe Identity check of the account
    with the signed-in user's CONFIRMED e-mail, and applies it to this person when it passes the carry
    rule. No paid session is opened. Offered only while `identity_carryover_available` is true on the
    verification file. `carried` false comes with a `code`: `not_found`, `lookup_failed`,
    `not_verified`, `name_mismatch`, `too_old`, `document_expired`, `not_document_selfie`,
    `already_used`. 409 `carryoverUnavailable` (switched off, or the e-mail is not confirmed); 429
    `carryoverTooMany` (more than 5 asks a day). Every ask and answer is audit-logged.

    Args:
        subject_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CarryMarketplaceVendorIdentityCheckResponse200 | Error
    """

    return (
        await asyncio_detailed(
            subject_id=subject_id,
            client=client,
        )
    ).parsed
