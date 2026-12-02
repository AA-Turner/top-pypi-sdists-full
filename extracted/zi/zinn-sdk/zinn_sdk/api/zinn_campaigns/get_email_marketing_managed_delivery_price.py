from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_email_marketing_managed_delivery_price_response_200 import (
    GetEmailMarketingManagedDeliveryPriceResponse200,
)
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    if_none_match: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(if_none_match, Unset):
        headers["If-None-Match"] = str(if_none_match)

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/email-marketing/managed-delivery/price",
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | Error | GetEmailMarketingManagedDeliveryPriceResponse200 | None:
    if response.status_code == 200:
        response_200 = GetEmailMarketingManagedDeliveryPriceResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 304:
        response_304 = cast(Any, None)
        return response_304

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | Error | GetEmailMarketingManagedDeliveryPriceResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error | GetEmailMarketingManagedDeliveryPriceResponse200]:
    """The public price of Zinn® managed e-mail delivery.

     **Public** reference data (no auth, no tenant scope), for the server-rendered marketing pages.
    `price_usd_micros_per_1000` is the live row the send charges with
    (`CampaignsSettings.managed_delivery_price_usd_micros_per_1000`, metered from prepaid credit), never
    a typed copy. `data_locations` lists only the locations whose delivery provider is configured today
    (`global` = the Telnyx route, `eu` = Amazon SES eu-west-1), so a page never offers the EU location
    before it exists. `dedicated_ip_price_usd_minor_per_month` is the `campaigns_dedicated_ip` Extra.
    Cacheable exactly like `listCatalogPlans` (strong `ETag` + `max-age=60`). `docs/1052` §10 F47/F48.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | GetEmailMarketingManagedDeliveryPriceResponse200]
    """

    kwargs = _get_kwargs(
        if_none_match=if_none_match,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    if_none_match: str | Unset = UNSET,
) -> Any | Error | GetEmailMarketingManagedDeliveryPriceResponse200 | None:
    """The public price of Zinn® managed e-mail delivery.

     **Public** reference data (no auth, no tenant scope), for the server-rendered marketing pages.
    `price_usd_micros_per_1000` is the live row the send charges with
    (`CampaignsSettings.managed_delivery_price_usd_micros_per_1000`, metered from prepaid credit), never
    a typed copy. `data_locations` lists only the locations whose delivery provider is configured today
    (`global` = the Telnyx route, `eu` = Amazon SES eu-west-1), so a page never offers the EU location
    before it exists. `dedicated_ip_price_usd_minor_per_month` is the `campaigns_dedicated_ip` Extra.
    Cacheable exactly like `listCatalogPlans` (strong `ETag` + `max-age=60`). `docs/1052` §10 F47/F48.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | GetEmailMarketingManagedDeliveryPriceResponse200
    """

    return sync_detailed(
        client=client,
        if_none_match=if_none_match,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error | GetEmailMarketingManagedDeliveryPriceResponse200]:
    """The public price of Zinn® managed e-mail delivery.

     **Public** reference data (no auth, no tenant scope), for the server-rendered marketing pages.
    `price_usd_micros_per_1000` is the live row the send charges with
    (`CampaignsSettings.managed_delivery_price_usd_micros_per_1000`, metered from prepaid credit), never
    a typed copy. `data_locations` lists only the locations whose delivery provider is configured today
    (`global` = the Telnyx route, `eu` = Amazon SES eu-west-1), so a page never offers the EU location
    before it exists. `dedicated_ip_price_usd_minor_per_month` is the `campaigns_dedicated_ip` Extra.
    Cacheable exactly like `listCatalogPlans` (strong `ETag` + `max-age=60`). `docs/1052` §10 F47/F48.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | GetEmailMarketingManagedDeliveryPriceResponse200]
    """

    kwargs = _get_kwargs(
        if_none_match=if_none_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    if_none_match: str | Unset = UNSET,
) -> Any | Error | GetEmailMarketingManagedDeliveryPriceResponse200 | None:
    """The public price of Zinn® managed e-mail delivery.

     **Public** reference data (no auth, no tenant scope), for the server-rendered marketing pages.
    `price_usd_micros_per_1000` is the live row the send charges with
    (`CampaignsSettings.managed_delivery_price_usd_micros_per_1000`, metered from prepaid credit), never
    a typed copy. `data_locations` lists only the locations whose delivery provider is configured today
    (`global` = the Telnyx route, `eu` = Amazon SES eu-west-1), so a page never offers the EU location
    before it exists. `dedicated_ip_price_usd_minor_per_month` is the `campaigns_dedicated_ip` Extra.
    Cacheable exactly like `listCatalogPlans` (strong `ETag` + `max-age=60`). `docs/1052` §10 F47/F48.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | GetEmailMarketingManagedDeliveryPriceResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            if_none_match=if_none_match,
        )
    ).parsed
