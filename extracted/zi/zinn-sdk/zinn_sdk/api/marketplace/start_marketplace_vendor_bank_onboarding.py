from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.start_marketplace_vendor_bank_onboarding_body import StartMarketplaceVendorBankOnboardingBody
from ...models.start_marketplace_vendor_bank_onboarding_response_200 import (
    StartMarketplaceVendorBankOnboardingResponse200,
)
from ...types import Response


def _get_kwargs(
    *,
    body: StartMarketplaceVendorBankOnboardingBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/vendor/payout-methods/bank-onboarding",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StartMarketplaceVendorBankOnboardingResponse200 | None:
    if response.status_code == 200:
        response_200 = StartMarketplaceVendorBankOnboardingResponse200.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | StartMarketplaceVendorBankOnboardingResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StartMarketplaceVendorBankOnboardingBody,
) -> Response[Error | StartMarketplaceVendorBankOnboardingResponse200]:
    """Start (or resume) bank payouts set-up with Stripe.

     Requires `billing.payment.manage` in your organisation. Bank payouts are Stripe Connect Express,
    payouts only (mirrored from Zinn Hub®): the seller completes Stripe's hosted onboarding once, and we
    transfer to that account on payout day. Returns the Stripe-hosted URL to send the seller to.
    Countries: US, UK, EEA, Canada, Switzerland (`BANK_COUNTRY_UNSUPPORTED` otherwise). The destination
    becomes `verified` only when Stripe reports transfers active and payouts enabled — read on
    `listMarketplaceVendorPayoutMethods`.

    Args:
        body (StartMarketplaceVendorBankOnboardingBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StartMarketplaceVendorBankOnboardingResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: StartMarketplaceVendorBankOnboardingBody,
) -> Error | StartMarketplaceVendorBankOnboardingResponse200 | None:
    """Start (or resume) bank payouts set-up with Stripe.

     Requires `billing.payment.manage` in your organisation. Bank payouts are Stripe Connect Express,
    payouts only (mirrored from Zinn Hub®): the seller completes Stripe's hosted onboarding once, and we
    transfer to that account on payout day. Returns the Stripe-hosted URL to send the seller to.
    Countries: US, UK, EEA, Canada, Switzerland (`BANK_COUNTRY_UNSUPPORTED` otherwise). The destination
    becomes `verified` only when Stripe reports transfers active and payouts enabled — read on
    `listMarketplaceVendorPayoutMethods`.

    Args:
        body (StartMarketplaceVendorBankOnboardingBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StartMarketplaceVendorBankOnboardingResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StartMarketplaceVendorBankOnboardingBody,
) -> Response[Error | StartMarketplaceVendorBankOnboardingResponse200]:
    """Start (or resume) bank payouts set-up with Stripe.

     Requires `billing.payment.manage` in your organisation. Bank payouts are Stripe Connect Express,
    payouts only (mirrored from Zinn Hub®): the seller completes Stripe's hosted onboarding once, and we
    transfer to that account on payout day. Returns the Stripe-hosted URL to send the seller to.
    Countries: US, UK, EEA, Canada, Switzerland (`BANK_COUNTRY_UNSUPPORTED` otherwise). The destination
    becomes `verified` only when Stripe reports transfers active and payouts enabled — read on
    `listMarketplaceVendorPayoutMethods`.

    Args:
        body (StartMarketplaceVendorBankOnboardingBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StartMarketplaceVendorBankOnboardingResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: StartMarketplaceVendorBankOnboardingBody,
) -> Error | StartMarketplaceVendorBankOnboardingResponse200 | None:
    """Start (or resume) bank payouts set-up with Stripe.

     Requires `billing.payment.manage` in your organisation. Bank payouts are Stripe Connect Express,
    payouts only (mirrored from Zinn Hub®): the seller completes Stripe's hosted onboarding once, and we
    transfer to that account on payout day. Returns the Stripe-hosted URL to send the seller to.
    Countries: US, UK, EEA, Canada, Switzerland (`BANK_COUNTRY_UNSUPPORTED` otherwise). The destination
    becomes `verified` only when Stripe reports transfers active and payouts enabled — read on
    `listMarketplaceVendorPayoutMethods`.

    Args:
        body (StartMarketplaceVendorBankOnboardingBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StartMarketplaceVendorBankOnboardingResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
