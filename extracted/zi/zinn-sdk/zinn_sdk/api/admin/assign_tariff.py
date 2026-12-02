from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_subscription import AdminSubscription
from ...models.admin_tariff_request import AdminTariffRequest
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    *,
    body: AdminTariffRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/customers/{org_id}/tariff".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminSubscription | Error | None:
    if response.status_code == 201:
        response_201 = AdminSubscription.from_dict(response.json())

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
) -> Response[AdminSubscription | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminTariffRequest,
) -> Response[AdminSubscription | Error]:
    """Assign any plan to an org with a free period (staff, audit-logged).

     The admin-applied tariff: staff assign any plan to an org with an indefinite comp
    (`free_indefinite`), a fixed free window (`free_days` → then bills), or immediate billing. Price +
    entitlements are captured server-side (§4.2); supersedes any existing live subscription. Requires
    staff + `billing.entitlement.manage`.

    **Refused when the account does not fit the plan (#1674).** Before anything is written the engine
    measures the org's whole subtree against the limits the chosen plan states, and answers `409` with
    `error.code` `PLAN_DOWNGRADE_BLOCKED` if it is already over one — naming the real numbers in
    `error.message` and repeating them in `error.details`, one entry per limit, with `field` set to the
    entitlement key (`max_sites`, `mailboxes`, `email_box_gb`, `disk_gb`, `mysql_databases`,
    `ftp_users`, `subdomains`) and `code` `OVER_LIMIT`. Nothing is changed and nothing is charged.
    `max_sites` and the per-site readings count only the sites on the **plan's own product line** — the
    sites it would host. Sites on other lines (another plan's, or a trial's) never refuse it.

    **Seven limits are enforced, and the SAME check runs on the customer path** (`changeSitePlan`) —
    that is #2089's fix and it is structural: this endpoint and that one used to check completely
    disjoint sets, so the rule held for staff and not for customers. Three limits are measured from rows
    we already hold (`max_sites` — sites in every state but `deleted`, counted across the org's whole
    subtree; `mailboxes` — per mail domain, against `min(the plan grant, the platform abuse ceiling)`;
    and `email_box_gb` — the largest mailbox size we asked a backend for). The other four (`disk_gb`,
    `mysql_databases`, `ftp_users`, `subdomains`) are vendor-only figures and are read from an **hourly
    stored sample** rather than asked for here, because one vendor call per site is not affordable on a
    request path.

    ⛔⛔ A sampled limit has **three** outcomes, not two. Where no reading exists, the newest is older
    than 26 hours, or the vendor would not answer, the limit is reported as **un-checked** rather than
    as satisfied: `error.message` carries a trailing *"Not every limit could be checked"* clause naming
    what was missed, and the `billing.tariff.assign` audit row records it as `limits_unchecked` on
    **every** call, including successful ones. An un-checked limit never refuses — a refusal the caller
    cannot satisfy by any action is not a control — but it is never silently counted as "within limits"
    either.

    `override_over_limit: true` applies the plan anyway. It is the staff override, not a retry flag: the
    breach list is recorded on the `billing.tariff.assign` audit row alongside it, so the decision is
    answerable months later once the mailboxes it was about have been deleted. No separate permission —
    it stays on `billing.entitlement.manage`. ⛔ There is deliberately **no equivalent on the customer
    path**: a customer overriding their own quota check is not an override, it is no check.
    ⚖️ **Sites over the limit are FROZEN, the same as a customer's (row 1107#13, owner 2026-11-08:
    "Freeze, same as customers").** When `max_sites` is breached the `409` also carries a `details`
    entry with `field` `sites_to_freeze`, `code` `SITES_TO_FREEZE` and the count in `message`, so the
    console warns staff how many sites the override will freeze before they save. Applied with the
    override, the newest extra sites on the plan's line are marked over-slot and put on `restricted`
    (served, no writes) at once, with the customer's frozen-site notice; nothing is deleted. Raising the
    limit (a bigger plan, an added slot, a deleted site) lifts the freeze on the next quota pass, oldest
    first.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminTariffRequest): Assign a plan with a free period. Pass either `free_days`
            (fixed window) or `free_indefinite` (never bills), not both; neither bills immediately.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminSubscription | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminTariffRequest,
) -> AdminSubscription | Error | None:
    """Assign any plan to an org with a free period (staff, audit-logged).

     The admin-applied tariff: staff assign any plan to an org with an indefinite comp
    (`free_indefinite`), a fixed free window (`free_days` → then bills), or immediate billing. Price +
    entitlements are captured server-side (§4.2); supersedes any existing live subscription. Requires
    staff + `billing.entitlement.manage`.

    **Refused when the account does not fit the plan (#1674).** Before anything is written the engine
    measures the org's whole subtree against the limits the chosen plan states, and answers `409` with
    `error.code` `PLAN_DOWNGRADE_BLOCKED` if it is already over one — naming the real numbers in
    `error.message` and repeating them in `error.details`, one entry per limit, with `field` set to the
    entitlement key (`max_sites`, `mailboxes`, `email_box_gb`, `disk_gb`, `mysql_databases`,
    `ftp_users`, `subdomains`) and `code` `OVER_LIMIT`. Nothing is changed and nothing is charged.
    `max_sites` and the per-site readings count only the sites on the **plan's own product line** — the
    sites it would host. Sites on other lines (another plan's, or a trial's) never refuse it.

    **Seven limits are enforced, and the SAME check runs on the customer path** (`changeSitePlan`) —
    that is #2089's fix and it is structural: this endpoint and that one used to check completely
    disjoint sets, so the rule held for staff and not for customers. Three limits are measured from rows
    we already hold (`max_sites` — sites in every state but `deleted`, counted across the org's whole
    subtree; `mailboxes` — per mail domain, against `min(the plan grant, the platform abuse ceiling)`;
    and `email_box_gb` — the largest mailbox size we asked a backend for). The other four (`disk_gb`,
    `mysql_databases`, `ftp_users`, `subdomains`) are vendor-only figures and are read from an **hourly
    stored sample** rather than asked for here, because one vendor call per site is not affordable on a
    request path.

    ⛔⛔ A sampled limit has **three** outcomes, not two. Where no reading exists, the newest is older
    than 26 hours, or the vendor would not answer, the limit is reported as **un-checked** rather than
    as satisfied: `error.message` carries a trailing *"Not every limit could be checked"* clause naming
    what was missed, and the `billing.tariff.assign` audit row records it as `limits_unchecked` on
    **every** call, including successful ones. An un-checked limit never refuses — a refusal the caller
    cannot satisfy by any action is not a control — but it is never silently counted as "within limits"
    either.

    `override_over_limit: true` applies the plan anyway. It is the staff override, not a retry flag: the
    breach list is recorded on the `billing.tariff.assign` audit row alongside it, so the decision is
    answerable months later once the mailboxes it was about have been deleted. No separate permission —
    it stays on `billing.entitlement.manage`. ⛔ There is deliberately **no equivalent on the customer
    path**: a customer overriding their own quota check is not an override, it is no check.
    ⚖️ **Sites over the limit are FROZEN, the same as a customer's (row 1107#13, owner 2026-11-08:
    "Freeze, same as customers").** When `max_sites` is breached the `409` also carries a `details`
    entry with `field` `sites_to_freeze`, `code` `SITES_TO_FREEZE` and the count in `message`, so the
    console warns staff how many sites the override will freeze before they save. Applied with the
    override, the newest extra sites on the plan's line are marked over-slot and put on `restricted`
    (served, no writes) at once, with the customer's frozen-site notice; nothing is deleted. Raising the
    limit (a bigger plan, an added slot, a deleted site) lifts the freeze on the next quota pass, oldest
    first.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminTariffRequest): Assign a plan with a free period. Pass either `free_days`
            (fixed window) or `free_indefinite` (never bills), not both; neither bills immediately.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminSubscription | Error
    """

    return sync_detailed(
        org_id=org_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminTariffRequest,
) -> Response[AdminSubscription | Error]:
    """Assign any plan to an org with a free period (staff, audit-logged).

     The admin-applied tariff: staff assign any plan to an org with an indefinite comp
    (`free_indefinite`), a fixed free window (`free_days` → then bills), or immediate billing. Price +
    entitlements are captured server-side (§4.2); supersedes any existing live subscription. Requires
    staff + `billing.entitlement.manage`.

    **Refused when the account does not fit the plan (#1674).** Before anything is written the engine
    measures the org's whole subtree against the limits the chosen plan states, and answers `409` with
    `error.code` `PLAN_DOWNGRADE_BLOCKED` if it is already over one — naming the real numbers in
    `error.message` and repeating them in `error.details`, one entry per limit, with `field` set to the
    entitlement key (`max_sites`, `mailboxes`, `email_box_gb`, `disk_gb`, `mysql_databases`,
    `ftp_users`, `subdomains`) and `code` `OVER_LIMIT`. Nothing is changed and nothing is charged.
    `max_sites` and the per-site readings count only the sites on the **plan's own product line** — the
    sites it would host. Sites on other lines (another plan's, or a trial's) never refuse it.

    **Seven limits are enforced, and the SAME check runs on the customer path** (`changeSitePlan`) —
    that is #2089's fix and it is structural: this endpoint and that one used to check completely
    disjoint sets, so the rule held for staff and not for customers. Three limits are measured from rows
    we already hold (`max_sites` — sites in every state but `deleted`, counted across the org's whole
    subtree; `mailboxes` — per mail domain, against `min(the plan grant, the platform abuse ceiling)`;
    and `email_box_gb` — the largest mailbox size we asked a backend for). The other four (`disk_gb`,
    `mysql_databases`, `ftp_users`, `subdomains`) are vendor-only figures and are read from an **hourly
    stored sample** rather than asked for here, because one vendor call per site is not affordable on a
    request path.

    ⛔⛔ A sampled limit has **three** outcomes, not two. Where no reading exists, the newest is older
    than 26 hours, or the vendor would not answer, the limit is reported as **un-checked** rather than
    as satisfied: `error.message` carries a trailing *"Not every limit could be checked"* clause naming
    what was missed, and the `billing.tariff.assign` audit row records it as `limits_unchecked` on
    **every** call, including successful ones. An un-checked limit never refuses — a refusal the caller
    cannot satisfy by any action is not a control — but it is never silently counted as "within limits"
    either.

    `override_over_limit: true` applies the plan anyway. It is the staff override, not a retry flag: the
    breach list is recorded on the `billing.tariff.assign` audit row alongside it, so the decision is
    answerable months later once the mailboxes it was about have been deleted. No separate permission —
    it stays on `billing.entitlement.manage`. ⛔ There is deliberately **no equivalent on the customer
    path**: a customer overriding their own quota check is not an override, it is no check.
    ⚖️ **Sites over the limit are FROZEN, the same as a customer's (row 1107#13, owner 2026-11-08:
    "Freeze, same as customers").** When `max_sites` is breached the `409` also carries a `details`
    entry with `field` `sites_to_freeze`, `code` `SITES_TO_FREEZE` and the count in `message`, so the
    console warns staff how many sites the override will freeze before they save. Applied with the
    override, the newest extra sites on the plan's line are marked over-slot and put on `restricted`
    (served, no writes) at once, with the customer's frozen-site notice; nothing is deleted. Raising the
    limit (a bigger plan, an added slot, a deleted site) lifts the freeze on the next quota pass, oldest
    first.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminTariffRequest): Assign a plan with a free period. Pass either `free_days`
            (fixed window) or `free_indefinite` (never bills), not both; neither bills immediately.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminSubscription | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminTariffRequest,
) -> AdminSubscription | Error | None:
    """Assign any plan to an org with a free period (staff, audit-logged).

     The admin-applied tariff: staff assign any plan to an org with an indefinite comp
    (`free_indefinite`), a fixed free window (`free_days` → then bills), or immediate billing. Price +
    entitlements are captured server-side (§4.2); supersedes any existing live subscription. Requires
    staff + `billing.entitlement.manage`.

    **Refused when the account does not fit the plan (#1674).** Before anything is written the engine
    measures the org's whole subtree against the limits the chosen plan states, and answers `409` with
    `error.code` `PLAN_DOWNGRADE_BLOCKED` if it is already over one — naming the real numbers in
    `error.message` and repeating them in `error.details`, one entry per limit, with `field` set to the
    entitlement key (`max_sites`, `mailboxes`, `email_box_gb`, `disk_gb`, `mysql_databases`,
    `ftp_users`, `subdomains`) and `code` `OVER_LIMIT`. Nothing is changed and nothing is charged.
    `max_sites` and the per-site readings count only the sites on the **plan's own product line** — the
    sites it would host. Sites on other lines (another plan's, or a trial's) never refuse it.

    **Seven limits are enforced, and the SAME check runs on the customer path** (`changeSitePlan`) —
    that is #2089's fix and it is structural: this endpoint and that one used to check completely
    disjoint sets, so the rule held for staff and not for customers. Three limits are measured from rows
    we already hold (`max_sites` — sites in every state but `deleted`, counted across the org's whole
    subtree; `mailboxes` — per mail domain, against `min(the plan grant, the platform abuse ceiling)`;
    and `email_box_gb` — the largest mailbox size we asked a backend for). The other four (`disk_gb`,
    `mysql_databases`, `ftp_users`, `subdomains`) are vendor-only figures and are read from an **hourly
    stored sample** rather than asked for here, because one vendor call per site is not affordable on a
    request path.

    ⛔⛔ A sampled limit has **three** outcomes, not two. Where no reading exists, the newest is older
    than 26 hours, or the vendor would not answer, the limit is reported as **un-checked** rather than
    as satisfied: `error.message` carries a trailing *"Not every limit could be checked"* clause naming
    what was missed, and the `billing.tariff.assign` audit row records it as `limits_unchecked` on
    **every** call, including successful ones. An un-checked limit never refuses — a refusal the caller
    cannot satisfy by any action is not a control — but it is never silently counted as "within limits"
    either.

    `override_over_limit: true` applies the plan anyway. It is the staff override, not a retry flag: the
    breach list is recorded on the `billing.tariff.assign` audit row alongside it, so the decision is
    answerable months later once the mailboxes it was about have been deleted. No separate permission —
    it stays on `billing.entitlement.manage`. ⛔ There is deliberately **no equivalent on the customer
    path**: a customer overriding their own quota check is not an override, it is no check.
    ⚖️ **Sites over the limit are FROZEN, the same as a customer's (row 1107#13, owner 2026-11-08:
    "Freeze, same as customers").** When `max_sites` is breached the `409` also carries a `details`
    entry with `field` `sites_to_freeze`, `code` `SITES_TO_FREEZE` and the count in `message`, so the
    console warns staff how many sites the override will freeze before they save. Applied with the
    override, the newest extra sites on the plan's line are marked over-slot and put on `restricted`
    (served, no writes) at once, with the customer's frozen-site notice; nothing is deleted. Raising the
    limit (a bigger plan, an added slot, a deleted site) lifts the freeze on the next quota pass, oldest
    first.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminTariffRequest): Assign a plan with a free period. Pass either `free_days`
            (fixed window) or `free_indefinite` (never bills), not both; neither bills immediately.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminSubscription | Error
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
            body=body,
        )
    ).parsed
