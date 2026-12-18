from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_domain_check import SiteDomainCheck
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    primary_domain: str,
    org_id: UUID | Unset = UNSET,
    product_line: str | Unset = UNSET,
    cdn_tier: str | Unset = UNSET,
    subscription_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["primary_domain"] = primary_domain

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["product_line"] = product_line

    params["cdn_tier"] = cdn_tier

    json_subscription_id: str | Unset = UNSET
    if not isinstance(subscription_id, Unset):
        json_subscription_id = str(subscription_id)
    params["subscription_id"] = json_subscription_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/domain-check",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteDomainCheck | None:
    if response.status_code == 200:
        response_200 = SiteDomainCheck.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteDomainCheck]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    primary_domain: str,
    org_id: UUID | Unset = UNSET,
    product_line: str | Unset = UNSET,
    cdn_tier: str | Unset = UNSET,
    subscription_id: UUID | Unset = UNSET,
) -> Response[Error | SiteDomainCheck]:
    """Check, before the wizard moves on, whether a new site's domain can be created.

     The create wizard's early check on the domain step, answered by the same rule `createSite` applies,
    so the customer hears a refusal on the step that shows the field instead of at the final button.
    Today it asks one question: whether the name is a **subdomain** (decided from the Public Suffix List
    on the server, never by counting labels) that our CDN could never front, because a pool CDN zone
    covers a whole registrable domain. `ok: true` means `createSite` would not refuse the domain for
    that reason; it is not a reservation, and `createSite` stays authoritative. `code` is
    `SUBDOMAIN_NEEDS_PARENT_ZONE` when refused; a client renders its own localized words from the code.
    `unregistered` is a warning, never a refusal: it names the registrable domain when its registry
    positively answers that nobody has registered it (looked up over RDAP, bounded, reused for ten
    minutes); the site can still be created and goes live once the domain is registered and its DNS
    points at us. Any unknown registry answer is `null`. Read-only: nothing is created or held. Requires
    `sites.create`.

    Args:
        primary_domain (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        product_line (str | Unset):
        cdn_tier (str | Unset):
        subscription_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteDomainCheck]
    """

    kwargs = _get_kwargs(
        primary_domain=primary_domain,
        org_id=org_id,
        product_line=product_line,
        cdn_tier=cdn_tier,
        subscription_id=subscription_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    primary_domain: str,
    org_id: UUID | Unset = UNSET,
    product_line: str | Unset = UNSET,
    cdn_tier: str | Unset = UNSET,
    subscription_id: UUID | Unset = UNSET,
) -> Error | SiteDomainCheck | None:
    """Check, before the wizard moves on, whether a new site's domain can be created.

     The create wizard's early check on the domain step, answered by the same rule `createSite` applies,
    so the customer hears a refusal on the step that shows the field instead of at the final button.
    Today it asks one question: whether the name is a **subdomain** (decided from the Public Suffix List
    on the server, never by counting labels) that our CDN could never front, because a pool CDN zone
    covers a whole registrable domain. `ok: true` means `createSite` would not refuse the domain for
    that reason; it is not a reservation, and `createSite` stays authoritative. `code` is
    `SUBDOMAIN_NEEDS_PARENT_ZONE` when refused; a client renders its own localized words from the code.
    `unregistered` is a warning, never a refusal: it names the registrable domain when its registry
    positively answers that nobody has registered it (looked up over RDAP, bounded, reused for ten
    minutes); the site can still be created and goes live once the domain is registered and its DNS
    points at us. Any unknown registry answer is `null`. Read-only: nothing is created or held. Requires
    `sites.create`.

    Args:
        primary_domain (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        product_line (str | Unset):
        cdn_tier (str | Unset):
        subscription_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteDomainCheck
    """

    return sync_detailed(
        client=client,
        primary_domain=primary_domain,
        org_id=org_id,
        product_line=product_line,
        cdn_tier=cdn_tier,
        subscription_id=subscription_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    primary_domain: str,
    org_id: UUID | Unset = UNSET,
    product_line: str | Unset = UNSET,
    cdn_tier: str | Unset = UNSET,
    subscription_id: UUID | Unset = UNSET,
) -> Response[Error | SiteDomainCheck]:
    """Check, before the wizard moves on, whether a new site's domain can be created.

     The create wizard's early check on the domain step, answered by the same rule `createSite` applies,
    so the customer hears a refusal on the step that shows the field instead of at the final button.
    Today it asks one question: whether the name is a **subdomain** (decided from the Public Suffix List
    on the server, never by counting labels) that our CDN could never front, because a pool CDN zone
    covers a whole registrable domain. `ok: true` means `createSite` would not refuse the domain for
    that reason; it is not a reservation, and `createSite` stays authoritative. `code` is
    `SUBDOMAIN_NEEDS_PARENT_ZONE` when refused; a client renders its own localized words from the code.
    `unregistered` is a warning, never a refusal: it names the registrable domain when its registry
    positively answers that nobody has registered it (looked up over RDAP, bounded, reused for ten
    minutes); the site can still be created and goes live once the domain is registered and its DNS
    points at us. Any unknown registry answer is `null`. Read-only: nothing is created or held. Requires
    `sites.create`.

    Args:
        primary_domain (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        product_line (str | Unset):
        cdn_tier (str | Unset):
        subscription_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteDomainCheck]
    """

    kwargs = _get_kwargs(
        primary_domain=primary_domain,
        org_id=org_id,
        product_line=product_line,
        cdn_tier=cdn_tier,
        subscription_id=subscription_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    primary_domain: str,
    org_id: UUID | Unset = UNSET,
    product_line: str | Unset = UNSET,
    cdn_tier: str | Unset = UNSET,
    subscription_id: UUID | Unset = UNSET,
) -> Error | SiteDomainCheck | None:
    """Check, before the wizard moves on, whether a new site's domain can be created.

     The create wizard's early check on the domain step, answered by the same rule `createSite` applies,
    so the customer hears a refusal on the step that shows the field instead of at the final button.
    Today it asks one question: whether the name is a **subdomain** (decided from the Public Suffix List
    on the server, never by counting labels) that our CDN could never front, because a pool CDN zone
    covers a whole registrable domain. `ok: true` means `createSite` would not refuse the domain for
    that reason; it is not a reservation, and `createSite` stays authoritative. `code` is
    `SUBDOMAIN_NEEDS_PARENT_ZONE` when refused; a client renders its own localized words from the code.
    `unregistered` is a warning, never a refusal: it names the registrable domain when its registry
    positively answers that nobody has registered it (looked up over RDAP, bounded, reused for ten
    minutes); the site can still be created and goes live once the domain is registered and its DNS
    points at us. Any unknown registry answer is `null`. Read-only: nothing is created or held. Requires
    `sites.create`.

    Args:
        primary_domain (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        product_line (str | Unset):
        cdn_tier (str | Unset):
        subscription_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteDomainCheck
    """

    return (
        await asyncio_detailed(
            client=client,
            primary_domain=primary_domain,
            org_id=org_id,
            product_line=product_line,
            cdn_tier=cdn_tier,
            subscription_id=subscription_id,
        )
    ).parsed
