from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site import Site
from ...models.site_create import SiteCreate
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: SiteCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | Site | None:
    if response.status_code == 201:
        response_201 = Site.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | Site]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SiteCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | Site]:
    """Create a site.

     Registers a new site and returns it immediately with status `pending`. Provisioning (placement,
    account, blueprint deploy, DNS, verification) runs asynchronously as a Temporal workflow — this call
    never blocks on it. Send an `Idempotency-Key` so retries never create duplicates.

    **Entitlement-gated.** The site must be covered by a plan's `max_sites` allowance. The governing
    plan is resolved from the owning org and, failing that, from its `parent_org` chain — so a
    reseller's client orgs draw on the reseller's own allowance. Sites in every state except `deleted`
    consume a slot, including `suspended` and `failed`. A `max_sites` of `-1` means unlimited, and a
    staff org is unlimited by type. Refusals are `422` with a specific `error.code`: `PLAN_REQUIRED`
    when nothing grants hosting, `SITE_QUOTA_EXCEEDED` when the plan is full. A `primary_domain` on a
    hosting platform's own domain (`*.netlify.app`, `*.vercel.app`, `*.github.io`,...) is
    `HOSTED_PLATFORM_DOMAIN` on `primary_domain` (refusal `refusal.site.hostedPlatformDomain`): only
    that platform can point it, so it is accepted only when the site is deployed to that same platform.
    One of OUR domains (`zinndigital.com`, `pbn.ltd`,... and every name under them) is `OWN_DOMAIN` on
    `primary_domain` (refusal `refusal.site.ownDomain`) for every customer organization; only the
    platform organization and staff-internal organizations may use them. A name under `.example`,
    `.test` or `.invalid` can never be registered: it is `RESERVED_DOMAIN_ENDING` on `primary_domain`,
    with the same two exceptions. Both carry the plan's own `max_sites`, `sites_in_use` and
    `entitling_org_id` in `error.details` so a client can render an upsell without re-deriving a
    resolution only the server can perform — but ONLY when the entitling org is within the caller's own
    scope. Where an ancestor's plan governs and the caller has no authority over it, the figures are
    omitted entirely and the message says the plan is managed by the parent organisation: `sites_in_use`
    is counted across the entitling org's whole subtree, so disclosing it to a client-org member would
    be a cross-tenant aggregate over sibling tenants.
    **Which package a site goes on is the caller's to say**. When the organization holds more than one
    plan with room on the site's line, `subscription_id` is required and its absence is a `422`
    `PACKAGE_CHOICE_REQUIRED` listing the choices; a site is never placed on the newest package
    silently. A trial is named with `trial_id`. With exactly one package the default is kept.

    **A trial's site waits for a verified email address**: a person whose address is not yet confirmed,
    in an organization on a free trial, is refused with `403` and `error.refusal.key` =
    `refusal.trial.confirmEmailFirst`. Staff acting as the customer and API keys are not asked.

    **Every site is created `purpose: customer`, and that decides how it is deleted** (R48c). `purpose`
    is not a request field. A `customer` site's delete is scheduled with the **seven-day grace period**
    (the customer's undo) and holds its fleet slot until then. The only automatic exception is a
    hostname whose first label carries a lane prefix (`w<digits><letters>-…`, or `w<NN>-<n>-…` under a
    platform-owned domain), which is created `internal`. A test or proof site created under any other
    name stays `customer`: staff reclassify it with `manage.py set_site_purpose`, and an `internal` site
    is torn down at once, with no grace, by `manage.py teardown_internal_sites`.

    Args:
        idempotency_key (UUID | Unset):
        body (SiteCreate): Send `primary_domain`, or `temporary_domain: true` for a site with no
            domain yet (exactly one of the two).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Site]
    """

    kwargs = _get_kwargs(
        body=body,
        idempotency_key=idempotency_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: SiteCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | Site | None:
    """Create a site.

     Registers a new site and returns it immediately with status `pending`. Provisioning (placement,
    account, blueprint deploy, DNS, verification) runs asynchronously as a Temporal workflow — this call
    never blocks on it. Send an `Idempotency-Key` so retries never create duplicates.

    **Entitlement-gated.** The site must be covered by a plan's `max_sites` allowance. The governing
    plan is resolved from the owning org and, failing that, from its `parent_org` chain — so a
    reseller's client orgs draw on the reseller's own allowance. Sites in every state except `deleted`
    consume a slot, including `suspended` and `failed`. A `max_sites` of `-1` means unlimited, and a
    staff org is unlimited by type. Refusals are `422` with a specific `error.code`: `PLAN_REQUIRED`
    when nothing grants hosting, `SITE_QUOTA_EXCEEDED` when the plan is full. A `primary_domain` on a
    hosting platform's own domain (`*.netlify.app`, `*.vercel.app`, `*.github.io`,...) is
    `HOSTED_PLATFORM_DOMAIN` on `primary_domain` (refusal `refusal.site.hostedPlatformDomain`): only
    that platform can point it, so it is accepted only when the site is deployed to that same platform.
    One of OUR domains (`zinndigital.com`, `pbn.ltd`,... and every name under them) is `OWN_DOMAIN` on
    `primary_domain` (refusal `refusal.site.ownDomain`) for every customer organization; only the
    platform organization and staff-internal organizations may use them. A name under `.example`,
    `.test` or `.invalid` can never be registered: it is `RESERVED_DOMAIN_ENDING` on `primary_domain`,
    with the same two exceptions. Both carry the plan's own `max_sites`, `sites_in_use` and
    `entitling_org_id` in `error.details` so a client can render an upsell without re-deriving a
    resolution only the server can perform — but ONLY when the entitling org is within the caller's own
    scope. Where an ancestor's plan governs and the caller has no authority over it, the figures are
    omitted entirely and the message says the plan is managed by the parent organisation: `sites_in_use`
    is counted across the entitling org's whole subtree, so disclosing it to a client-org member would
    be a cross-tenant aggregate over sibling tenants.
    **Which package a site goes on is the caller's to say**. When the organization holds more than one
    plan with room on the site's line, `subscription_id` is required and its absence is a `422`
    `PACKAGE_CHOICE_REQUIRED` listing the choices; a site is never placed on the newest package
    silently. A trial is named with `trial_id`. With exactly one package the default is kept.

    **A trial's site waits for a verified email address**: a person whose address is not yet confirmed,
    in an organization on a free trial, is refused with `403` and `error.refusal.key` =
    `refusal.trial.confirmEmailFirst`. Staff acting as the customer and API keys are not asked.

    **Every site is created `purpose: customer`, and that decides how it is deleted** (R48c). `purpose`
    is not a request field. A `customer` site's delete is scheduled with the **seven-day grace period**
    (the customer's undo) and holds its fleet slot until then. The only automatic exception is a
    hostname whose first label carries a lane prefix (`w<digits><letters>-…`, or `w<NN>-<n>-…` under a
    platform-owned domain), which is created `internal`. A test or proof site created under any other
    name stays `customer`: staff reclassify it with `manage.py set_site_purpose`, and an `internal` site
    is torn down at once, with no grace, by `manage.py teardown_internal_sites`.

    Args:
        idempotency_key (UUID | Unset):
        body (SiteCreate): Send `primary_domain`, or `temporary_domain: true` for a site with no
            domain yet (exactly one of the two).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Site
    """

    return sync_detailed(
        client=client,
        body=body,
        idempotency_key=idempotency_key,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SiteCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | Site]:
    """Create a site.

     Registers a new site and returns it immediately with status `pending`. Provisioning (placement,
    account, blueprint deploy, DNS, verification) runs asynchronously as a Temporal workflow — this call
    never blocks on it. Send an `Idempotency-Key` so retries never create duplicates.

    **Entitlement-gated.** The site must be covered by a plan's `max_sites` allowance. The governing
    plan is resolved from the owning org and, failing that, from its `parent_org` chain — so a
    reseller's client orgs draw on the reseller's own allowance. Sites in every state except `deleted`
    consume a slot, including `suspended` and `failed`. A `max_sites` of `-1` means unlimited, and a
    staff org is unlimited by type. Refusals are `422` with a specific `error.code`: `PLAN_REQUIRED`
    when nothing grants hosting, `SITE_QUOTA_EXCEEDED` when the plan is full. A `primary_domain` on a
    hosting platform's own domain (`*.netlify.app`, `*.vercel.app`, `*.github.io`,...) is
    `HOSTED_PLATFORM_DOMAIN` on `primary_domain` (refusal `refusal.site.hostedPlatformDomain`): only
    that platform can point it, so it is accepted only when the site is deployed to that same platform.
    One of OUR domains (`zinndigital.com`, `pbn.ltd`,... and every name under them) is `OWN_DOMAIN` on
    `primary_domain` (refusal `refusal.site.ownDomain`) for every customer organization; only the
    platform organization and staff-internal organizations may use them. A name under `.example`,
    `.test` or `.invalid` can never be registered: it is `RESERVED_DOMAIN_ENDING` on `primary_domain`,
    with the same two exceptions. Both carry the plan's own `max_sites`, `sites_in_use` and
    `entitling_org_id` in `error.details` so a client can render an upsell without re-deriving a
    resolution only the server can perform — but ONLY when the entitling org is within the caller's own
    scope. Where an ancestor's plan governs and the caller has no authority over it, the figures are
    omitted entirely and the message says the plan is managed by the parent organisation: `sites_in_use`
    is counted across the entitling org's whole subtree, so disclosing it to a client-org member would
    be a cross-tenant aggregate over sibling tenants.
    **Which package a site goes on is the caller's to say**. When the organization holds more than one
    plan with room on the site's line, `subscription_id` is required and its absence is a `422`
    `PACKAGE_CHOICE_REQUIRED` listing the choices; a site is never placed on the newest package
    silently. A trial is named with `trial_id`. With exactly one package the default is kept.

    **A trial's site waits for a verified email address**: a person whose address is not yet confirmed,
    in an organization on a free trial, is refused with `403` and `error.refusal.key` =
    `refusal.trial.confirmEmailFirst`. Staff acting as the customer and API keys are not asked.

    **Every site is created `purpose: customer`, and that decides how it is deleted** (R48c). `purpose`
    is not a request field. A `customer` site's delete is scheduled with the **seven-day grace period**
    (the customer's undo) and holds its fleet slot until then. The only automatic exception is a
    hostname whose first label carries a lane prefix (`w<digits><letters>-…`, or `w<NN>-<n>-…` under a
    platform-owned domain), which is created `internal`. A test or proof site created under any other
    name stays `customer`: staff reclassify it with `manage.py set_site_purpose`, and an `internal` site
    is torn down at once, with no grace, by `manage.py teardown_internal_sites`.

    Args:
        idempotency_key (UUID | Unset):
        body (SiteCreate): Send `primary_domain`, or `temporary_domain: true` for a site with no
            domain yet (exactly one of the two).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Site]
    """

    kwargs = _get_kwargs(
        body=body,
        idempotency_key=idempotency_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SiteCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | Site | None:
    """Create a site.

     Registers a new site and returns it immediately with status `pending`. Provisioning (placement,
    account, blueprint deploy, DNS, verification) runs asynchronously as a Temporal workflow — this call
    never blocks on it. Send an `Idempotency-Key` so retries never create duplicates.

    **Entitlement-gated.** The site must be covered by a plan's `max_sites` allowance. The governing
    plan is resolved from the owning org and, failing that, from its `parent_org` chain — so a
    reseller's client orgs draw on the reseller's own allowance. Sites in every state except `deleted`
    consume a slot, including `suspended` and `failed`. A `max_sites` of `-1` means unlimited, and a
    staff org is unlimited by type. Refusals are `422` with a specific `error.code`: `PLAN_REQUIRED`
    when nothing grants hosting, `SITE_QUOTA_EXCEEDED` when the plan is full. A `primary_domain` on a
    hosting platform's own domain (`*.netlify.app`, `*.vercel.app`, `*.github.io`,...) is
    `HOSTED_PLATFORM_DOMAIN` on `primary_domain` (refusal `refusal.site.hostedPlatformDomain`): only
    that platform can point it, so it is accepted only when the site is deployed to that same platform.
    One of OUR domains (`zinndigital.com`, `pbn.ltd`,... and every name under them) is `OWN_DOMAIN` on
    `primary_domain` (refusal `refusal.site.ownDomain`) for every customer organization; only the
    platform organization and staff-internal organizations may use them. A name under `.example`,
    `.test` or `.invalid` can never be registered: it is `RESERVED_DOMAIN_ENDING` on `primary_domain`,
    with the same two exceptions. Both carry the plan's own `max_sites`, `sites_in_use` and
    `entitling_org_id` in `error.details` so a client can render an upsell without re-deriving a
    resolution only the server can perform — but ONLY when the entitling org is within the caller's own
    scope. Where an ancestor's plan governs and the caller has no authority over it, the figures are
    omitted entirely and the message says the plan is managed by the parent organisation: `sites_in_use`
    is counted across the entitling org's whole subtree, so disclosing it to a client-org member would
    be a cross-tenant aggregate over sibling tenants.
    **Which package a site goes on is the caller's to say**. When the organization holds more than one
    plan with room on the site's line, `subscription_id` is required and its absence is a `422`
    `PACKAGE_CHOICE_REQUIRED` listing the choices; a site is never placed on the newest package
    silently. A trial is named with `trial_id`. With exactly one package the default is kept.

    **A trial's site waits for a verified email address**: a person whose address is not yet confirmed,
    in an organization on a free trial, is refused with `403` and `error.refusal.key` =
    `refusal.trial.confirmEmailFirst`. Staff acting as the customer and API keys are not asked.

    **Every site is created `purpose: customer`, and that decides how it is deleted** (R48c). `purpose`
    is not a request field. A `customer` site's delete is scheduled with the **seven-day grace period**
    (the customer's undo) and holds its fleet slot until then. The only automatic exception is a
    hostname whose first label carries a lane prefix (`w<digits><letters>-…`, or `w<NN>-<n>-…` under a
    platform-owned domain), which is created `internal`. A test or proof site created under any other
    name stays `customer`: staff reclassify it with `manage.py set_site_purpose`, and an `internal` site
    is torn down at once, with no grace, by `manage.py teardown_internal_sites`.

    Args:
        idempotency_key (UUID | Unset):
        body (SiteCreate): Send `primary_domain`, or `temporary_domain: true` for a site with no
            domain yet (exactly one of the two).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Site
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            idempotency_key=idempotency_key,
        )
    ).parsed
