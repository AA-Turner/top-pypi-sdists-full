from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_payout_method import MarketplacePayoutMethod
from ...models.marketplace_payout_method_proof import MarketplacePayoutMethodProof
from ...types import Response


def _get_kwargs(
    method_id: UUID,
    *,
    body: MarketplacePayoutMethodProof,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/vendor/payout-methods/{method_id}".format(
            method_id=quote(str(method_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplacePayoutMethod | None:
    if response.status_code == 200:
        response_200 = MarketplacePayoutMethod.from_dict(response.json())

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
) -> Response[Error | MarketplacePayoutMethod]:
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
    body: MarketplacePayoutMethodProof,
) -> Response[Error | MarketplacePayoutMethod]:
    """Show that the destination belongs to you.

     Requires `billing.payment.manage` in your organisation. proof table, as data. Since 2026-10-25 the
    methods are PayPal, bank (Stripe) and crypto (NOWPayments): PayPal and crypto are proved by the
    e-mailed link (`confirmMarketplaceVendorPayoutMethod`) and bank by Stripe's onboarding, so this
    endpoint now only serves a PayPal destination already in the staff queue under the older
    `account_email` proof; anything else is refused (`PROOF_IS_AUTOMATIC`).

    Args:
        method_id (UUID):
        body (MarketplacePayoutMethodProof):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePayoutMethod]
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
    body: MarketplacePayoutMethodProof,
) -> Error | MarketplacePayoutMethod | None:
    """Show that the destination belongs to you.

     Requires `billing.payment.manage` in your organisation. proof table, as data. Since 2026-10-25 the
    methods are PayPal, bank (Stripe) and crypto (NOWPayments): PayPal and crypto are proved by the
    e-mailed link (`confirmMarketplaceVendorPayoutMethod`) and bank by Stripe's onboarding, so this
    endpoint now only serves a PayPal destination already in the staff queue under the older
    `account_email` proof; anything else is refused (`PROOF_IS_AUTOMATIC`).

    Args:
        method_id (UUID):
        body (MarketplacePayoutMethodProof):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePayoutMethod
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
    body: MarketplacePayoutMethodProof,
) -> Response[Error | MarketplacePayoutMethod]:
    """Show that the destination belongs to you.

     Requires `billing.payment.manage` in your organisation. proof table, as data. Since 2026-10-25 the
    methods are PayPal, bank (Stripe) and crypto (NOWPayments): PayPal and crypto are proved by the
    e-mailed link (`confirmMarketplaceVendorPayoutMethod`) and bank by Stripe's onboarding, so this
    endpoint now only serves a PayPal destination already in the staff queue under the older
    `account_email` proof; anything else is refused (`PROOF_IS_AUTOMATIC`).

    Args:
        method_id (UUID):
        body (MarketplacePayoutMethodProof):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePayoutMethod]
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
    body: MarketplacePayoutMethodProof,
) -> Error | MarketplacePayoutMethod | None:
    """Show that the destination belongs to you.

     Requires `billing.payment.manage` in your organisation. proof table, as data. Since 2026-10-25 the
    methods are PayPal, bank (Stripe) and crypto (NOWPayments): PayPal and crypto are proved by the
    e-mailed link (`confirmMarketplaceVendorPayoutMethod`) and bank by Stripe's onboarding, so this
    endpoint now only serves a PayPal destination already in the staff queue under the older
    `account_email` proof; anything else is refused (`PROOF_IS_AUTOMATIC`).

    Args:
        method_id (UUID):
        body (MarketplacePayoutMethodProof):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePayoutMethod
    """

    return (
        await asyncio_detailed(
            method_id=method_id,
            client=client,
            body=body,
        )
    ).parsed
