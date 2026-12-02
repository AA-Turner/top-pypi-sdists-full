from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.domain_email_routing import DomainEmailRouting
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    domain_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/domains/{domain_id}/email-routing".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DomainEmailRouting | Error | None:
    if response.status_code == 200:
        response_200 = DomainEmailRouting.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DomainEmailRouting | Error]:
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
) -> Response[DomainEmailRouting | Error]:
    """Read a domain's inbound email routing, and what enabling it would cost.

     Cloudflare Email Routing on the customer's **own** account: whether it is on, the forwarding rules,
    the catch-all, the verified destination addresses, and the DNS the provider would publish to make it
    work.

    Scoped to the domain rather than a site, because routing is a **zone-level** feature — one switch
    and one rule set per zone however many sites hang off it.

    `impact` is the important field. Email Routing's DNS plan is **apex-only**: turning it on
    republishes the apex `MX` set *and* an apex SPF `TXT`, so a domain whose mail is at Google Workspace
    or Microsoft 365 would lose it. `impact` compares the provider's own published plan against the
    zone's live records on every read, so what the customer is warned about and what the enable endpoint
    refuses are the same value and cannot drift.

    `impact.zone_unreadable` is reported separately from `impact.safe` because "we could not read your
    DNS" and "your domain already receives mail elsewhere" are both unsafe and need completely different
    copy. `addresses_readable` is likewise separate from an empty `addresses` list: a credential may
    legitimately lack the account-level scope, and "we could not look" must not render as "there are
    none". `rules_readable` is the same distinction for the forwarding rules, which sit behind a
    **different** Cloudflare permission again — so a partially-scoped token returns a usable `status`,
    `plan` and `impact` with the rule list honestly marked unreadable, rather than failing the whole
    read. Requires `sites.view`.

    ⛔ A credential that lacks a required scope answers **422**, never 503: a permission gap is the one
    failure a retry can never clear, and telling a customer to "try again shortly" sends them round a
    loop with no exit (D16780).

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainEmailRouting | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> DomainEmailRouting | Error | None:
    """Read a domain's inbound email routing, and what enabling it would cost.

     Cloudflare Email Routing on the customer's **own** account: whether it is on, the forwarding rules,
    the catch-all, the verified destination addresses, and the DNS the provider would publish to make it
    work.

    Scoped to the domain rather than a site, because routing is a **zone-level** feature — one switch
    and one rule set per zone however many sites hang off it.

    `impact` is the important field. Email Routing's DNS plan is **apex-only**: turning it on
    republishes the apex `MX` set *and* an apex SPF `TXT`, so a domain whose mail is at Google Workspace
    or Microsoft 365 would lose it. `impact` compares the provider's own published plan against the
    zone's live records on every read, so what the customer is warned about and what the enable endpoint
    refuses are the same value and cannot drift.

    `impact.zone_unreadable` is reported separately from `impact.safe` because "we could not read your
    DNS" and "your domain already receives mail elsewhere" are both unsafe and need completely different
    copy. `addresses_readable` is likewise separate from an empty `addresses` list: a credential may
    legitimately lack the account-level scope, and "we could not look" must not render as "there are
    none". `rules_readable` is the same distinction for the forwarding rules, which sit behind a
    **different** Cloudflare permission again — so a partially-scoped token returns a usable `status`,
    `plan` and `impact` with the rule list honestly marked unreadable, rather than failing the whole
    read. Requires `sites.view`.

    ⛔ A credential that lacks a required scope answers **422**, never 503: a permission gap is the one
    failure a retry can never clear, and telling a customer to "try again shortly" sends them round a
    loop with no exit (D16780).

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainEmailRouting | Error
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DomainEmailRouting | Error]:
    """Read a domain's inbound email routing, and what enabling it would cost.

     Cloudflare Email Routing on the customer's **own** account: whether it is on, the forwarding rules,
    the catch-all, the verified destination addresses, and the DNS the provider would publish to make it
    work.

    Scoped to the domain rather than a site, because routing is a **zone-level** feature — one switch
    and one rule set per zone however many sites hang off it.

    `impact` is the important field. Email Routing's DNS plan is **apex-only**: turning it on
    republishes the apex `MX` set *and* an apex SPF `TXT`, so a domain whose mail is at Google Workspace
    or Microsoft 365 would lose it. `impact` compares the provider's own published plan against the
    zone's live records on every read, so what the customer is warned about and what the enable endpoint
    refuses are the same value and cannot drift.

    `impact.zone_unreadable` is reported separately from `impact.safe` because "we could not read your
    DNS" and "your domain already receives mail elsewhere" are both unsafe and need completely different
    copy. `addresses_readable` is likewise separate from an empty `addresses` list: a credential may
    legitimately lack the account-level scope, and "we could not look" must not render as "there are
    none". `rules_readable` is the same distinction for the forwarding rules, which sit behind a
    **different** Cloudflare permission again — so a partially-scoped token returns a usable `status`,
    `plan` and `impact` with the rule list honestly marked unreadable, rather than failing the whole
    read. Requires `sites.view`.

    ⛔ A credential that lacks a required scope answers **422**, never 503: a permission gap is the one
    failure a retry can never clear, and telling a customer to "try again shortly" sends them round a
    loop with no exit (D16780).

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainEmailRouting | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> DomainEmailRouting | Error | None:
    """Read a domain's inbound email routing, and what enabling it would cost.

     Cloudflare Email Routing on the customer's **own** account: whether it is on, the forwarding rules,
    the catch-all, the verified destination addresses, and the DNS the provider would publish to make it
    work.

    Scoped to the domain rather than a site, because routing is a **zone-level** feature — one switch
    and one rule set per zone however many sites hang off it.

    `impact` is the important field. Email Routing's DNS plan is **apex-only**: turning it on
    republishes the apex `MX` set *and* an apex SPF `TXT`, so a domain whose mail is at Google Workspace
    or Microsoft 365 would lose it. `impact` compares the provider's own published plan against the
    zone's live records on every read, so what the customer is warned about and what the enable endpoint
    refuses are the same value and cannot drift.

    `impact.zone_unreadable` is reported separately from `impact.safe` because "we could not read your
    DNS" and "your domain already receives mail elsewhere" are both unsafe and need completely different
    copy. `addresses_readable` is likewise separate from an empty `addresses` list: a credential may
    legitimately lack the account-level scope, and "we could not look" must not render as "there are
    none". `rules_readable` is the same distinction for the forwarding rules, which sit behind a
    **different** Cloudflare permission again — so a partially-scoped token returns a usable `status`,
    `plan` and `impact` with the rule list honestly marked unreadable, rather than failing the whole
    read. Requires `sites.view`.

    ⛔ A credential that lacks a required scope answers **422**, never 503: a permission gap is the one
    failure a retry can never clear, and telling a customer to "try again shortly" sends them round a
    loop with no exit (D16780).

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainEmailRouting | Error
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
        )
    ).parsed
