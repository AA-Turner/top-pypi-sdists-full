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
        "method": "get",
        "url": "/v1/marketplace/vendor/verification",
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
    """The seller's identity file and what it still needs.

     Seller verification is fully automatic. When you apply, you tell us the country you live in and the
    country of your payout bank, and we check names against the official UK, EU and US sanctions lists.
    If everything passes, you are approved straight away, with no manual review, and you can start
    selling. When your first payout is due, you verify your identity once with a photo of a government-
    issued ID and a selfie, through Stripe Identity. Your documents stay with Stripe; we keep only the
    result. If the ID check fails, we tell you why and you can try again yourself.

    ⭐ That paragraph is `engine.marketplace.kyc_copy.PROCESS`, verbatim (KYCCOPY1115,
    `test_kyc_copy_parity.py`).

    ⛔ The sanctions/PEP screening result is **not** in this payload. Telling someone they are a possible
    match is tipping-off; only the decision reaches the seller, through `state`.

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
    """The seller's identity file and what it still needs.

     Seller verification is fully automatic. When you apply, you tell us the country you live in and the
    country of your payout bank, and we check names against the official UK, EU and US sanctions lists.
    If everything passes, you are approved straight away, with no manual review, and you can start
    selling. When your first payout is due, you verify your identity once with a photo of a government-
    issued ID and a selfie, through Stripe Identity. Your documents stay with Stripe; we keep only the
    result. If the ID check fails, we tell you why and you can try again yourself.

    ⭐ That paragraph is `engine.marketplace.kyc_copy.PROCESS`, verbatim (KYCCOPY1115,
    `test_kyc_copy_parity.py`).

    ⛔ The sanctions/PEP screening result is **not** in this payload. Telling someone they are a possible
    match is tipping-off; only the decision reaches the seller, through `state`.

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
    """The seller's identity file and what it still needs.

     Seller verification is fully automatic. When you apply, you tell us the country you live in and the
    country of your payout bank, and we check names against the official UK, EU and US sanctions lists.
    If everything passes, you are approved straight away, with no manual review, and you can start
    selling. When your first payout is due, you verify your identity once with a photo of a government-
    issued ID and a selfie, through Stripe Identity. Your documents stay with Stripe; we keep only the
    result. If the ID check fails, we tell you why and you can try again yourself.

    ⭐ That paragraph is `engine.marketplace.kyc_copy.PROCESS`, verbatim (KYCCOPY1115,
    `test_kyc_copy_parity.py`).

    ⛔ The sanctions/PEP screening result is **not** in this payload. Telling someone they are a possible
    match is tipping-off; only the decision reaches the seller, through `state`.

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
    """The seller's identity file and what it still needs.

     Seller verification is fully automatic. When you apply, you tell us the country you live in and the
    country of your payout bank, and we check names against the official UK, EU and US sanctions lists.
    If everything passes, you are approved straight away, with no manual review, and you can start
    selling. When your first payout is due, you verify your identity once with a photo of a government-
    issued ID and a selfie, through Stripe Identity. Your documents stay with Stripe; we keep only the
    result. If the ID check fails, we tell you why and you can try again yourself.

    ⭐ That paragraph is `engine.marketplace.kyc_copy.PROCESS`, verbatim (KYCCOPY1115,
    `test_kyc_copy_parity.py`).

    ⛔ The sanctions/PEP screening result is **not** in this payload. Telling someone they are a possible
    match is tipping-off; only the decision reaches the seller, through `state`.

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
