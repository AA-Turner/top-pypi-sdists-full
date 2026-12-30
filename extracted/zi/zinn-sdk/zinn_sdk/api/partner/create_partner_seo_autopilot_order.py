from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_seo_autopilot_order import PartnerSeoAutopilotOrder
from ...models.partner_seo_autopilot_order_create import PartnerSeoAutopilotOrderCreate
from ...models.partner_seo_autopilot_order_preview import PartnerSeoAutopilotOrderPreview
from ...types import UNSET, Response, Unset


def _get_kwargs(
    external_id: str,
    *,
    body: PartnerSeoAutopilotOrderCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/customers/{external_id}/seo-autopilot-orders".format(
            external_id=quote(str(external_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerSeoAutopilotOrder | PartnerSeoAutopilotOrder | PartnerSeoAutopilotOrderPreview | None:
    if response.status_code == 200:

        def _parse_response_200(data: object) -> PartnerSeoAutopilotOrder | PartnerSeoAutopilotOrderPreview:
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                response_200_type_0 = PartnerSeoAutopilotOrder.from_dict(data)

                return response_200_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            response_200_type_1 = PartnerSeoAutopilotOrderPreview.from_dict(data)

            return response_200_type_1

        response_200 = _parse_response_200(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = PartnerSeoAutopilotOrder.from_dict(response.json())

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
) -> Response[Error | PartnerSeoAutopilotOrder | PartnerSeoAutopilotOrder | PartnerSeoAutopilotOrderPreview]:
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
    body: PartnerSeoAutopilotOrderCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | PartnerSeoAutopilotOrder | PartnerSeoAutopilotOrder | PartnerSeoAutopilotOrderPreview]:
    """Place an SEO add-on order you sold as merchant of record, settled on your statement.

     For a partner that SELLS our SEO add-ons (link placements, paid site audit) to its own customer as
    merchant of record. The customer is never charged by us and no payment method is touched:
    `settlement` is `partner`, the order is placed paid and a receivable is added to your next statement
    in `currency`, priced from our catalogue. `Idempotency-Key` is **required**: a retry with the same
    key and body returns the same order with `200`; the same key with a different body is `409
    idempotency_key_reused`. A customer flagged as a TEST customer is validated in full and returned
    `cancelled` with `status_reason` `test_customer`: no work, no spend and no receivable.

    **Refusals** (`422`) carry a stable `details[0].code`: `offer_required`, `offer_unknown`,
    `offer_not_on_sale`, `offer_not_sold_here`, `offer_currency`, `currency_invalid`,
    `settlement_unsupported`, `settlement_not_enabled`, `brand_required`, `brand_field_invalid`,
    `brand_website_invalid`, `target_required`, `target_url_invalid`, `target_not_on_brand_site`,
    `anchor_too_long`, `notes_too_long`, `buyer_ref_invalid`, `business_required`,
    `business_field_invalid`, `business_field_unknown` (Local Listings packs, `details[0].field` =
    `business.<name>`), `not_linked`; a missing `Idempotency-Key` is refused too. Status changes are
    published on `/v1/partner/events` as `seo_order.<status>`, one event per status (served from
    2026-12-14). Requires `partner.seo_autopilot`.

    **AI site fixes** (`seo_fix_pack_small`, `seo_fix_pack_full`, `ai_site_speedup`, (g)): our AI
    changes the files of a site WE host, so the order needs `consent_site_changes: true` (the buyer
    ticked "Let our AI change my site's files (we back up every file first and undo any change that
    breaks the site)"); the optional `consent_text_version` and `consent_at` are stored with the order
    as its audit record. The site is `target.url`'s host when given (it must be on `brand.website`),
    else `brand.website`'s, and it must be a site in this customer's account with us. Their own
    refusals: `consent_required`, `consent_field_invalid`, `site_not_connected` (no site on that host in
    this customer's account with us), `site_not_active` (suspended, restricted or still being built),
    `site_not_supported` (its hosting cannot take AI fixes). They are open to every customer while the
    `ZINN_PARTNER_SITE_FIX_OPEN` switch is on (on since 2026-12-16); when it is off they answer
    `offer_not_sold_here` to every customer but a TEST customer (whose orders are never fulfilled nor
    billed).

    **`validate_only: true`** runs every check (no `Idempotency-Key` needed) and answers `200` with what
    would be placed (`PartnerSeoAutopilotOrderPreview`): nothing is placed, nothing reaches your
    statement.

    Args:
        external_id (str):
        idempotency_key (UUID | Unset):
        body (PartnerSeoAutopilotOrderCreate): An SEO add-on you sold as merchant of record.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerSeoAutopilotOrder | PartnerSeoAutopilotOrder | PartnerSeoAutopilotOrderPreview]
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
    body: PartnerSeoAutopilotOrderCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | PartnerSeoAutopilotOrder | PartnerSeoAutopilotOrder | PartnerSeoAutopilotOrderPreview | None:
    """Place an SEO add-on order you sold as merchant of record, settled on your statement.

     For a partner that SELLS our SEO add-ons (link placements, paid site audit) to its own customer as
    merchant of record. The customer is never charged by us and no payment method is touched:
    `settlement` is `partner`, the order is placed paid and a receivable is added to your next statement
    in `currency`, priced from our catalogue. `Idempotency-Key` is **required**: a retry with the same
    key and body returns the same order with `200`; the same key with a different body is `409
    idempotency_key_reused`. A customer flagged as a TEST customer is validated in full and returned
    `cancelled` with `status_reason` `test_customer`: no work, no spend and no receivable.

    **Refusals** (`422`) carry a stable `details[0].code`: `offer_required`, `offer_unknown`,
    `offer_not_on_sale`, `offer_not_sold_here`, `offer_currency`, `currency_invalid`,
    `settlement_unsupported`, `settlement_not_enabled`, `brand_required`, `brand_field_invalid`,
    `brand_website_invalid`, `target_required`, `target_url_invalid`, `target_not_on_brand_site`,
    `anchor_too_long`, `notes_too_long`, `buyer_ref_invalid`, `business_required`,
    `business_field_invalid`, `business_field_unknown` (Local Listings packs, `details[0].field` =
    `business.<name>`), `not_linked`; a missing `Idempotency-Key` is refused too. Status changes are
    published on `/v1/partner/events` as `seo_order.<status>`, one event per status (served from
    2026-12-14). Requires `partner.seo_autopilot`.

    **AI site fixes** (`seo_fix_pack_small`, `seo_fix_pack_full`, `ai_site_speedup`, (g)): our AI
    changes the files of a site WE host, so the order needs `consent_site_changes: true` (the buyer
    ticked "Let our AI change my site's files (we back up every file first and undo any change that
    breaks the site)"); the optional `consent_text_version` and `consent_at` are stored with the order
    as its audit record. The site is `target.url`'s host when given (it must be on `brand.website`),
    else `brand.website`'s, and it must be a site in this customer's account with us. Their own
    refusals: `consent_required`, `consent_field_invalid`, `site_not_connected` (no site on that host in
    this customer's account with us), `site_not_active` (suspended, restricted or still being built),
    `site_not_supported` (its hosting cannot take AI fixes). They are open to every customer while the
    `ZINN_PARTNER_SITE_FIX_OPEN` switch is on (on since 2026-12-16); when it is off they answer
    `offer_not_sold_here` to every customer but a TEST customer (whose orders are never fulfilled nor
    billed).

    **`validate_only: true`** runs every check (no `Idempotency-Key` needed) and answers `200` with what
    would be placed (`PartnerSeoAutopilotOrderPreview`): nothing is placed, nothing reaches your
    statement.

    Args:
        external_id (str):
        idempotency_key (UUID | Unset):
        body (PartnerSeoAutopilotOrderCreate): An SEO add-on you sold as merchant of record.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerSeoAutopilotOrder | PartnerSeoAutopilotOrder | PartnerSeoAutopilotOrderPreview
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
    body: PartnerSeoAutopilotOrderCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | PartnerSeoAutopilotOrder | PartnerSeoAutopilotOrder | PartnerSeoAutopilotOrderPreview]:
    """Place an SEO add-on order you sold as merchant of record, settled on your statement.

     For a partner that SELLS our SEO add-ons (link placements, paid site audit) to its own customer as
    merchant of record. The customer is never charged by us and no payment method is touched:
    `settlement` is `partner`, the order is placed paid and a receivable is added to your next statement
    in `currency`, priced from our catalogue. `Idempotency-Key` is **required**: a retry with the same
    key and body returns the same order with `200`; the same key with a different body is `409
    idempotency_key_reused`. A customer flagged as a TEST customer is validated in full and returned
    `cancelled` with `status_reason` `test_customer`: no work, no spend and no receivable.

    **Refusals** (`422`) carry a stable `details[0].code`: `offer_required`, `offer_unknown`,
    `offer_not_on_sale`, `offer_not_sold_here`, `offer_currency`, `currency_invalid`,
    `settlement_unsupported`, `settlement_not_enabled`, `brand_required`, `brand_field_invalid`,
    `brand_website_invalid`, `target_required`, `target_url_invalid`, `target_not_on_brand_site`,
    `anchor_too_long`, `notes_too_long`, `buyer_ref_invalid`, `business_required`,
    `business_field_invalid`, `business_field_unknown` (Local Listings packs, `details[0].field` =
    `business.<name>`), `not_linked`; a missing `Idempotency-Key` is refused too. Status changes are
    published on `/v1/partner/events` as `seo_order.<status>`, one event per status (served from
    2026-12-14). Requires `partner.seo_autopilot`.

    **AI site fixes** (`seo_fix_pack_small`, `seo_fix_pack_full`, `ai_site_speedup`, (g)): our AI
    changes the files of a site WE host, so the order needs `consent_site_changes: true` (the buyer
    ticked "Let our AI change my site's files (we back up every file first and undo any change that
    breaks the site)"); the optional `consent_text_version` and `consent_at` are stored with the order
    as its audit record. The site is `target.url`'s host when given (it must be on `brand.website`),
    else `brand.website`'s, and it must be a site in this customer's account with us. Their own
    refusals: `consent_required`, `consent_field_invalid`, `site_not_connected` (no site on that host in
    this customer's account with us), `site_not_active` (suspended, restricted or still being built),
    `site_not_supported` (its hosting cannot take AI fixes). They are open to every customer while the
    `ZINN_PARTNER_SITE_FIX_OPEN` switch is on (on since 2026-12-16); when it is off they answer
    `offer_not_sold_here` to every customer but a TEST customer (whose orders are never fulfilled nor
    billed).

    **`validate_only: true`** runs every check (no `Idempotency-Key` needed) and answers `200` with what
    would be placed (`PartnerSeoAutopilotOrderPreview`): nothing is placed, nothing reaches your
    statement.

    Args:
        external_id (str):
        idempotency_key (UUID | Unset):
        body (PartnerSeoAutopilotOrderCreate): An SEO add-on you sold as merchant of record.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerSeoAutopilotOrder | PartnerSeoAutopilotOrder | PartnerSeoAutopilotOrderPreview]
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
    body: PartnerSeoAutopilotOrderCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | PartnerSeoAutopilotOrder | PartnerSeoAutopilotOrder | PartnerSeoAutopilotOrderPreview | None:
    """Place an SEO add-on order you sold as merchant of record, settled on your statement.

     For a partner that SELLS our SEO add-ons (link placements, paid site audit) to its own customer as
    merchant of record. The customer is never charged by us and no payment method is touched:
    `settlement` is `partner`, the order is placed paid and a receivable is added to your next statement
    in `currency`, priced from our catalogue. `Idempotency-Key` is **required**: a retry with the same
    key and body returns the same order with `200`; the same key with a different body is `409
    idempotency_key_reused`. A customer flagged as a TEST customer is validated in full and returned
    `cancelled` with `status_reason` `test_customer`: no work, no spend and no receivable.

    **Refusals** (`422`) carry a stable `details[0].code`: `offer_required`, `offer_unknown`,
    `offer_not_on_sale`, `offer_not_sold_here`, `offer_currency`, `currency_invalid`,
    `settlement_unsupported`, `settlement_not_enabled`, `brand_required`, `brand_field_invalid`,
    `brand_website_invalid`, `target_required`, `target_url_invalid`, `target_not_on_brand_site`,
    `anchor_too_long`, `notes_too_long`, `buyer_ref_invalid`, `business_required`,
    `business_field_invalid`, `business_field_unknown` (Local Listings packs, `details[0].field` =
    `business.<name>`), `not_linked`; a missing `Idempotency-Key` is refused too. Status changes are
    published on `/v1/partner/events` as `seo_order.<status>`, one event per status (served from
    2026-12-14). Requires `partner.seo_autopilot`.

    **AI site fixes** (`seo_fix_pack_small`, `seo_fix_pack_full`, `ai_site_speedup`, (g)): our AI
    changes the files of a site WE host, so the order needs `consent_site_changes: true` (the buyer
    ticked "Let our AI change my site's files (we back up every file first and undo any change that
    breaks the site)"); the optional `consent_text_version` and `consent_at` are stored with the order
    as its audit record. The site is `target.url`'s host when given (it must be on `brand.website`),
    else `brand.website`'s, and it must be a site in this customer's account with us. Their own
    refusals: `consent_required`, `consent_field_invalid`, `site_not_connected` (no site on that host in
    this customer's account with us), `site_not_active` (suspended, restricted or still being built),
    `site_not_supported` (its hosting cannot take AI fixes). They are open to every customer while the
    `ZINN_PARTNER_SITE_FIX_OPEN` switch is on (on since 2026-12-16); when it is off they answer
    `offer_not_sold_here` to every customer but a TEST customer (whose orders are never fulfilled nor
    billed).

    **`validate_only: true`** runs every check (no `Idempotency-Key` needed) and answers `200` with what
    would be placed (`PartnerSeoAutopilotOrderPreview`): nothing is placed, nothing reaches your
    statement.

    Args:
        external_id (str):
        idempotency_key (UUID | Unset):
        body (PartnerSeoAutopilotOrderCreate): An SEO add-on you sold as merchant of record.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerSeoAutopilotOrder | PartnerSeoAutopilotOrder | PartnerSeoAutopilotOrderPreview
    """

    return (
        await asyncio_detailed(
            external_id=external_id,
            client=client,
            body=body,
            idempotency_key=idempotency_key,
        )
    ).parsed
