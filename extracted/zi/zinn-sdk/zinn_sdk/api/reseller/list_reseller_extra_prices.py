from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_extra_price_list import ResellerExtraPriceList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    currency: str | Unset = UNSET,
    locale: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["currency"] = currency

    params["locale"] = locale

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/reseller/extra-prices",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResellerExtraPriceList | None:
    if response.status_code == 200:
        response_200 = ResellerExtraPriceList.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ResellerExtraPriceList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
    locale: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerExtraPriceList]:
    """Your SEO and AI product price list — what YOUR clients pay.

     Every SEO data and SEO services product (SEO Autopilot, AI Visibility, SEO tools, guest posts and
    the rest) that you can resell, with Zinn®'s list price, what it costs you after your reseller
    discount, your own price and your margin, all in integer minor units of `currency`. `price_source`
    is `price_list` when the price is yours and `list` when it is still ours. `groups` holds the two
    on/off switches: a group that is off is not offered to your clients at all. Requires
    `reseller.view`.

    Args:
        currency (str | Unset):
        locale (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerExtraPriceList]
    """

    kwargs = _get_kwargs(
        currency=currency,
        locale=locale,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
    locale: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerExtraPriceList | None:
    """Your SEO and AI product price list — what YOUR clients pay.

     Every SEO data and SEO services product (SEO Autopilot, AI Visibility, SEO tools, guest posts and
    the rest) that you can resell, with Zinn®'s list price, what it costs you after your reseller
    discount, your own price and your margin, all in integer minor units of `currency`. `price_source`
    is `price_list` when the price is yours and `list` when it is still ours. `groups` holds the two
    on/off switches: a group that is off is not offered to your clients at all. Requires
    `reseller.view`.

    Args:
        currency (str | Unset):
        locale (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerExtraPriceList
    """

    return sync_detailed(
        client=client,
        currency=currency,
        locale=locale,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
    locale: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerExtraPriceList]:
    """Your SEO and AI product price list — what YOUR clients pay.

     Every SEO data and SEO services product (SEO Autopilot, AI Visibility, SEO tools, guest posts and
    the rest) that you can resell, with Zinn®'s list price, what it costs you after your reseller
    discount, your own price and your margin, all in integer minor units of `currency`. `price_source`
    is `price_list` when the price is yours and `list` when it is still ours. `groups` holds the two
    on/off switches: a group that is off is not offered to your clients at all. Requires
    `reseller.view`.

    Args:
        currency (str | Unset):
        locale (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerExtraPriceList]
    """

    kwargs = _get_kwargs(
        currency=currency,
        locale=locale,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
    locale: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerExtraPriceList | None:
    """Your SEO and AI product price list — what YOUR clients pay.

     Every SEO data and SEO services product (SEO Autopilot, AI Visibility, SEO tools, guest posts and
    the rest) that you can resell, with Zinn®'s list price, what it costs you after your reseller
    discount, your own price and your margin, all in integer minor units of `currency`. `price_source`
    is `price_list` when the price is yours and `list` when it is still ours. `groups` holds the two
    on/off switches: a group that is off is not offered to your clients at all. Requires
    `reseller.view`.

    Args:
        currency (str | Unset):
        locale (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerExtraPriceList
    """

    return (
        await asyncio_detailed(
            client=client,
            currency=currency,
            locale=locale,
            org_id=org_id,
        )
    ).parsed
