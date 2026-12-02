from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_shield_claim import AdsShieldClaim
from ...models.error import Error
from ...models.record_ads_shield_claim_outcome_body import RecordAdsShieldClaimOutcomeBody
from ...types import Response


def _get_kwargs(
    claim_id: UUID,
    *,
    body: RecordAdsShieldClaimOutcomeBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/shield/claims/{claim_id}/outcome".format(
            claim_id=quote(str(claim_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsShieldClaim | Error | None:
    if response.status_code == 200:
        response_200 = AdsShieldClaim.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdsShieldClaim | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    claim_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RecordAdsShieldClaimOutcomeBody,
) -> Response[AdsShieldClaim | Error]:
    """Record Google's answer to a sent pack (credit received or none).

     Gated on `ads.manage`; audit action `ads.shield_claim_outcome` (za-22, za-N8). For a pack marked
    sent, a person records the credit Google gave (integer minor units, §2.8) or that Google gave none:
    card-paying accounts have no invoices to read, so Google's reply is the only answer. Zinn® never
    moves money here; this is a record of a credit Google gave the ad account. 409 when the pack is not
    sent yet, or when its answer was read from the account's invoices (those are never overwritten). A
    person-recorded answer can be corrected; the write is conditional, so an invoice answer landing
    while the request runs is a 409, never overwritten.

    Args:
        claim_id (UUID):
        body (RecordAdsShieldClaimOutcomeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsShieldClaim | Error]
    """

    kwargs = _get_kwargs(
        claim_id=claim_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    claim_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RecordAdsShieldClaimOutcomeBody,
) -> AdsShieldClaim | Error | None:
    """Record Google's answer to a sent pack (credit received or none).

     Gated on `ads.manage`; audit action `ads.shield_claim_outcome` (za-22, za-N8). For a pack marked
    sent, a person records the credit Google gave (integer minor units, §2.8) or that Google gave none:
    card-paying accounts have no invoices to read, so Google's reply is the only answer. Zinn® never
    moves money here; this is a record of a credit Google gave the ad account. 409 when the pack is not
    sent yet, or when its answer was read from the account's invoices (those are never overwritten). A
    person-recorded answer can be corrected; the write is conditional, so an invoice answer landing
    while the request runs is a 409, never overwritten.

    Args:
        claim_id (UUID):
        body (RecordAdsShieldClaimOutcomeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsShieldClaim | Error
    """

    return sync_detailed(
        claim_id=claim_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    claim_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RecordAdsShieldClaimOutcomeBody,
) -> Response[AdsShieldClaim | Error]:
    """Record Google's answer to a sent pack (credit received or none).

     Gated on `ads.manage`; audit action `ads.shield_claim_outcome` (za-22, za-N8). For a pack marked
    sent, a person records the credit Google gave (integer minor units, §2.8) or that Google gave none:
    card-paying accounts have no invoices to read, so Google's reply is the only answer. Zinn® never
    moves money here; this is a record of a credit Google gave the ad account. 409 when the pack is not
    sent yet, or when its answer was read from the account's invoices (those are never overwritten). A
    person-recorded answer can be corrected; the write is conditional, so an invoice answer landing
    while the request runs is a 409, never overwritten.

    Args:
        claim_id (UUID):
        body (RecordAdsShieldClaimOutcomeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsShieldClaim | Error]
    """

    kwargs = _get_kwargs(
        claim_id=claim_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    claim_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RecordAdsShieldClaimOutcomeBody,
) -> AdsShieldClaim | Error | None:
    """Record Google's answer to a sent pack (credit received or none).

     Gated on `ads.manage`; audit action `ads.shield_claim_outcome` (za-22, za-N8). For a pack marked
    sent, a person records the credit Google gave (integer minor units, §2.8) or that Google gave none:
    card-paying accounts have no invoices to read, so Google's reply is the only answer. Zinn® never
    moves money here; this is a record of a credit Google gave the ad account. 409 when the pack is not
    sent yet, or when its answer was read from the account's invoices (those are never overwritten). A
    person-recorded answer can be corrected; the write is conditional, so an invoice answer landing
    while the request runs is a 409, never overwritten.

    Args:
        claim_id (UUID):
        body (RecordAdsShieldClaimOutcomeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsShieldClaim | Error
    """

    return (
        await asyncio_detailed(
            claim_id=claim_id,
            client=client,
            body=body,
        )
    ).parsed
