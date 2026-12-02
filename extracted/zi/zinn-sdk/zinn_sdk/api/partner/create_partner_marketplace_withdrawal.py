from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_marketplace_withdrawal_request import PartnerMarketplaceWithdrawalRequest
from ...models.partner_marketplace_withdrawal_result import PartnerMarketplaceWithdrawalResult
from ...types import Response


def _get_kwargs(
    *,
    body: PartnerMarketplaceWithdrawalRequest,
    x_zinn_timestamp: str,
    x_zinn_signature: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Zinn-Timestamp"] = str(x_zinn_timestamp)

    headers["X-Zinn-Signature"] = str(x_zinn_signature)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/marketplace/withdrawals",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerMarketplaceWithdrawalResult | None:
    if response.status_code == 200:
        response_200 = PartnerMarketplaceWithdrawalResult.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | PartnerMarketplaceWithdrawalResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PartnerMarketplaceWithdrawalRequest,
    x_zinn_timestamp: str,
    x_zinn_signature: str,
) -> Response[Error | PartnerMarketplaceWithdrawalResult]:
    """Take V1-imported marketplace listings off sale now.

     For the V1 platform only (a partner on the engine's V1 partner list; any other partner gets `403`).
    Send the V1 slugs of listings V1 has stopped publishing — a removed listing, or every listing of a
    banned seller. Each matching `source=v1` listing is archived in the request (it leaves search, the
    storefront and the API at once); its cached storefront pages are then purged and submitted to
    IndexNow. Signed: send `X-Zinn-Timestamp` (unix seconds, within 300 s) and `X-Zinn-Signature`
    (`sha256=` + hex HMAC-SHA256, keyed with your webhook subscription's signing secret, over
    `v1-marketplace-withdrawal.` + timestamp + `.` + the raw body). Idempotent: a listing already off
    sale is reported in `already_gone`. A push that is lost is caught by a sweep every 10 minutes.
    Requires `partner.domains`.

    Args:
        x_zinn_timestamp (str):
        x_zinn_signature (str):
        body (PartnerMarketplaceWithdrawalRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerMarketplaceWithdrawalResult]
    """

    kwargs = _get_kwargs(
        body=body,
        x_zinn_timestamp=x_zinn_timestamp,
        x_zinn_signature=x_zinn_signature,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: PartnerMarketplaceWithdrawalRequest,
    x_zinn_timestamp: str,
    x_zinn_signature: str,
) -> Error | PartnerMarketplaceWithdrawalResult | None:
    """Take V1-imported marketplace listings off sale now.

     For the V1 platform only (a partner on the engine's V1 partner list; any other partner gets `403`).
    Send the V1 slugs of listings V1 has stopped publishing — a removed listing, or every listing of a
    banned seller. Each matching `source=v1` listing is archived in the request (it leaves search, the
    storefront and the API at once); its cached storefront pages are then purged and submitted to
    IndexNow. Signed: send `X-Zinn-Timestamp` (unix seconds, within 300 s) and `X-Zinn-Signature`
    (`sha256=` + hex HMAC-SHA256, keyed with your webhook subscription's signing secret, over
    `v1-marketplace-withdrawal.` + timestamp + `.` + the raw body). Idempotent: a listing already off
    sale is reported in `already_gone`. A push that is lost is caught by a sweep every 10 minutes.
    Requires `partner.domains`.

    Args:
        x_zinn_timestamp (str):
        x_zinn_signature (str):
        body (PartnerMarketplaceWithdrawalRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerMarketplaceWithdrawalResult
    """

    return sync_detailed(
        client=client,
        body=body,
        x_zinn_timestamp=x_zinn_timestamp,
        x_zinn_signature=x_zinn_signature,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PartnerMarketplaceWithdrawalRequest,
    x_zinn_timestamp: str,
    x_zinn_signature: str,
) -> Response[Error | PartnerMarketplaceWithdrawalResult]:
    """Take V1-imported marketplace listings off sale now.

     For the V1 platform only (a partner on the engine's V1 partner list; any other partner gets `403`).
    Send the V1 slugs of listings V1 has stopped publishing — a removed listing, or every listing of a
    banned seller. Each matching `source=v1` listing is archived in the request (it leaves search, the
    storefront and the API at once); its cached storefront pages are then purged and submitted to
    IndexNow. Signed: send `X-Zinn-Timestamp` (unix seconds, within 300 s) and `X-Zinn-Signature`
    (`sha256=` + hex HMAC-SHA256, keyed with your webhook subscription's signing secret, over
    `v1-marketplace-withdrawal.` + timestamp + `.` + the raw body). Idempotent: a listing already off
    sale is reported in `already_gone`. A push that is lost is caught by a sweep every 10 minutes.
    Requires `partner.domains`.

    Args:
        x_zinn_timestamp (str):
        x_zinn_signature (str):
        body (PartnerMarketplaceWithdrawalRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerMarketplaceWithdrawalResult]
    """

    kwargs = _get_kwargs(
        body=body,
        x_zinn_timestamp=x_zinn_timestamp,
        x_zinn_signature=x_zinn_signature,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PartnerMarketplaceWithdrawalRequest,
    x_zinn_timestamp: str,
    x_zinn_signature: str,
) -> Error | PartnerMarketplaceWithdrawalResult | None:
    """Take V1-imported marketplace listings off sale now.

     For the V1 platform only (a partner on the engine's V1 partner list; any other partner gets `403`).
    Send the V1 slugs of listings V1 has stopped publishing — a removed listing, or every listing of a
    banned seller. Each matching `source=v1` listing is archived in the request (it leaves search, the
    storefront and the API at once); its cached storefront pages are then purged and submitted to
    IndexNow. Signed: send `X-Zinn-Timestamp` (unix seconds, within 300 s) and `X-Zinn-Signature`
    (`sha256=` + hex HMAC-SHA256, keyed with your webhook subscription's signing secret, over
    `v1-marketplace-withdrawal.` + timestamp + `.` + the raw body). Idempotent: a listing already off
    sale is reported in `already_gone`. A push that is lost is caught by a sweep every 10 minutes.
    Requires `partner.domains`.

    Args:
        x_zinn_timestamp (str):
        x_zinn_signature (str):
        body (PartnerMarketplaceWithdrawalRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerMarketplaceWithdrawalResult
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            x_zinn_timestamp=x_zinn_timestamp,
            x_zinn_signature=x_zinn_signature,
        )
    ).parsed
