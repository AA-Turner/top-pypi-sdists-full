from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.start_marketplace_vendor_identity_check_response_200 import (
    StartMarketplaceVendorIdentityCheckResponse200,
)
from ...types import Response


def _get_kwargs(
    subject_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/vendor/verification/subjects/{subject_id}/identity-check".format(
            subject_id=quote(str(subject_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StartMarketplaceVendorIdentityCheckResponse200 | None:
    if response.status_code == 200:
        response_200 = StartMarketplaceVendorIdentityCheckResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | StartMarketplaceVendorIdentityCheckResponse200]:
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
) -> Response[Error | StartMarketplaceVendorIdentityCheckResponse200]:
    """Start (or resume) this person's Stripe Identity check.

     Requires `marketplace.sell` in the seller's organisation. The identity check is the payout gate: a
    seller approved to sell verifies the identity of each person on the file by their first payout, and
    may do it early, before that payout is due. Returns the provider's hosted page to send the seller
    to; `url` is null when the check is already with the provider and nothing is left for the seller to
    do. The return URL is built by the server, never taken from the request. Refusals (422,
    `details[].code`): `NOT_SUBMITTED` (no submitted or automatically approved file),
    `NOT_IN_GOOD_STANDING`, `ALREADY_VERIFIED`; none of them opens a paid session. An open session is
    resumed, never paid for twice.

    Args:
        subject_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StartMarketplaceVendorIdentityCheckResponse200]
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
) -> Error | StartMarketplaceVendorIdentityCheckResponse200 | None:
    """Start (or resume) this person's Stripe Identity check.

     Requires `marketplace.sell` in the seller's organisation. The identity check is the payout gate: a
    seller approved to sell verifies the identity of each person on the file by their first payout, and
    may do it early, before that payout is due. Returns the provider's hosted page to send the seller
    to; `url` is null when the check is already with the provider and nothing is left for the seller to
    do. The return URL is built by the server, never taken from the request. Refusals (422,
    `details[].code`): `NOT_SUBMITTED` (no submitted or automatically approved file),
    `NOT_IN_GOOD_STANDING`, `ALREADY_VERIFIED`; none of them opens a paid session. An open session is
    resumed, never paid for twice.

    Args:
        subject_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StartMarketplaceVendorIdentityCheckResponse200
    """

    return sync_detailed(
        subject_id=subject_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    subject_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | StartMarketplaceVendorIdentityCheckResponse200]:
    """Start (or resume) this person's Stripe Identity check.

     Requires `marketplace.sell` in the seller's organisation. The identity check is the payout gate: a
    seller approved to sell verifies the identity of each person on the file by their first payout, and
    may do it early, before that payout is due. Returns the provider's hosted page to send the seller
    to; `url` is null when the check is already with the provider and nothing is left for the seller to
    do. The return URL is built by the server, never taken from the request. Refusals (422,
    `details[].code`): `NOT_SUBMITTED` (no submitted or automatically approved file),
    `NOT_IN_GOOD_STANDING`, `ALREADY_VERIFIED`; none of them opens a paid session. An open session is
    resumed, never paid for twice.

    Args:
        subject_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StartMarketplaceVendorIdentityCheckResponse200]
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
) -> Error | StartMarketplaceVendorIdentityCheckResponse200 | None:
    """Start (or resume) this person's Stripe Identity check.

     Requires `marketplace.sell` in the seller's organisation. The identity check is the payout gate: a
    seller approved to sell verifies the identity of each person on the file by their first payout, and
    may do it early, before that payout is due. Returns the provider's hosted page to send the seller
    to; `url` is null when the check is already with the provider and nothing is left for the seller to
    do. The return URL is built by the server, never taken from the request. Refusals (422,
    `details[].code`): `NOT_SUBMITTED` (no submitted or automatically approved file),
    `NOT_IN_GOOD_STANDING`, `ALREADY_VERIFIED`; none of them opens a paid session. An open session is
    resumed, never paid for twice.

    Args:
        subject_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StartMarketplaceVendorIdentityCheckResponse200
    """

    return (
        await asyncio_detailed(
            subject_id=subject_id,
            client=client,
        )
    ).parsed
