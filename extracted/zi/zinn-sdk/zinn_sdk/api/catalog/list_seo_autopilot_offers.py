from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_autopilot_sale_offer_list import SeoAutopilotSaleOfferList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/catalog/seo-autopilot/offers",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoAutopilotSaleOfferList | None:
    if response.status_code == 200:
        response_200 = SeoAutopilotSaleOfferList.from_dict(response.json())

        return response_200

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoAutopilotSaleOfferList]:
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
) -> Response[Error | SeoAutopilotSaleOfferList]:
    """List the SEO Autopilot plans and packages on sale now, named in one locale.

     The Zinn Hub® contract. Only what a customer can buy right now: the active, public rows of the
    `seo_autopilot` category — the base plans, and the link packages once the measured on-sale gate has
    opened them. A row that is not on sale is absent, never listed with a flag. `name` and `description`
    are in `locale` where we hold a translation and in English otherwise (§2.19, never blank).
    `checkout_url` is the Zinn Digital® checkout for the row with `source=zinnhub`; append `&ref=<your
    order reference>` to attribute the sale. Anonymous, identical for every caller, and cacheable for 10
    minutes.

    Args:
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAutopilotSaleOfferList]
    """

    kwargs = _get_kwargs(
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | SeoAutopilotSaleOfferList | None:
    """List the SEO Autopilot plans and packages on sale now, named in one locale.

     The Zinn Hub® contract. Only what a customer can buy right now: the active, public rows of the
    `seo_autopilot` category — the base plans, and the link packages once the measured on-sale gate has
    opened them. A row that is not on sale is absent, never listed with a flag. `name` and `description`
    are in `locale` where we hold a translation and in English otherwise (§2.19, never blank).
    `checkout_url` is the Zinn Digital® checkout for the row with `source=zinnhub`; append `&ref=<your
    order reference>` to attribute the sale. Anonymous, identical for every caller, and cacheable for 10
    minutes.

    Args:
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAutopilotSaleOfferList
    """

    return sync_detailed(
        client=client,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error | SeoAutopilotSaleOfferList]:
    """List the SEO Autopilot plans and packages on sale now, named in one locale.

     The Zinn Hub® contract. Only what a customer can buy right now: the active, public rows of the
    `seo_autopilot` category — the base plans, and the link packages once the measured on-sale gate has
    opened them. A row that is not on sale is absent, never listed with a flag. `name` and `description`
    are in `locale` where we hold a translation and in English otherwise (§2.19, never blank).
    `checkout_url` is the Zinn Digital® checkout for the row with `source=zinnhub`; append `&ref=<your
    order reference>` to attribute the sale. Anonymous, identical for every caller, and cacheable for 10
    minutes.

    Args:
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAutopilotSaleOfferList]
    """

    kwargs = _get_kwargs(
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | SeoAutopilotSaleOfferList | None:
    """List the SEO Autopilot plans and packages on sale now, named in one locale.

     The Zinn Hub® contract. Only what a customer can buy right now: the active, public rows of the
    `seo_autopilot` category — the base plans, and the link packages once the measured on-sale gate has
    opened them. A row that is not on sale is absent, never listed with a flag. `name` and `description`
    are in `locale` where we hold a translation and in English otherwise (§2.19, never blank).
    `checkout_url` is the Zinn Digital® checkout for the row with `source=zinnhub`; append `&ref=<your
    order reference>` to attribute the sale. Anonymous, identical for every caller, and cacheable for 10
    minutes.

    Args:
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAutopilotSaleOfferList
    """

    return (
        await asyncio_detailed(
            client=client,
            locale=locale,
        )
    ).parsed
