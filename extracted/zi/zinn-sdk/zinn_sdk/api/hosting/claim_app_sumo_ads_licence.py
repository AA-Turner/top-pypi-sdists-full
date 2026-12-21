from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.app_sumo_ads_claim_request import AppSumoAdsClaimRequest
from ...models.app_sumo_ads_claim_result import AppSumoAdsClaimResult
from ...types import Response


def _get_kwargs(
    *,
    body: AppSumoAdsClaimRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/appsumo/ads/claim",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | AppSumoAdsClaimResult | None:
    if response.status_code == 200:
        response_200 = AppSumoAdsClaimResult.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = AppSumoAdsClaimResult.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = cast(Any, None)
        return response_401

    if response.status_code == 404:
        response_404 = AppSumoAdsClaimResult.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = AppSumoAdsClaimResult.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = AppSumoAdsClaimResult.from_dict(response.json())

        return response_422

    if response.status_code == 503:
        response_503 = AppSumoAdsClaimResult.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | AppSumoAdsClaimResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AppSumoAdsClaimRequest,
) -> Response[Any | AppSumoAdsClaimResult]:
    """Put a Zinn® Ads AppSumo lifetime plan on the caller's organisation.

     Takes the signed claim token from the AppSumo landing page and grants the lifetime Zinn® Ads plan to
    the organisation the request acts for (`X-Zinn-Org`; the caller needs `billing.invoice.manage`
    there). The plan is a never-billed subscription on the `appsumo` rail; any paid Zinn® Ads plan of
    the organisation stops renewing. Idempotent for the same organisation. Refusals carry a stable
    `code` the dashboard renders in the customer's language: `invalid_token` (400), `org_required`
    (422), `unknown_licence` (404), `not_active` / `claimed_elsewhere` / `not_claimed` (409),
    `plan_missing` (503).

    Args:
        body (AppSumoAdsClaimRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | AppSumoAdsClaimResult]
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
    body: AppSumoAdsClaimRequest,
) -> Any | AppSumoAdsClaimResult | None:
    """Put a Zinn® Ads AppSumo lifetime plan on the caller's organisation.

     Takes the signed claim token from the AppSumo landing page and grants the lifetime Zinn® Ads plan to
    the organisation the request acts for (`X-Zinn-Org`; the caller needs `billing.invoice.manage`
    there). The plan is a never-billed subscription on the `appsumo` rail; any paid Zinn® Ads plan of
    the organisation stops renewing. Idempotent for the same organisation. Refusals carry a stable
    `code` the dashboard renders in the customer's language: `invalid_token` (400), `org_required`
    (422), `unknown_licence` (404), `not_active` / `claimed_elsewhere` / `not_claimed` (409),
    `plan_missing` (503).

    Args:
        body (AppSumoAdsClaimRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | AppSumoAdsClaimResult
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AppSumoAdsClaimRequest,
) -> Response[Any | AppSumoAdsClaimResult]:
    """Put a Zinn® Ads AppSumo lifetime plan on the caller's organisation.

     Takes the signed claim token from the AppSumo landing page and grants the lifetime Zinn® Ads plan to
    the organisation the request acts for (`X-Zinn-Org`; the caller needs `billing.invoice.manage`
    there). The plan is a never-billed subscription on the `appsumo` rail; any paid Zinn® Ads plan of
    the organisation stops renewing. Idempotent for the same organisation. Refusals carry a stable
    `code` the dashboard renders in the customer's language: `invalid_token` (400), `org_required`
    (422), `unknown_licence` (404), `not_active` / `claimed_elsewhere` / `not_claimed` (409),
    `plan_missing` (503).

    Args:
        body (AppSumoAdsClaimRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | AppSumoAdsClaimResult]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AppSumoAdsClaimRequest,
) -> Any | AppSumoAdsClaimResult | None:
    """Put a Zinn® Ads AppSumo lifetime plan on the caller's organisation.

     Takes the signed claim token from the AppSumo landing page and grants the lifetime Zinn® Ads plan to
    the organisation the request acts for (`X-Zinn-Org`; the caller needs `billing.invoice.manage`
    there). The plan is a never-billed subscription on the `appsumo` rail; any paid Zinn® Ads plan of
    the organisation stops renewing. Idempotent for the same organisation. Refusals carry a stable
    `code` the dashboard renders in the customer's language: `invalid_token` (400), `org_required`
    (422), `unknown_licence` (404), `not_active` / `claimed_elsewhere` / `not_claimed` (409),
    `plan_missing` (503).

    Args:
        body (AppSumoAdsClaimRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | AppSumoAdsClaimResult
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
