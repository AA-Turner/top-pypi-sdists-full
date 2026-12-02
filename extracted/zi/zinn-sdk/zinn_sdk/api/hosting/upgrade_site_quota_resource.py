from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_quota_resource import SiteQuotaResource
from ...models.site_quota_upgrade_request import SiteQuotaUpgradeRequest
from ...models.upgrade_site_quota_resource_resource import UpgradeSiteQuotaResourceResource
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    resource: UpgradeSiteQuotaResourceResource,
    *,
    body: SiteQuotaUpgradeRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/quota/resources/{resource}/upgrade".format(
            site_id=quote(str(site_id), safe=""),
            resource=quote(str(resource), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteQuotaResource | None:
    if response.status_code == 201:
        response_201 = SiteQuotaResource.from_dict(response.json())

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
) -> Response[Error | SiteQuotaResource]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    resource: UpgradeSiteQuotaResourceResource,
    *,
    client: AuthenticatedClient | Client,
    body: SiteQuotaUpgradeRequest,
) -> Response[Error | SiteQuotaResource]:
    """Buy more disk or file allowance for one site.

     Raises this site's ceiling by `steps` purchasable steps (1 GB of disk, 50,000 inodes) and applies it
    to the box. Recorded as an open-ended grant rather than by editing the base, so *what the site
    started with* and *what the customer bought* stay separately revocable.

    ⛔⛔ **The charge is created BEFORE the ceiling is raised, and an upgrade that cannot be charged for
    is refused with `422` — no grant, nothing on the box.** Both refusals answer `422` and the body
    distinguishes them: no published price in the caller's currency, or no way to take the payment. Free
    capacity on a real box is the failure no customer reports, because they received what they asked
    for. An org with no way to pay at all (no usable stored payment method and no crypto election) is
    refused with `422` `refusal.siteQuota.noPaymentMethod` before anything is created: the upgrade
    renews monthly through the unattended ad-hoc sweep, which could never collect it. Spendable account
    credit that pays the first period INCLUDING tax (taxed exactly as the sweep will tax it) is a way to
    pay; credit covering only the pre-tax price is not. Credit must also cover everything it is already
    promised to: this upgrade is taxed together with the org's other ad-hoc items due in that currency,
    and every unpaid order the billing sweeps settle from that credit in that currency (ad-hoc orders,
    subscription renewals and final overage invoices) is added, so a second upgrade, or an upgrade
    beside a pending renewal, on credit that pays only one of them is refused. The check and the charge
    are serialised per organisation. Every other spend from the same account credit (checkout, plan
    change, SEO lookup packs, a reseller client's wallet) takes the same per-organisation lock and
    leaves the credit an upgrade sold on credit is counting on, so the sweep that bills the upgrade
    still finds it.

    Charge-then-apply is deliberate: a charged-but-unapplied upgrade is repaired by the ten-minute
    reconciler, and free capacity is repaired by nobody. An upgrade also **lifts a quota freeze
    immediately**, because paying is the remedy and waiting for a sweep would be the worst minute of the
    product to leave to a schedule.

    Requires `sites.view` **and** `hosting.quota.manage` — an upgrade commits the organisation to a
    recurring charge, which is a money authority rather than a hosting one.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        resource (UpgradeSiteQuotaResourceResource):
        body (SiteQuotaUpgradeRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteQuotaResource]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        resource=resource,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    resource: UpgradeSiteQuotaResourceResource,
    *,
    client: AuthenticatedClient | Client,
    body: SiteQuotaUpgradeRequest,
) -> Error | SiteQuotaResource | None:
    """Buy more disk or file allowance for one site.

     Raises this site's ceiling by `steps` purchasable steps (1 GB of disk, 50,000 inodes) and applies it
    to the box. Recorded as an open-ended grant rather than by editing the base, so *what the site
    started with* and *what the customer bought* stay separately revocable.

    ⛔⛔ **The charge is created BEFORE the ceiling is raised, and an upgrade that cannot be charged for
    is refused with `422` — no grant, nothing on the box.** Both refusals answer `422` and the body
    distinguishes them: no published price in the caller's currency, or no way to take the payment. Free
    capacity on a real box is the failure no customer reports, because they received what they asked
    for. An org with no way to pay at all (no usable stored payment method and no crypto election) is
    refused with `422` `refusal.siteQuota.noPaymentMethod` before anything is created: the upgrade
    renews monthly through the unattended ad-hoc sweep, which could never collect it. Spendable account
    credit that pays the first period INCLUDING tax (taxed exactly as the sweep will tax it) is a way to
    pay; credit covering only the pre-tax price is not. Credit must also cover everything it is already
    promised to: this upgrade is taxed together with the org's other ad-hoc items due in that currency,
    and every unpaid order the billing sweeps settle from that credit in that currency (ad-hoc orders,
    subscription renewals and final overage invoices) is added, so a second upgrade, or an upgrade
    beside a pending renewal, on credit that pays only one of them is refused. The check and the charge
    are serialised per organisation. Every other spend from the same account credit (checkout, plan
    change, SEO lookup packs, a reseller client's wallet) takes the same per-organisation lock and
    leaves the credit an upgrade sold on credit is counting on, so the sweep that bills the upgrade
    still finds it.

    Charge-then-apply is deliberate: a charged-but-unapplied upgrade is repaired by the ten-minute
    reconciler, and free capacity is repaired by nobody. An upgrade also **lifts a quota freeze
    immediately**, because paying is the remedy and waiting for a sweep would be the worst minute of the
    product to leave to a schedule.

    Requires `sites.view` **and** `hosting.quota.manage` — an upgrade commits the organisation to a
    recurring charge, which is a money authority rather than a hosting one.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        resource (UpgradeSiteQuotaResourceResource):
        body (SiteQuotaUpgradeRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteQuotaResource
    """

    return sync_detailed(
        site_id=site_id,
        resource=resource,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    resource: UpgradeSiteQuotaResourceResource,
    *,
    client: AuthenticatedClient | Client,
    body: SiteQuotaUpgradeRequest,
) -> Response[Error | SiteQuotaResource]:
    """Buy more disk or file allowance for one site.

     Raises this site's ceiling by `steps` purchasable steps (1 GB of disk, 50,000 inodes) and applies it
    to the box. Recorded as an open-ended grant rather than by editing the base, so *what the site
    started with* and *what the customer bought* stay separately revocable.

    ⛔⛔ **The charge is created BEFORE the ceiling is raised, and an upgrade that cannot be charged for
    is refused with `422` — no grant, nothing on the box.** Both refusals answer `422` and the body
    distinguishes them: no published price in the caller's currency, or no way to take the payment. Free
    capacity on a real box is the failure no customer reports, because they received what they asked
    for. An org with no way to pay at all (no usable stored payment method and no crypto election) is
    refused with `422` `refusal.siteQuota.noPaymentMethod` before anything is created: the upgrade
    renews monthly through the unattended ad-hoc sweep, which could never collect it. Spendable account
    credit that pays the first period INCLUDING tax (taxed exactly as the sweep will tax it) is a way to
    pay; credit covering only the pre-tax price is not. Credit must also cover everything it is already
    promised to: this upgrade is taxed together with the org's other ad-hoc items due in that currency,
    and every unpaid order the billing sweeps settle from that credit in that currency (ad-hoc orders,
    subscription renewals and final overage invoices) is added, so a second upgrade, or an upgrade
    beside a pending renewal, on credit that pays only one of them is refused. The check and the charge
    are serialised per organisation. Every other spend from the same account credit (checkout, plan
    change, SEO lookup packs, a reseller client's wallet) takes the same per-organisation lock and
    leaves the credit an upgrade sold on credit is counting on, so the sweep that bills the upgrade
    still finds it.

    Charge-then-apply is deliberate: a charged-but-unapplied upgrade is repaired by the ten-minute
    reconciler, and free capacity is repaired by nobody. An upgrade also **lifts a quota freeze
    immediately**, because paying is the remedy and waiting for a sweep would be the worst minute of the
    product to leave to a schedule.

    Requires `sites.view` **and** `hosting.quota.manage` — an upgrade commits the organisation to a
    recurring charge, which is a money authority rather than a hosting one.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        resource (UpgradeSiteQuotaResourceResource):
        body (SiteQuotaUpgradeRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteQuotaResource]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        resource=resource,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    resource: UpgradeSiteQuotaResourceResource,
    *,
    client: AuthenticatedClient | Client,
    body: SiteQuotaUpgradeRequest,
) -> Error | SiteQuotaResource | None:
    """Buy more disk or file allowance for one site.

     Raises this site's ceiling by `steps` purchasable steps (1 GB of disk, 50,000 inodes) and applies it
    to the box. Recorded as an open-ended grant rather than by editing the base, so *what the site
    started with* and *what the customer bought* stay separately revocable.

    ⛔⛔ **The charge is created BEFORE the ceiling is raised, and an upgrade that cannot be charged for
    is refused with `422` — no grant, nothing on the box.** Both refusals answer `422` and the body
    distinguishes them: no published price in the caller's currency, or no way to take the payment. Free
    capacity on a real box is the failure no customer reports, because they received what they asked
    for. An org with no way to pay at all (no usable stored payment method and no crypto election) is
    refused with `422` `refusal.siteQuota.noPaymentMethod` before anything is created: the upgrade
    renews monthly through the unattended ad-hoc sweep, which could never collect it. Spendable account
    credit that pays the first period INCLUDING tax (taxed exactly as the sweep will tax it) is a way to
    pay; credit covering only the pre-tax price is not. Credit must also cover everything it is already
    promised to: this upgrade is taxed together with the org's other ad-hoc items due in that currency,
    and every unpaid order the billing sweeps settle from that credit in that currency (ad-hoc orders,
    subscription renewals and final overage invoices) is added, so a second upgrade, or an upgrade
    beside a pending renewal, on credit that pays only one of them is refused. The check and the charge
    are serialised per organisation. Every other spend from the same account credit (checkout, plan
    change, SEO lookup packs, a reseller client's wallet) takes the same per-organisation lock and
    leaves the credit an upgrade sold on credit is counting on, so the sweep that bills the upgrade
    still finds it.

    Charge-then-apply is deliberate: a charged-but-unapplied upgrade is repaired by the ten-minute
    reconciler, and free capacity is repaired by nobody. An upgrade also **lifts a quota freeze
    immediately**, because paying is the remedy and waiting for a sweep would be the worst minute of the
    product to leave to a schedule.

    Requires `sites.view` **and** `hosting.quota.manage` — an upgrade commits the organisation to a
    recurring charge, which is a money authority rather than a hosting one.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        resource (UpgradeSiteQuotaResourceResource):
        body (SiteQuotaUpgradeRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteQuotaResource
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            resource=resource,
            client=client,
            body=body,
        )
    ).parsed
