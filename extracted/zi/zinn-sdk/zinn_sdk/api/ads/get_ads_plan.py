from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_plan import AdsPlan
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/plan",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsPlan | Error | None:
    if response.status_code == 200:
        response_200 = AdsPlan.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdsPlan | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[AdsPlan | Error]:
    """The organisation's Zinn® Ads plan, what it uses and what it allows.

     Gated on `ads.view`. `source` is `plan` (a `zinn_ads` subscription, the org's own or an ancestor's),
    `staff` or `none` — with `none` no ad account can be connected until a plan is chosen (the Free plan
    is $0). `connections.limit` -1 is unlimited; `connections.used` counts every connection the plan
    pays for (the paying org and its client orgs). `monthly_spend_usd` is the managed ad spend a month
    the plan covers across all those accounts, in whole US dollars, including Extra-spend add-on blocks;
    `managed_spend_usd` is the sum of the monthly ceilings set now (`null` when a ceiling's currency has
    no stored FX rate). `addons` counts the Extra-accounts (+10) and Extra-spend (+$25k) blocks applied.
    `overage.automatic` is the Agency plan: spend above the allowance is billed on the renewal at +$99
    per extra $25k (`overage.blocks`, `overage.usd_minor`), in the subscription's own currency
    (`overage.price_minor`, `overage.block_minor`, `overage.currency`). `click_shield.source` is
    `hosting` when a Zinn® hosting plan includes it free, `addon` when bought, `plan`, `staff` or
    `none`. Plans are bought through the cart like any plan (`listInAppCatalogPlans`,
    `product_line=zinn_ads`).

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsPlan | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> AdsPlan | Error | None:
    """The organisation's Zinn® Ads plan, what it uses and what it allows.

     Gated on `ads.view`. `source` is `plan` (a `zinn_ads` subscription, the org's own or an ancestor's),
    `staff` or `none` — with `none` no ad account can be connected until a plan is chosen (the Free plan
    is $0). `connections.limit` -1 is unlimited; `connections.used` counts every connection the plan
    pays for (the paying org and its client orgs). `monthly_spend_usd` is the managed ad spend a month
    the plan covers across all those accounts, in whole US dollars, including Extra-spend add-on blocks;
    `managed_spend_usd` is the sum of the monthly ceilings set now (`null` when a ceiling's currency has
    no stored FX rate). `addons` counts the Extra-accounts (+10) and Extra-spend (+$25k) blocks applied.
    `overage.automatic` is the Agency plan: spend above the allowance is billed on the renewal at +$99
    per extra $25k (`overage.blocks`, `overage.usd_minor`), in the subscription's own currency
    (`overage.price_minor`, `overage.block_minor`, `overage.currency`). `click_shield.source` is
    `hosting` when a Zinn® hosting plan includes it free, `addon` when bought, `plan`, `staff` or
    `none`. Plans are bought through the cart like any plan (`listInAppCatalogPlans`,
    `product_line=zinn_ads`).

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsPlan | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[AdsPlan | Error]:
    """The organisation's Zinn® Ads plan, what it uses and what it allows.

     Gated on `ads.view`. `source` is `plan` (a `zinn_ads` subscription, the org's own or an ancestor's),
    `staff` or `none` — with `none` no ad account can be connected until a plan is chosen (the Free plan
    is $0). `connections.limit` -1 is unlimited; `connections.used` counts every connection the plan
    pays for (the paying org and its client orgs). `monthly_spend_usd` is the managed ad spend a month
    the plan covers across all those accounts, in whole US dollars, including Extra-spend add-on blocks;
    `managed_spend_usd` is the sum of the monthly ceilings set now (`null` when a ceiling's currency has
    no stored FX rate). `addons` counts the Extra-accounts (+10) and Extra-spend (+$25k) blocks applied.
    `overage.automatic` is the Agency plan: spend above the allowance is billed on the renewal at +$99
    per extra $25k (`overage.blocks`, `overage.usd_minor`), in the subscription's own currency
    (`overage.price_minor`, `overage.block_minor`, `overage.currency`). `click_shield.source` is
    `hosting` when a Zinn® hosting plan includes it free, `addon` when bought, `plan`, `staff` or
    `none`. Plans are bought through the cart like any plan (`listInAppCatalogPlans`,
    `product_line=zinn_ads`).

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsPlan | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> AdsPlan | Error | None:
    """The organisation's Zinn® Ads plan, what it uses and what it allows.

     Gated on `ads.view`. `source` is `plan` (a `zinn_ads` subscription, the org's own or an ancestor's),
    `staff` or `none` — with `none` no ad account can be connected until a plan is chosen (the Free plan
    is $0). `connections.limit` -1 is unlimited; `connections.used` counts every connection the plan
    pays for (the paying org and its client orgs). `monthly_spend_usd` is the managed ad spend a month
    the plan covers across all those accounts, in whole US dollars, including Extra-spend add-on blocks;
    `managed_spend_usd` is the sum of the monthly ceilings set now (`null` when a ceiling's currency has
    no stored FX rate). `addons` counts the Extra-accounts (+10) and Extra-spend (+$25k) blocks applied.
    `overage.automatic` is the Agency plan: spend above the allowance is billed on the renewal at +$99
    per extra $25k (`overage.blocks`, `overage.usd_minor`), in the subscription's own currency
    (`overage.price_minor`, `overage.block_minor`, `overage.currency`). `click_shield.source` is
    `hosting` when a Zinn® hosting plan includes it free, `addon` when bought, `plan`, `staff` or
    `none`. Plans are bought through the cart like any plan (`listInAppCatalogPlans`,
    `product_line=zinn_ads`).

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsPlan | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
