from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_addon_order import PartnerAddonOrder
from ...models.partner_addon_order_create import PartnerAddonOrderCreate
from ...types import UNSET, Response, Unset


def _get_kwargs(
    external_id: str,
    *,
    body: PartnerAddonOrderCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/customers/{external_id}/addon-orders".format(
            external_id=quote(str(external_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerAddonOrder | None:
    if response.status_code == 201:
        response_201 = PartnerAddonOrder.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | PartnerAddonOrder]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerAddonOrderCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | PartnerAddonOrder]:
    """Place an add-on order for one of your customer's existing sites, unpaid.

     The hosting order with the plan taken away, and the same safety properties: priced from our
    catalogue in `currency`, placed `pending_payment`, nothing charged and no payment method touched;
    the customer pays on the hosted page named by `pay_url` (a secret shown only in this response).
    `return_url` and `cancel_url` follow the same allowlist rules. `Idempotency-Key` is **required** — a
    retry returns the same order with a fresh `pay_url`.

    **Site.** `site_id` is one of the customer's sites. Its **product line** decides what may be sold —
    the same rule a hosting order applies to its plan's line, from the same resolver, and the one
    `listCatalogAddons` publishes (`product_lines`, `excluded_product_lines`). Once paid, each add-on is
    created for THAT site and delivered by the same fulfilment a purchase in the customer's dashboard
    uses; `getPartnerAddonOrder` then returns each line's `purchase_id` and `purchase_status`.

    **Refusals** carry a stable `details[0].code`: `site_unknown` (no such site, or not one you can
    reach), `site_not_yours` (it belongs to another customer of yours — a crossed reference on your
    side), `site_unavailable` (being deleted, deleted, or never built), `not_in_good_standing` (the
    customer holds no active hosting to add to), `addons_required`, `too_many_addons`, `addon_unknown`,
    `addon_not_offered` (not sold on this site's product line, or a website slot for a line the customer
    has no plan on), `addon_currency`, `return_url_not_allowed`, `not_linked`. The set is published in
    `getPartnerCapabilities` as `hosting_orders.addon_order_refusal_codes`. There is no per-add-on
    quantity: a repeated code is bought once. Requires `partner.domains`.

    Args:
        external_id (str):
        idempotency_key (UUID | Unset):
        body (PartnerAddonOrderCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerAddonOrder]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        body=body,
        idempotency_key=idempotency_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerAddonOrderCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | PartnerAddonOrder | None:
    """Place an add-on order for one of your customer's existing sites, unpaid.

     The hosting order with the plan taken away, and the same safety properties: priced from our
    catalogue in `currency`, placed `pending_payment`, nothing charged and no payment method touched;
    the customer pays on the hosted page named by `pay_url` (a secret shown only in this response).
    `return_url` and `cancel_url` follow the same allowlist rules. `Idempotency-Key` is **required** — a
    retry returns the same order with a fresh `pay_url`.

    **Site.** `site_id` is one of the customer's sites. Its **product line** decides what may be sold —
    the same rule a hosting order applies to its plan's line, from the same resolver, and the one
    `listCatalogAddons` publishes (`product_lines`, `excluded_product_lines`). Once paid, each add-on is
    created for THAT site and delivered by the same fulfilment a purchase in the customer's dashboard
    uses; `getPartnerAddonOrder` then returns each line's `purchase_id` and `purchase_status`.

    **Refusals** carry a stable `details[0].code`: `site_unknown` (no such site, or not one you can
    reach), `site_not_yours` (it belongs to another customer of yours — a crossed reference on your
    side), `site_unavailable` (being deleted, deleted, or never built), `not_in_good_standing` (the
    customer holds no active hosting to add to), `addons_required`, `too_many_addons`, `addon_unknown`,
    `addon_not_offered` (not sold on this site's product line, or a website slot for a line the customer
    has no plan on), `addon_currency`, `return_url_not_allowed`, `not_linked`. The set is published in
    `getPartnerCapabilities` as `hosting_orders.addon_order_refusal_codes`. There is no per-add-on
    quantity: a repeated code is bought once. Requires `partner.domains`.

    Args:
        external_id (str):
        idempotency_key (UUID | Unset):
        body (PartnerAddonOrderCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerAddonOrder
    """

    return sync_detailed(
        external_id=external_id,
        client=client,
        body=body,
        idempotency_key=idempotency_key,
    ).parsed


async def asyncio_detailed(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerAddonOrderCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | PartnerAddonOrder]:
    """Place an add-on order for one of your customer's existing sites, unpaid.

     The hosting order with the plan taken away, and the same safety properties: priced from our
    catalogue in `currency`, placed `pending_payment`, nothing charged and no payment method touched;
    the customer pays on the hosted page named by `pay_url` (a secret shown only in this response).
    `return_url` and `cancel_url` follow the same allowlist rules. `Idempotency-Key` is **required** — a
    retry returns the same order with a fresh `pay_url`.

    **Site.** `site_id` is one of the customer's sites. Its **product line** decides what may be sold —
    the same rule a hosting order applies to its plan's line, from the same resolver, and the one
    `listCatalogAddons` publishes (`product_lines`, `excluded_product_lines`). Once paid, each add-on is
    created for THAT site and delivered by the same fulfilment a purchase in the customer's dashboard
    uses; `getPartnerAddonOrder` then returns each line's `purchase_id` and `purchase_status`.

    **Refusals** carry a stable `details[0].code`: `site_unknown` (no such site, or not one you can
    reach), `site_not_yours` (it belongs to another customer of yours — a crossed reference on your
    side), `site_unavailable` (being deleted, deleted, or never built), `not_in_good_standing` (the
    customer holds no active hosting to add to), `addons_required`, `too_many_addons`, `addon_unknown`,
    `addon_not_offered` (not sold on this site's product line, or a website slot for a line the customer
    has no plan on), `addon_currency`, `return_url_not_allowed`, `not_linked`. The set is published in
    `getPartnerCapabilities` as `hosting_orders.addon_order_refusal_codes`. There is no per-add-on
    quantity: a repeated code is bought once. Requires `partner.domains`.

    Args:
        external_id (str):
        idempotency_key (UUID | Unset):
        body (PartnerAddonOrderCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerAddonOrder]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        body=body,
        idempotency_key=idempotency_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerAddonOrderCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | PartnerAddonOrder | None:
    """Place an add-on order for one of your customer's existing sites, unpaid.

     The hosting order with the plan taken away, and the same safety properties: priced from our
    catalogue in `currency`, placed `pending_payment`, nothing charged and no payment method touched;
    the customer pays on the hosted page named by `pay_url` (a secret shown only in this response).
    `return_url` and `cancel_url` follow the same allowlist rules. `Idempotency-Key` is **required** — a
    retry returns the same order with a fresh `pay_url`.

    **Site.** `site_id` is one of the customer's sites. Its **product line** decides what may be sold —
    the same rule a hosting order applies to its plan's line, from the same resolver, and the one
    `listCatalogAddons` publishes (`product_lines`, `excluded_product_lines`). Once paid, each add-on is
    created for THAT site and delivered by the same fulfilment a purchase in the customer's dashboard
    uses; `getPartnerAddonOrder` then returns each line's `purchase_id` and `purchase_status`.

    **Refusals** carry a stable `details[0].code`: `site_unknown` (no such site, or not one you can
    reach), `site_not_yours` (it belongs to another customer of yours — a crossed reference on your
    side), `site_unavailable` (being deleted, deleted, or never built), `not_in_good_standing` (the
    customer holds no active hosting to add to), `addons_required`, `too_many_addons`, `addon_unknown`,
    `addon_not_offered` (not sold on this site's product line, or a website slot for a line the customer
    has no plan on), `addon_currency`, `return_url_not_allowed`, `not_linked`. The set is published in
    `getPartnerCapabilities` as `hosting_orders.addon_order_refusal_codes`. There is no per-add-on
    quantity: a repeated code is bought once. Requires `partner.domains`.

    Args:
        external_id (str):
        idempotency_key (UUID | Unset):
        body (PartnerAddonOrderCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerAddonOrder
    """

    return (
        await asyncio_detailed(
            external_id=external_id,
            client=client,
            body=body,
            idempotency_key=idempotency_key,
        )
    ).parsed
