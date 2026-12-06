from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.premium_dns_offer import PremiumDnsOffer
from ...types import UNSET, Response, Unset


def _get_kwargs(
    domain_id: UUID,
    *,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/domains/{domain_id}/premium-dns".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PremiumDnsOffer | None:
    if response.status_code == 200:
        response_200 = PremiumDnsOffer.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PremiumDnsOffer]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error | PremiumDnsOffer]:
    """Whether Premium DNS can be sold for this domain, and which row to sell.

     Premium DNS by Sectigo is sold **per zone**, so it is meaningless without a domain and its catalogue
    rows are deliberately not public — the account-level storefront must not offer it and the domain's
    own screen must. This is the read that screen uses.

    ⛔ **The offer is SUPPRESSED where the domain cannot use the product**, computed here rather than in
    a client. A Cloudflare-registrar domain cannot be delegated anywhere else at all, and a domain
    riding the shared fleet nameservers has no authoritative zone of its own for Sectigo to replace.
    Selling to either would charge the customer and then refuse them.

    `reason` is a **code**, never a sentence — the customer-facing wording is localizable and belongs in
    the client's own catalogue. `registrar_locks_nameservers` means the registrar permits no other
    nameservers; `no_zone_of_its_own` means there is no zone to upgrade; `registry_unavailable` means
    the public registry did not answer, so we cannot tell which case this is — and an unknown is not a
    yes; `not_registered` means the registry answered that it has no record of the name (RDAP 404), so
    there is no registrar to change nameservers at yet; `dns_served_by_us` means the domain is delegated
    to a DNS zone we already run for it (one of our provider pools), so its DNS is already ours.

    `code` is the `Extra.code` to purchase, chosen by the domain's product line through the catalogue's
    own fence rather than by a second price table. `site_id` is the site the purchase must name: the
    extra is site-scoped, so a buy button offered without one produces a charge that fulfilment then
    refuses.

    Requires `sites.view`, RLS-scoped.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PremiumDnsOffer]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | PremiumDnsOffer | None:
    """Whether Premium DNS can be sold for this domain, and which row to sell.

     Premium DNS by Sectigo is sold **per zone**, so it is meaningless without a domain and its catalogue
    rows are deliberately not public — the account-level storefront must not offer it and the domain's
    own screen must. This is the read that screen uses.

    ⛔ **The offer is SUPPRESSED where the domain cannot use the product**, computed here rather than in
    a client. A Cloudflare-registrar domain cannot be delegated anywhere else at all, and a domain
    riding the shared fleet nameservers has no authoritative zone of its own for Sectigo to replace.
    Selling to either would charge the customer and then refuse them.

    `reason` is a **code**, never a sentence — the customer-facing wording is localizable and belongs in
    the client's own catalogue. `registrar_locks_nameservers` means the registrar permits no other
    nameservers; `no_zone_of_its_own` means there is no zone to upgrade; `registry_unavailable` means
    the public registry did not answer, so we cannot tell which case this is — and an unknown is not a
    yes; `not_registered` means the registry answered that it has no record of the name (RDAP 404), so
    there is no registrar to change nameservers at yet; `dns_served_by_us` means the domain is delegated
    to a DNS zone we already run for it (one of our provider pools), so its DNS is already ours.

    `code` is the `Extra.code` to purchase, chosen by the domain's product line through the catalogue's
    own fence rather than by a second price table. `site_id` is the site the purchase must name: the
    extra is site-scoped, so a buy button offered without one produces a charge that fulfilment then
    refuses.

    Requires `sites.view`, RLS-scoped.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PremiumDnsOffer
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error | PremiumDnsOffer]:
    """Whether Premium DNS can be sold for this domain, and which row to sell.

     Premium DNS by Sectigo is sold **per zone**, so it is meaningless without a domain and its catalogue
    rows are deliberately not public — the account-level storefront must not offer it and the domain's
    own screen must. This is the read that screen uses.

    ⛔ **The offer is SUPPRESSED where the domain cannot use the product**, computed here rather than in
    a client. A Cloudflare-registrar domain cannot be delegated anywhere else at all, and a domain
    riding the shared fleet nameservers has no authoritative zone of its own for Sectigo to replace.
    Selling to either would charge the customer and then refuse them.

    `reason` is a **code**, never a sentence — the customer-facing wording is localizable and belongs in
    the client's own catalogue. `registrar_locks_nameservers` means the registrar permits no other
    nameservers; `no_zone_of_its_own` means there is no zone to upgrade; `registry_unavailable` means
    the public registry did not answer, so we cannot tell which case this is — and an unknown is not a
    yes; `not_registered` means the registry answered that it has no record of the name (RDAP 404), so
    there is no registrar to change nameservers at yet; `dns_served_by_us` means the domain is delegated
    to a DNS zone we already run for it (one of our provider pools), so its DNS is already ours.

    `code` is the `Extra.code` to purchase, chosen by the domain's product line through the catalogue's
    own fence rather than by a second price table. `site_id` is the site the purchase must name: the
    extra is site-scoped, so a buy button offered without one produces a charge that fulfilment then
    refuses.

    Requires `sites.view`, RLS-scoped.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PremiumDnsOffer]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | PremiumDnsOffer | None:
    """Whether Premium DNS can be sold for this domain, and which row to sell.

     Premium DNS by Sectigo is sold **per zone**, so it is meaningless without a domain and its catalogue
    rows are deliberately not public — the account-level storefront must not offer it and the domain's
    own screen must. This is the read that screen uses.

    ⛔ **The offer is SUPPRESSED where the domain cannot use the product**, computed here rather than in
    a client. A Cloudflare-registrar domain cannot be delegated anywhere else at all, and a domain
    riding the shared fleet nameservers has no authoritative zone of its own for Sectigo to replace.
    Selling to either would charge the customer and then refuse them.

    `reason` is a **code**, never a sentence — the customer-facing wording is localizable and belongs in
    the client's own catalogue. `registrar_locks_nameservers` means the registrar permits no other
    nameservers; `no_zone_of_its_own` means there is no zone to upgrade; `registry_unavailable` means
    the public registry did not answer, so we cannot tell which case this is — and an unknown is not a
    yes; `not_registered` means the registry answered that it has no record of the name (RDAP 404), so
    there is no registrar to change nameservers at yet; `dns_served_by_us` means the domain is delegated
    to a DNS zone we already run for it (one of our provider pools), so its DNS is already ours.

    `code` is the `Extra.code` to purchase, chosen by the domain's product line through the catalogue's
    own fence rather than by a second price table. `site_id` is the site the purchase must name: the
    extra is site-scoped, so a buy button offered without one produces a charge that fulfilment then
    refuses.

    Requires `sites.view`, RLS-scoped.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PremiumDnsOffer
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
            locale=locale,
        )
    ).parsed
