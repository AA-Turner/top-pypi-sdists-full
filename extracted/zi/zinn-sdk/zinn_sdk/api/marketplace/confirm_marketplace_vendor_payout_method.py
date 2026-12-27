from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.confirm_marketplace_vendor_payout_method_body import ConfirmMarketplaceVendorPayoutMethodBody
from ...models.error import Error
from ...models.marketplace_payout_method import MarketplacePayoutMethod
from ...types import Response


def _get_kwargs(
    *,
    body: ConfirmMarketplaceVendorPayoutMethodBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/vendor/payout-methods/confirm",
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
    *,
    client: AuthenticatedClient | Client,
    body: ConfirmMarketplaceVendorPayoutMethodBody,
) -> Response[Error | MarketplacePayoutMethod]:
    """Confirm a PayPal or crypto payout e-mail from the link we sent to it.

     Requires `billing.payment.manage` in your organisation. The seller page calls this with the
    `payout_confirm` token from the e-mailed link. Verifies the destination and starts its cooling-off
    (48 hours; 72 for crypto). Scoped to the signed-in seller — a forwarded link confirms nothing on
    another account. The link expires after 48 hours (`LINK_EXPIRED`).

    Args:
        body (ConfirmMarketplaceVendorPayoutMethodBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePayoutMethod]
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
    body: ConfirmMarketplaceVendorPayoutMethodBody,
) -> Error | MarketplacePayoutMethod | None:
    """Confirm a PayPal or crypto payout e-mail from the link we sent to it.

     Requires `billing.payment.manage` in your organisation. The seller page calls this with the
    `payout_confirm` token from the e-mailed link. Verifies the destination and starts its cooling-off
    (48 hours; 72 for crypto). Scoped to the signed-in seller — a forwarded link confirms nothing on
    another account. The link expires after 48 hours (`LINK_EXPIRED`).

    Args:
        body (ConfirmMarketplaceVendorPayoutMethodBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePayoutMethod
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ConfirmMarketplaceVendorPayoutMethodBody,
) -> Response[Error | MarketplacePayoutMethod]:
    """Confirm a PayPal or crypto payout e-mail from the link we sent to it.

     Requires `billing.payment.manage` in your organisation. The seller page calls this with the
    `payout_confirm` token from the e-mailed link. Verifies the destination and starts its cooling-off
    (48 hours; 72 for crypto). Scoped to the signed-in seller — a forwarded link confirms nothing on
    another account. The link expires after 48 hours (`LINK_EXPIRED`).

    Args:
        body (ConfirmMarketplaceVendorPayoutMethodBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePayoutMethod]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ConfirmMarketplaceVendorPayoutMethodBody,
) -> Error | MarketplacePayoutMethod | None:
    """Confirm a PayPal or crypto payout e-mail from the link we sent to it.

     Requires `billing.payment.manage` in your organisation. The seller page calls this with the
    `payout_confirm` token from the e-mailed link. Verifies the destination and starts its cooling-off
    (48 hours; 72 for crypto). Scoped to the signed-in seller — a forwarded link confirms nothing on
    another account. The link expires after 48 hours (`LINK_EXPIRED`).

    Args:
        body (ConfirmMarketplaceVendorPayoutMethodBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePayoutMethod
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
