from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_verification_envelope import MarketplaceVerificationEnvelope
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/vendor/verification/submit",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceVerificationEnvelope | None:
    if response.status_code == 200:
        response_200 = MarketplaceVerificationEnvelope.from_dict(response.json())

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
) -> Response[Error | MarketplaceVerificationEnvelope]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MarketplaceVerificationEnvelope]:
    """Send the seller file; the checks then run automatically, with no manual review.

     Requires `marketplace.sell` in the seller's organisation. Completeness is checked **here**, so a
    seller finds out at once, and a refusal names every missing requirement together. There is no manual
    review and nothing to upload: the file is decided automatically, by `engine.marketplace.auto_kyc`,
    once each person's Stripe Identity check at the first payout and the sanctions-list check have
    passed.

    Submitting also requires the self-billing agreement: we buy from the seller net and self-bill, so
    the payout statement doubles as their invoice to us.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceVerificationEnvelope]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | MarketplaceVerificationEnvelope | None:
    """Send the seller file; the checks then run automatically, with no manual review.

     Requires `marketplace.sell` in the seller's organisation. Completeness is checked **here**, so a
    seller finds out at once, and a refusal names every missing requirement together. There is no manual
    review and nothing to upload: the file is decided automatically, by `engine.marketplace.auto_kyc`,
    once each person's Stripe Identity check at the first payout and the sanctions-list check have
    passed.

    Submitting also requires the self-billing agreement: we buy from the seller net and self-bill, so
    the payout statement doubles as their invoice to us.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceVerificationEnvelope
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MarketplaceVerificationEnvelope]:
    """Send the seller file; the checks then run automatically, with no manual review.

     Requires `marketplace.sell` in the seller's organisation. Completeness is checked **here**, so a
    seller finds out at once, and a refusal names every missing requirement together. There is no manual
    review and nothing to upload: the file is decided automatically, by `engine.marketplace.auto_kyc`,
    once each person's Stripe Identity check at the first payout and the sanctions-list check have
    passed.

    Submitting also requires the self-billing agreement: we buy from the seller net and self-bill, so
    the payout statement doubles as their invoice to us.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceVerificationEnvelope]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | MarketplaceVerificationEnvelope | None:
    """Send the seller file; the checks then run automatically, with no manual review.

     Requires `marketplace.sell` in the seller's organisation. Completeness is checked **here**, so a
    seller finds out at once, and a refusal names every missing requirement together. There is no manual
    review and nothing to upload: the file is decided automatically, by `engine.marketplace.auto_kyc`,
    once each person's Stripe Identity check at the first payout and the sanctions-list check have
    passed.

    Submitting also requires the self-billing agreement: we buy from the seller net and self-bill, so
    the payout statement doubles as their invoice to us.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceVerificationEnvelope
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
