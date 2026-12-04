from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.catalog_plan_list import CatalogPlanList
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    product_line: str | Unset = UNSET,
    currency: str | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["product_line"] = product_line

    params["currency"] = currency

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/catalog/app/plans",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CatalogPlanList | Error | None:
    if response.status_code == 200:
        response_200 = CatalogPlanList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
) -> Response[CatalogPlanList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
    currency: str | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Response[CatalogPlanList | Error]:
    """List the plans a signed-in customer may buy, including unadvertised ones.

     Identical to `listCatalogPlans` — same shape, same multi-currency `prices` array, same
    `plan_version_id` purchase path — plus the plans on **in-app-only** lines.

    This is the endpoint the dashboard reads to offer email on an external domain. The purchase path is
    unchanged: `POST /v1/carts` → `POST /v1/carts/{cartId}/lines` with `{kind: hosting_plan,
    plan_version_id, metadata: {interval}}` → checkout.

    The plans on the `seo_services` line are omitted while the staff launch switch `seo_services_sale`
    ("SEO services open for sale") is off for the caller's organisation (it ships off), and naming the
    line in `product_line` then yields an empty list. Adding one of those plans to a cart, or checking
    one out, is refused with the refusal key `refusal.certificates.sale` while the switch is off.

    ⛔ The in-app-only exclusion on the public endpoint is applied **even when `product_line` names the
    hidden line** — naming a thing is not authorisation to see it, and that parameter arrives from an
    untrusted query string.

    **A reseller's client is quoted the reseller's prices** — the reseller's own price for the plan
    where they set one, otherwise list plus their default markup — which is exactly what the cart
    charges. The public `listCatalogPlans` never does this: it is anonymous and shared-cached. The
    dashboard's checkout reads this endpoint for that reason.

    **A reseller's client is never offered OUR `reseller` line** (X1214): its plans are omitted for an
    organisation that buys through an active reseller programme, whatever that reseller switched on, and
    naming the line in `product_line` yields an empty list. An organisation running its own active
    reseller programme (a sub-reseller) and a direct customer still see them; every other line is
    unchanged. Adding one of those plans to a cart, or starting its trial (`POST /v1/trials`), is
    refused with `refusal.cart.planNotFromProvider`, and `GET /v1/trials/lines` omits the line.

    Args:
        product_line (str | Unset):
        currency (str | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CatalogPlanList | Error]
    """

    kwargs = _get_kwargs(
        product_line=product_line,
        currency=currency,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
    currency: str | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> CatalogPlanList | Error | None:
    """List the plans a signed-in customer may buy, including unadvertised ones.

     Identical to `listCatalogPlans` — same shape, same multi-currency `prices` array, same
    `plan_version_id` purchase path — plus the plans on **in-app-only** lines.

    This is the endpoint the dashboard reads to offer email on an external domain. The purchase path is
    unchanged: `POST /v1/carts` → `POST /v1/carts/{cartId}/lines` with `{kind: hosting_plan,
    plan_version_id, metadata: {interval}}` → checkout.

    The plans on the `seo_services` line are omitted while the staff launch switch `seo_services_sale`
    ("SEO services open for sale") is off for the caller's organisation (it ships off), and naming the
    line in `product_line` then yields an empty list. Adding one of those plans to a cart, or checking
    one out, is refused with the refusal key `refusal.certificates.sale` while the switch is off.

    ⛔ The in-app-only exclusion on the public endpoint is applied **even when `product_line` names the
    hidden line** — naming a thing is not authorisation to see it, and that parameter arrives from an
    untrusted query string.

    **A reseller's client is quoted the reseller's prices** — the reseller's own price for the plan
    where they set one, otherwise list plus their default markup — which is exactly what the cart
    charges. The public `listCatalogPlans` never does this: it is anonymous and shared-cached. The
    dashboard's checkout reads this endpoint for that reason.

    **A reseller's client is never offered OUR `reseller` line** (X1214): its plans are omitted for an
    organisation that buys through an active reseller programme, whatever that reseller switched on, and
    naming the line in `product_line` yields an empty list. An organisation running its own active
    reseller programme (a sub-reseller) and a direct customer still see them; every other line is
    unchanged. Adding one of those plans to a cart, or starting its trial (`POST /v1/trials`), is
    refused with `refusal.cart.planNotFromProvider`, and `GET /v1/trials/lines` omits the line.

    Args:
        product_line (str | Unset):
        currency (str | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CatalogPlanList | Error
    """

    return sync_detailed(
        client=client,
        product_line=product_line,
        currency=currency,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
    currency: str | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Response[CatalogPlanList | Error]:
    """List the plans a signed-in customer may buy, including unadvertised ones.

     Identical to `listCatalogPlans` — same shape, same multi-currency `prices` array, same
    `plan_version_id` purchase path — plus the plans on **in-app-only** lines.

    This is the endpoint the dashboard reads to offer email on an external domain. The purchase path is
    unchanged: `POST /v1/carts` → `POST /v1/carts/{cartId}/lines` with `{kind: hosting_plan,
    plan_version_id, metadata: {interval}}` → checkout.

    The plans on the `seo_services` line are omitted while the staff launch switch `seo_services_sale`
    ("SEO services open for sale") is off for the caller's organisation (it ships off), and naming the
    line in `product_line` then yields an empty list. Adding one of those plans to a cart, or checking
    one out, is refused with the refusal key `refusal.certificates.sale` while the switch is off.

    ⛔ The in-app-only exclusion on the public endpoint is applied **even when `product_line` names the
    hidden line** — naming a thing is not authorisation to see it, and that parameter arrives from an
    untrusted query string.

    **A reseller's client is quoted the reseller's prices** — the reseller's own price for the plan
    where they set one, otherwise list plus their default markup — which is exactly what the cart
    charges. The public `listCatalogPlans` never does this: it is anonymous and shared-cached. The
    dashboard's checkout reads this endpoint for that reason.

    **A reseller's client is never offered OUR `reseller` line** (X1214): its plans are omitted for an
    organisation that buys through an active reseller programme, whatever that reseller switched on, and
    naming the line in `product_line` yields an empty list. An organisation running its own active
    reseller programme (a sub-reseller) and a direct customer still see them; every other line is
    unchanged. Adding one of those plans to a cart, or starting its trial (`POST /v1/trials`), is
    refused with `refusal.cart.planNotFromProvider`, and `GET /v1/trials/lines` omits the line.

    Args:
        product_line (str | Unset):
        currency (str | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CatalogPlanList | Error]
    """

    kwargs = _get_kwargs(
        product_line=product_line,
        currency=currency,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
    currency: str | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> CatalogPlanList | Error | None:
    """List the plans a signed-in customer may buy, including unadvertised ones.

     Identical to `listCatalogPlans` — same shape, same multi-currency `prices` array, same
    `plan_version_id` purchase path — plus the plans on **in-app-only** lines.

    This is the endpoint the dashboard reads to offer email on an external domain. The purchase path is
    unchanged: `POST /v1/carts` → `POST /v1/carts/{cartId}/lines` with `{kind: hosting_plan,
    plan_version_id, metadata: {interval}}` → checkout.

    The plans on the `seo_services` line are omitted while the staff launch switch `seo_services_sale`
    ("SEO services open for sale") is off for the caller's organisation (it ships off), and naming the
    line in `product_line` then yields an empty list. Adding one of those plans to a cart, or checking
    one out, is refused with the refusal key `refusal.certificates.sale` while the switch is off.

    ⛔ The in-app-only exclusion on the public endpoint is applied **even when `product_line` names the
    hidden line** — naming a thing is not authorisation to see it, and that parameter arrives from an
    untrusted query string.

    **A reseller's client is quoted the reseller's prices** — the reseller's own price for the plan
    where they set one, otherwise list plus their default markup — which is exactly what the cart
    charges. The public `listCatalogPlans` never does this: it is anonymous and shared-cached. The
    dashboard's checkout reads this endpoint for that reason.

    **A reseller's client is never offered OUR `reseller` line** (X1214): its plans are omitted for an
    organisation that buys through an active reseller programme, whatever that reseller switched on, and
    naming the line in `product_line` yields an empty list. An organisation running its own active
    reseller programme (a sub-reseller) and a direct customer still see them; every other line is
    unchanged. Adding one of those plans to a cart, or starting its trial (`POST /v1/trials`), is
    refused with `refusal.cart.planNotFromProvider`, and `GET /v1/trials/lines` omits the line.

    Args:
        product_line (str | Unset):
        currency (str | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CatalogPlanList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            product_line=product_line,
            currency=currency,
            locale=locale,
        )
    ).parsed
