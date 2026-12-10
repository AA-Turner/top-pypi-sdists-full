from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_hosting_order import PartnerHostingOrder
from ...models.partner_hosting_order_create import PartnerHostingOrderCreate
from ...types import UNSET, Response, Unset


def _get_kwargs(
    external_id: str,
    *,
    body: PartnerHostingOrderCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/customers/{external_id}/hosting-orders".format(
            external_id=quote(str(external_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerHostingOrder | None:
    if response.status_code == 201:
        response_201 = PartnerHostingOrder.from_dict(response.json())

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
) -> Response[Error | PartnerHostingOrder]:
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
    body: PartnerHostingOrderCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | PartnerHostingOrder]:
    """Place a hosting order for one of your customers, unpaid.

     The hosting twin of `createPartnerDomainOrder`, with the same safety properties: the order is priced
    from our catalogue and placed `pending_payment`, nothing is charged and no payment method is
    touched, and the customer pays on the hosted page named by `pay_url` (a secret shown only in this
    response, alive 24 hours). `return_url` and `cancel_url` follow the same allowlist rules.
    `Idempotency-Key` is **required** — a retry returns the same order with a fresh `pay_url`.

    **Plan and term.** Name the plan by `plan_code` (or `plan_version_id`) from `listInAppCatalogPlans`.
    `term_months` is 1, 3, 6 or 12 on every plan, and what it costs is one rule: a **published interval
    that covers the term wins** (12 months on a plan with an `annual` price is that price), otherwise
    the term is **N months of the monthly price, with no discount** — the same arithmetic a prepayment
    on an existing subscription uses. A plan we hold no price for in `currency` is a `422` with
    `details[0].code = term_not_priced`; we never convert. Prices are per currency: the order is priced
    in `currency`, never in the first entry of a plan's `prices` array.

    A prepaid term (3, 6, or 12 where no annual price exists) is charged in full here and delivered as
    the subscription's first period plus a prepayment covering the rest, so the customer's RENEWAL price
    stays the monthly one. Every line carries its own `term_months` and `currency` so a partner can
    reconcile the charge against the quote it showed.

    **Site.** `site` names the site to create once the order is PAID: order fulfilment creates it in the
    customer's organization on the subscription this order buys, with the chosen application, and
    `getPartnerHostingOrder` then returns its id. The hostname, application, stack and region are all
    checked before anything is placed. **`site` may be omitted entirely** (sell the plan now, add the
    site later) and **`site.domain` may be omitted** — we mint a temporary address on our own preview
    domain, return it as `site.domain` with `temporary_domain: true`, and build the site on it, so a
    customer can start before their own domain points at us. Your key never gains `sites.manage` or
    `billing.payment.manage` in the customer's organization.

    **Add-ons.** `addons` carries codes from `listCatalogAddons`; each must be sold on the plan's
    product line and priced in `currency`. Refusals carry a stable `details[0].code` (`plan_unknown`,
    `plan_not_hosting`, `plan_not_fulfillable`, `term_not_priced`, `term_unknown`, `app_required`,
    `app_unknown`, `region_unknown`, `region_unavailable`, `site_domain_taken`, `addon_unknown`,
    `addon_not_offered`, `addon_currency`, `return_url_not_allowed`, `not_linked`).

    **`plan_not_fulfillable`**: the plan's deploy target has no usable provisioning connection right
    now, so a paid order could not be built — refused before any order exists. It clears itself when the
    plan can be provisioned again.

    **Card-free trial (`trial: true`, `hosting_orders.version` 5).** Starts the SAME card-free, never-
    billed trial a direct sign-up gets, on a plan whose `hosting_orders.trial.plans[].trial_days` is
    above 0 (open your trial choice on `hosting_orders.trial.served`). The order is priced at **0**,
    settles at once with no payment step (the response carries **no** `pay_url`), and fulfilment starts
    the trial and builds the `site`, if one was named. The trial is never converted and never charged
    automatically: at `trial.ends_at` the customer is told it ended, at `trial.cutoff_at` the trial ends
    and its site is suspended, and nothing is ever billed. To keep the site, the customer subscribes —
    you place an ordinary paid order for `trial.subscribe.plan_code` with **no** `site` and send them
    its `pay_url`; once paid, the trial converts and its site is moved onto the paid plan (and resumed
    if it had been suspended). That works before `ends_at`, during the grace window and after
    `cutoff_at`. Eligibility is the direct rule — **one trial per customer, ever** — plus: no add-ons on
    a trial order, and no trial on a product line the customer already pays for. Refusals:
    `trial_not_offered`, `trial_already_used`, `trial_already_subscribed`, `trial_addons`, `trial_limit`
    (a per-partner daily ceiling on new trials; retry tomorrow), `trial_domain_used` (the `site.domain`
    — or its www/apex twin, in any case — has already had a trial on any account). A paid order may name
    the trial it converts in `trial_id`; see that field for `trial_subscribe_other_line` and
    `trial_not_convertible`.

    **Checkout refusals always carry a code and checkout's own sentence** (2026-10-20). A refusal raised
    while placing is answered 422 with `details[0].code` and its customer-readable `message`:
    `billing_country_required` (with `field: billing_country`: send the country the customer is billed
    in), `registrant_required`, `availability_stale`, otherwise `order_not_placed` with checkout's own
    reason - never a generic sentence without a code.

    **Several plans (`hosting_orders.version` 7, ADR 0036).** A customer may hold ANY number of plan
    subscriptions, on any product line and several on the same one; a paid order ADDS a plan and never
    cancels or supersedes another. To change a plan instead, name the one it replaces in
    `replaces_subscription_id` (see that field); nothing else replaces anything. **`region_unknown` /
    `region_unavailable`**: `region` (top level or on `site`) is not a data centre we run, or is one
    with no box able to take this plan's site today. A region is never accepted and ignored; omit it for
    our default location, and read `getPartnerCapabilities` for the ones an order is accepted for.

    `lines` are in a fixed order: the plan line first, then the add-ons. Requires `partner.domains`.

    Args:
        external_id (str):
        idempotency_key (UUID | Unset):
        body (PartnerHostingOrderCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerHostingOrder]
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
    body: PartnerHostingOrderCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | PartnerHostingOrder | None:
    """Place a hosting order for one of your customers, unpaid.

     The hosting twin of `createPartnerDomainOrder`, with the same safety properties: the order is priced
    from our catalogue and placed `pending_payment`, nothing is charged and no payment method is
    touched, and the customer pays on the hosted page named by `pay_url` (a secret shown only in this
    response, alive 24 hours). `return_url` and `cancel_url` follow the same allowlist rules.
    `Idempotency-Key` is **required** — a retry returns the same order with a fresh `pay_url`.

    **Plan and term.** Name the plan by `plan_code` (or `plan_version_id`) from `listInAppCatalogPlans`.
    `term_months` is 1, 3, 6 or 12 on every plan, and what it costs is one rule: a **published interval
    that covers the term wins** (12 months on a plan with an `annual` price is that price), otherwise
    the term is **N months of the monthly price, with no discount** — the same arithmetic a prepayment
    on an existing subscription uses. A plan we hold no price for in `currency` is a `422` with
    `details[0].code = term_not_priced`; we never convert. Prices are per currency: the order is priced
    in `currency`, never in the first entry of a plan's `prices` array.

    A prepaid term (3, 6, or 12 where no annual price exists) is charged in full here and delivered as
    the subscription's first period plus a prepayment covering the rest, so the customer's RENEWAL price
    stays the monthly one. Every line carries its own `term_months` and `currency` so a partner can
    reconcile the charge against the quote it showed.

    **Site.** `site` names the site to create once the order is PAID: order fulfilment creates it in the
    customer's organization on the subscription this order buys, with the chosen application, and
    `getPartnerHostingOrder` then returns its id. The hostname, application, stack and region are all
    checked before anything is placed. **`site` may be omitted entirely** (sell the plan now, add the
    site later) and **`site.domain` may be omitted** — we mint a temporary address on our own preview
    domain, return it as `site.domain` with `temporary_domain: true`, and build the site on it, so a
    customer can start before their own domain points at us. Your key never gains `sites.manage` or
    `billing.payment.manage` in the customer's organization.

    **Add-ons.** `addons` carries codes from `listCatalogAddons`; each must be sold on the plan's
    product line and priced in `currency`. Refusals carry a stable `details[0].code` (`plan_unknown`,
    `plan_not_hosting`, `plan_not_fulfillable`, `term_not_priced`, `term_unknown`, `app_required`,
    `app_unknown`, `region_unknown`, `region_unavailable`, `site_domain_taken`, `addon_unknown`,
    `addon_not_offered`, `addon_currency`, `return_url_not_allowed`, `not_linked`).

    **`plan_not_fulfillable`**: the plan's deploy target has no usable provisioning connection right
    now, so a paid order could not be built — refused before any order exists. It clears itself when the
    plan can be provisioned again.

    **Card-free trial (`trial: true`, `hosting_orders.version` 5).** Starts the SAME card-free, never-
    billed trial a direct sign-up gets, on a plan whose `hosting_orders.trial.plans[].trial_days` is
    above 0 (open your trial choice on `hosting_orders.trial.served`). The order is priced at **0**,
    settles at once with no payment step (the response carries **no** `pay_url`), and fulfilment starts
    the trial and builds the `site`, if one was named. The trial is never converted and never charged
    automatically: at `trial.ends_at` the customer is told it ended, at `trial.cutoff_at` the trial ends
    and its site is suspended, and nothing is ever billed. To keep the site, the customer subscribes —
    you place an ordinary paid order for `trial.subscribe.plan_code` with **no** `site` and send them
    its `pay_url`; once paid, the trial converts and its site is moved onto the paid plan (and resumed
    if it had been suspended). That works before `ends_at`, during the grace window and after
    `cutoff_at`. Eligibility is the direct rule — **one trial per customer, ever** — plus: no add-ons on
    a trial order, and no trial on a product line the customer already pays for. Refusals:
    `trial_not_offered`, `trial_already_used`, `trial_already_subscribed`, `trial_addons`, `trial_limit`
    (a per-partner daily ceiling on new trials; retry tomorrow), `trial_domain_used` (the `site.domain`
    — or its www/apex twin, in any case — has already had a trial on any account). A paid order may name
    the trial it converts in `trial_id`; see that field for `trial_subscribe_other_line` and
    `trial_not_convertible`.

    **Checkout refusals always carry a code and checkout's own sentence** (2026-10-20). A refusal raised
    while placing is answered 422 with `details[0].code` and its customer-readable `message`:
    `billing_country_required` (with `field: billing_country`: send the country the customer is billed
    in), `registrant_required`, `availability_stale`, otherwise `order_not_placed` with checkout's own
    reason - never a generic sentence without a code.

    **Several plans (`hosting_orders.version` 7, ADR 0036).** A customer may hold ANY number of plan
    subscriptions, on any product line and several on the same one; a paid order ADDS a plan and never
    cancels or supersedes another. To change a plan instead, name the one it replaces in
    `replaces_subscription_id` (see that field); nothing else replaces anything. **`region_unknown` /
    `region_unavailable`**: `region` (top level or on `site`) is not a data centre we run, or is one
    with no box able to take this plan's site today. A region is never accepted and ignored; omit it for
    our default location, and read `getPartnerCapabilities` for the ones an order is accepted for.

    `lines` are in a fixed order: the plan line first, then the add-ons. Requires `partner.domains`.

    Args:
        external_id (str):
        idempotency_key (UUID | Unset):
        body (PartnerHostingOrderCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerHostingOrder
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
    body: PartnerHostingOrderCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | PartnerHostingOrder]:
    """Place a hosting order for one of your customers, unpaid.

     The hosting twin of `createPartnerDomainOrder`, with the same safety properties: the order is priced
    from our catalogue and placed `pending_payment`, nothing is charged and no payment method is
    touched, and the customer pays on the hosted page named by `pay_url` (a secret shown only in this
    response, alive 24 hours). `return_url` and `cancel_url` follow the same allowlist rules.
    `Idempotency-Key` is **required** — a retry returns the same order with a fresh `pay_url`.

    **Plan and term.** Name the plan by `plan_code` (or `plan_version_id`) from `listInAppCatalogPlans`.
    `term_months` is 1, 3, 6 or 12 on every plan, and what it costs is one rule: a **published interval
    that covers the term wins** (12 months on a plan with an `annual` price is that price), otherwise
    the term is **N months of the monthly price, with no discount** — the same arithmetic a prepayment
    on an existing subscription uses. A plan we hold no price for in `currency` is a `422` with
    `details[0].code = term_not_priced`; we never convert. Prices are per currency: the order is priced
    in `currency`, never in the first entry of a plan's `prices` array.

    A prepaid term (3, 6, or 12 where no annual price exists) is charged in full here and delivered as
    the subscription's first period plus a prepayment covering the rest, so the customer's RENEWAL price
    stays the monthly one. Every line carries its own `term_months` and `currency` so a partner can
    reconcile the charge against the quote it showed.

    **Site.** `site` names the site to create once the order is PAID: order fulfilment creates it in the
    customer's organization on the subscription this order buys, with the chosen application, and
    `getPartnerHostingOrder` then returns its id. The hostname, application, stack and region are all
    checked before anything is placed. **`site` may be omitted entirely** (sell the plan now, add the
    site later) and **`site.domain` may be omitted** — we mint a temporary address on our own preview
    domain, return it as `site.domain` with `temporary_domain: true`, and build the site on it, so a
    customer can start before their own domain points at us. Your key never gains `sites.manage` or
    `billing.payment.manage` in the customer's organization.

    **Add-ons.** `addons` carries codes from `listCatalogAddons`; each must be sold on the plan's
    product line and priced in `currency`. Refusals carry a stable `details[0].code` (`plan_unknown`,
    `plan_not_hosting`, `plan_not_fulfillable`, `term_not_priced`, `term_unknown`, `app_required`,
    `app_unknown`, `region_unknown`, `region_unavailable`, `site_domain_taken`, `addon_unknown`,
    `addon_not_offered`, `addon_currency`, `return_url_not_allowed`, `not_linked`).

    **`plan_not_fulfillable`**: the plan's deploy target has no usable provisioning connection right
    now, so a paid order could not be built — refused before any order exists. It clears itself when the
    plan can be provisioned again.

    **Card-free trial (`trial: true`, `hosting_orders.version` 5).** Starts the SAME card-free, never-
    billed trial a direct sign-up gets, on a plan whose `hosting_orders.trial.plans[].trial_days` is
    above 0 (open your trial choice on `hosting_orders.trial.served`). The order is priced at **0**,
    settles at once with no payment step (the response carries **no** `pay_url`), and fulfilment starts
    the trial and builds the `site`, if one was named. The trial is never converted and never charged
    automatically: at `trial.ends_at` the customer is told it ended, at `trial.cutoff_at` the trial ends
    and its site is suspended, and nothing is ever billed. To keep the site, the customer subscribes —
    you place an ordinary paid order for `trial.subscribe.plan_code` with **no** `site` and send them
    its `pay_url`; once paid, the trial converts and its site is moved onto the paid plan (and resumed
    if it had been suspended). That works before `ends_at`, during the grace window and after
    `cutoff_at`. Eligibility is the direct rule — **one trial per customer, ever** — plus: no add-ons on
    a trial order, and no trial on a product line the customer already pays for. Refusals:
    `trial_not_offered`, `trial_already_used`, `trial_already_subscribed`, `trial_addons`, `trial_limit`
    (a per-partner daily ceiling on new trials; retry tomorrow), `trial_domain_used` (the `site.domain`
    — or its www/apex twin, in any case — has already had a trial on any account). A paid order may name
    the trial it converts in `trial_id`; see that field for `trial_subscribe_other_line` and
    `trial_not_convertible`.

    **Checkout refusals always carry a code and checkout's own sentence** (2026-10-20). A refusal raised
    while placing is answered 422 with `details[0].code` and its customer-readable `message`:
    `billing_country_required` (with `field: billing_country`: send the country the customer is billed
    in), `registrant_required`, `availability_stale`, otherwise `order_not_placed` with checkout's own
    reason - never a generic sentence without a code.

    **Several plans (`hosting_orders.version` 7, ADR 0036).** A customer may hold ANY number of plan
    subscriptions, on any product line and several on the same one; a paid order ADDS a plan and never
    cancels or supersedes another. To change a plan instead, name the one it replaces in
    `replaces_subscription_id` (see that field); nothing else replaces anything. **`region_unknown` /
    `region_unavailable`**: `region` (top level or on `site`) is not a data centre we run, or is one
    with no box able to take this plan's site today. A region is never accepted and ignored; omit it for
    our default location, and read `getPartnerCapabilities` for the ones an order is accepted for.

    `lines` are in a fixed order: the plan line first, then the add-ons. Requires `partner.domains`.

    Args:
        external_id (str):
        idempotency_key (UUID | Unset):
        body (PartnerHostingOrderCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerHostingOrder]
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
    body: PartnerHostingOrderCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | PartnerHostingOrder | None:
    """Place a hosting order for one of your customers, unpaid.

     The hosting twin of `createPartnerDomainOrder`, with the same safety properties: the order is priced
    from our catalogue and placed `pending_payment`, nothing is charged and no payment method is
    touched, and the customer pays on the hosted page named by `pay_url` (a secret shown only in this
    response, alive 24 hours). `return_url` and `cancel_url` follow the same allowlist rules.
    `Idempotency-Key` is **required** — a retry returns the same order with a fresh `pay_url`.

    **Plan and term.** Name the plan by `plan_code` (or `plan_version_id`) from `listInAppCatalogPlans`.
    `term_months` is 1, 3, 6 or 12 on every plan, and what it costs is one rule: a **published interval
    that covers the term wins** (12 months on a plan with an `annual` price is that price), otherwise
    the term is **N months of the monthly price, with no discount** — the same arithmetic a prepayment
    on an existing subscription uses. A plan we hold no price for in `currency` is a `422` with
    `details[0].code = term_not_priced`; we never convert. Prices are per currency: the order is priced
    in `currency`, never in the first entry of a plan's `prices` array.

    A prepaid term (3, 6, or 12 where no annual price exists) is charged in full here and delivered as
    the subscription's first period plus a prepayment covering the rest, so the customer's RENEWAL price
    stays the monthly one. Every line carries its own `term_months` and `currency` so a partner can
    reconcile the charge against the quote it showed.

    **Site.** `site` names the site to create once the order is PAID: order fulfilment creates it in the
    customer's organization on the subscription this order buys, with the chosen application, and
    `getPartnerHostingOrder` then returns its id. The hostname, application, stack and region are all
    checked before anything is placed. **`site` may be omitted entirely** (sell the plan now, add the
    site later) and **`site.domain` may be omitted** — we mint a temporary address on our own preview
    domain, return it as `site.domain` with `temporary_domain: true`, and build the site on it, so a
    customer can start before their own domain points at us. Your key never gains `sites.manage` or
    `billing.payment.manage` in the customer's organization.

    **Add-ons.** `addons` carries codes from `listCatalogAddons`; each must be sold on the plan's
    product line and priced in `currency`. Refusals carry a stable `details[0].code` (`plan_unknown`,
    `plan_not_hosting`, `plan_not_fulfillable`, `term_not_priced`, `term_unknown`, `app_required`,
    `app_unknown`, `region_unknown`, `region_unavailable`, `site_domain_taken`, `addon_unknown`,
    `addon_not_offered`, `addon_currency`, `return_url_not_allowed`, `not_linked`).

    **`plan_not_fulfillable`**: the plan's deploy target has no usable provisioning connection right
    now, so a paid order could not be built — refused before any order exists. It clears itself when the
    plan can be provisioned again.

    **Card-free trial (`trial: true`, `hosting_orders.version` 5).** Starts the SAME card-free, never-
    billed trial a direct sign-up gets, on a plan whose `hosting_orders.trial.plans[].trial_days` is
    above 0 (open your trial choice on `hosting_orders.trial.served`). The order is priced at **0**,
    settles at once with no payment step (the response carries **no** `pay_url`), and fulfilment starts
    the trial and builds the `site`, if one was named. The trial is never converted and never charged
    automatically: at `trial.ends_at` the customer is told it ended, at `trial.cutoff_at` the trial ends
    and its site is suspended, and nothing is ever billed. To keep the site, the customer subscribes —
    you place an ordinary paid order for `trial.subscribe.plan_code` with **no** `site` and send them
    its `pay_url`; once paid, the trial converts and its site is moved onto the paid plan (and resumed
    if it had been suspended). That works before `ends_at`, during the grace window and after
    `cutoff_at`. Eligibility is the direct rule — **one trial per customer, ever** — plus: no add-ons on
    a trial order, and no trial on a product line the customer already pays for. Refusals:
    `trial_not_offered`, `trial_already_used`, `trial_already_subscribed`, `trial_addons`, `trial_limit`
    (a per-partner daily ceiling on new trials; retry tomorrow), `trial_domain_used` (the `site.domain`
    — or its www/apex twin, in any case — has already had a trial on any account). A paid order may name
    the trial it converts in `trial_id`; see that field for `trial_subscribe_other_line` and
    `trial_not_convertible`.

    **Checkout refusals always carry a code and checkout's own sentence** (2026-10-20). A refusal raised
    while placing is answered 422 with `details[0].code` and its customer-readable `message`:
    `billing_country_required` (with `field: billing_country`: send the country the customer is billed
    in), `registrant_required`, `availability_stale`, otherwise `order_not_placed` with checkout's own
    reason - never a generic sentence without a code.

    **Several plans (`hosting_orders.version` 7, ADR 0036).** A customer may hold ANY number of plan
    subscriptions, on any product line and several on the same one; a paid order ADDS a plan and never
    cancels or supersedes another. To change a plan instead, name the one it replaces in
    `replaces_subscription_id` (see that field); nothing else replaces anything. **`region_unknown` /
    `region_unavailable`**: `region` (top level or on `site`) is not a data centre we run, or is one
    with no box able to take this plan's site today. A region is never accepted and ignored; omit it for
    our default location, and read `getPartnerCapabilities` for the ones an order is accepted for.

    `lines` are in a fixed order: the plan line first, then the add-ons. Requires `partner.domains`.

    Args:
        external_id (str):
        idempotency_key (UUID | Unset):
        body (PartnerHostingOrderCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerHostingOrder
    """

    return (
        await asyncio_detailed(
            external_id=external_id,
            client=client,
            body=body,
            idempotency_key=idempotency_key,
        )
    ).parsed
