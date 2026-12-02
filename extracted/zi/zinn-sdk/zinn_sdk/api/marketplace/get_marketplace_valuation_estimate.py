from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_marketplace_valuation_estimate_asset_class import GetMarketplaceValuationEstimateAssetClass
from ...models.get_marketplace_valuation_estimate_trend import GetMarketplaceValuationEstimateTrend
from ...models.marketplace_valuation_estimate import MarketplaceValuationEstimate
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    locale: str | Unset = UNSET,
    asset_class: GetMarketplaceValuationEstimateAssetClass,
    monthly_profit_minor: int,
    currency: str | Unset = "USD",
    age_years: str | Unset = UNSET,
    trend: GetMarketplaceValuationEstimateTrend | Unset = UNSET,
    top_source_share: int | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    json_asset_class = asset_class.value
    params["asset_class"] = json_asset_class

    params["monthly_profit_minor"] = monthly_profit_minor

    params["currency"] = currency

    params["age_years"] = age_years

    json_trend: str | Unset = UNSET
    if not isinstance(trend, Unset):
        json_trend = trend.value

    params["trend"] = json_trend

    params["top_source_share"] = top_source_share

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/valuation-estimate",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceValuationEstimate | None:
    if response.status_code == 200:
        response_200 = MarketplaceValuationEstimate.from_dict(response.json())

        return response_200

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
) -> Response[Error | MarketplaceValuationEstimate]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    asset_class: GetMarketplaceValuationEstimateAssetClass,
    monthly_profit_minor: int,
    currency: str | Unset = "USD",
    age_years: str | Unset = UNSET,
    trend: GetMarketplaceValuationEstimateTrend | Unset = UNSET,
    top_source_share: int | Unset = UNSET,
) -> Response[Error | MarketplaceValuationEstimate]:
    """A free instant estimate of what an online business might sell for (an estimate, not advice).

     s1014 L69 (docs/1068 Q9). Anonymous; nothing is stored. Every input is typed by the visitor, so
    every input is `declared` (unverified) and verification coverage is `none`. Refusals (422,
    `refusal.marketplaceValuation.<code>`): `noProfit`, `notApplicable` (domains), `assetClass`,
    `profitRange`, `noBand`, `fxUnavailable`, `invalid`. ⛔ Behind the valuation switch, OFF: 404
    `refusal.marketplaceValuation.off` unless the switch is ON or the caller is a signed-in principal of
    a pilot organisation.

    Args:
        locale (str | Unset):
        asset_class (GetMarketplaceValuationEstimateAssetClass):
        monthly_profit_minor (int):
        currency (str | Unset):  Default: 'USD'.
        age_years (str | Unset): Decimal years, 0-100.
        trend (GetMarketplaceValuationEstimateTrend | Unset):
        top_source_share (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceValuationEstimate]
    """

    kwargs = _get_kwargs(
        locale=locale,
        asset_class=asset_class,
        monthly_profit_minor=monthly_profit_minor,
        currency=currency,
        age_years=age_years,
        trend=trend,
        top_source_share=top_source_share,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    asset_class: GetMarketplaceValuationEstimateAssetClass,
    monthly_profit_minor: int,
    currency: str | Unset = "USD",
    age_years: str | Unset = UNSET,
    trend: GetMarketplaceValuationEstimateTrend | Unset = UNSET,
    top_source_share: int | Unset = UNSET,
) -> Error | MarketplaceValuationEstimate | None:
    """A free instant estimate of what an online business might sell for (an estimate, not advice).

     s1014 L69 (docs/1068 Q9). Anonymous; nothing is stored. Every input is typed by the visitor, so
    every input is `declared` (unverified) and verification coverage is `none`. Refusals (422,
    `refusal.marketplaceValuation.<code>`): `noProfit`, `notApplicable` (domains), `assetClass`,
    `profitRange`, `noBand`, `fxUnavailable`, `invalid`. ⛔ Behind the valuation switch, OFF: 404
    `refusal.marketplaceValuation.off` unless the switch is ON or the caller is a signed-in principal of
    a pilot organisation.

    Args:
        locale (str | Unset):
        asset_class (GetMarketplaceValuationEstimateAssetClass):
        monthly_profit_minor (int):
        currency (str | Unset):  Default: 'USD'.
        age_years (str | Unset): Decimal years, 0-100.
        trend (GetMarketplaceValuationEstimateTrend | Unset):
        top_source_share (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceValuationEstimate
    """

    return sync_detailed(
        client=client,
        locale=locale,
        asset_class=asset_class,
        monthly_profit_minor=monthly_profit_minor,
        currency=currency,
        age_years=age_years,
        trend=trend,
        top_source_share=top_source_share,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    asset_class: GetMarketplaceValuationEstimateAssetClass,
    monthly_profit_minor: int,
    currency: str | Unset = "USD",
    age_years: str | Unset = UNSET,
    trend: GetMarketplaceValuationEstimateTrend | Unset = UNSET,
    top_source_share: int | Unset = UNSET,
) -> Response[Error | MarketplaceValuationEstimate]:
    """A free instant estimate of what an online business might sell for (an estimate, not advice).

     s1014 L69 (docs/1068 Q9). Anonymous; nothing is stored. Every input is typed by the visitor, so
    every input is `declared` (unverified) and verification coverage is `none`. Refusals (422,
    `refusal.marketplaceValuation.<code>`): `noProfit`, `notApplicable` (domains), `assetClass`,
    `profitRange`, `noBand`, `fxUnavailable`, `invalid`. ⛔ Behind the valuation switch, OFF: 404
    `refusal.marketplaceValuation.off` unless the switch is ON or the caller is a signed-in principal of
    a pilot organisation.

    Args:
        locale (str | Unset):
        asset_class (GetMarketplaceValuationEstimateAssetClass):
        monthly_profit_minor (int):
        currency (str | Unset):  Default: 'USD'.
        age_years (str | Unset): Decimal years, 0-100.
        trend (GetMarketplaceValuationEstimateTrend | Unset):
        top_source_share (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceValuationEstimate]
    """

    kwargs = _get_kwargs(
        locale=locale,
        asset_class=asset_class,
        monthly_profit_minor=monthly_profit_minor,
        currency=currency,
        age_years=age_years,
        trend=trend,
        top_source_share=top_source_share,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    asset_class: GetMarketplaceValuationEstimateAssetClass,
    monthly_profit_minor: int,
    currency: str | Unset = "USD",
    age_years: str | Unset = UNSET,
    trend: GetMarketplaceValuationEstimateTrend | Unset = UNSET,
    top_source_share: int | Unset = UNSET,
) -> Error | MarketplaceValuationEstimate | None:
    """A free instant estimate of what an online business might sell for (an estimate, not advice).

     s1014 L69 (docs/1068 Q9). Anonymous; nothing is stored. Every input is typed by the visitor, so
    every input is `declared` (unverified) and verification coverage is `none`. Refusals (422,
    `refusal.marketplaceValuation.<code>`): `noProfit`, `notApplicable` (domains), `assetClass`,
    `profitRange`, `noBand`, `fxUnavailable`, `invalid`. ⛔ Behind the valuation switch, OFF: 404
    `refusal.marketplaceValuation.off` unless the switch is ON or the caller is a signed-in principal of
    a pilot organisation.

    Args:
        locale (str | Unset):
        asset_class (GetMarketplaceValuationEstimateAssetClass):
        monthly_profit_minor (int):
        currency (str | Unset):  Default: 'USD'.
        age_years (str | Unset): Decimal years, 0-100.
        trend (GetMarketplaceValuationEstimateTrend | Unset):
        top_source_share (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceValuationEstimate
    """

    return (
        await asyncio_detailed(
            client=client,
            locale=locale,
            asset_class=asset_class,
            monthly_profit_minor=monthly_profit_minor,
            currency=currency,
            age_years=age_years,
            trend=trend,
            top_source_share=top_source_share,
        )
    ).parsed
