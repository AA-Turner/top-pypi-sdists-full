from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_shield_claim import AdsShieldClaim
from ...models.error import Error
from ...models.mark_ads_shield_claim_sent_body import MarkAdsShieldClaimSentBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    claim_id: UUID,
    *,
    body: MarkAdsShieldClaimSentBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/shield/claims/{claim_id}/sent".format(
            claim_id=quote(str(claim_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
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
    body: MarkAdsShieldClaimSentBody | Unset = UNSET,
) -> Response[AdsShieldClaim | Error]:
    """Record that a person sent the pack through Google's form.

     Gated on `ads.manage`; audit action `ads.shield_claim_sent`. Zinn® never files a claim itself (owner
    ruling) — this records the person's word and, optionally, Google's reference, so the credit can be
    looked for on the following invoices.

    Args:
        claim_id (UUID):
        body (MarkAdsShieldClaimSentBody | Unset):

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
    body: MarkAdsShieldClaimSentBody | Unset = UNSET,
) -> AdsShieldClaim | Error | None:
    """Record that a person sent the pack through Google's form.

     Gated on `ads.manage`; audit action `ads.shield_claim_sent`. Zinn® never files a claim itself (owner
    ruling) — this records the person's word and, optionally, Google's reference, so the credit can be
    looked for on the following invoices.

    Args:
        claim_id (UUID):
        body (MarkAdsShieldClaimSentBody | Unset):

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
    body: MarkAdsShieldClaimSentBody | Unset = UNSET,
) -> Response[AdsShieldClaim | Error]:
    """Record that a person sent the pack through Google's form.

     Gated on `ads.manage`; audit action `ads.shield_claim_sent`. Zinn® never files a claim itself (owner
    ruling) — this records the person's word and, optionally, Google's reference, so the credit can be
    looked for on the following invoices.

    Args:
        claim_id (UUID):
        body (MarkAdsShieldClaimSentBody | Unset):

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
    body: MarkAdsShieldClaimSentBody | Unset = UNSET,
) -> AdsShieldClaim | Error | None:
    """Record that a person sent the pack through Google's form.

     Gated on `ads.manage`; audit action `ads.shield_claim_sent`. Zinn® never files a claim itself (owner
    ruling) — this records the person's word and, optionally, Google's reference, so the credit can be
    looked for on the following invoices.

    Args:
        claim_id (UUID):
        body (MarkAdsShieldClaimSentBody | Unset):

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
