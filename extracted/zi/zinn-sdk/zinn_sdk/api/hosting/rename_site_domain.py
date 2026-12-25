from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.rename_domain_accepted import RenameDomainAccepted
from ...models.rename_domain_request import RenameDomainRequest
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: RenameDomainRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/rename-domain".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RenameDomainAccepted | None:
    if response.status_code == 202:
        response_202 = RenameDomainAccepted.from_dict(response.json())

        return response_202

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | RenameDomainAccepted]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RenameDomainRequest,
) -> Response[Error | RenameDomainAccepted]:
    """Change a site's primary domain (asynchronous).

     Starts the durable **rename-domain** saga for a site (new-side setup → flip → old-side teardown,
    register #91). Returns `202 Accepted` immediately — the work runs as a Temporal workflow; poll the
    site or subscribe to `site.*` events for completion. Requires `sites.create` (the same authority
    that provisions a site). Idempotent on the site: a repeat call while the saga is running is accepted
    and does not start a second run. ONE STEP for any site (whatever its current name): when the new
    name does not reach the site yet the reply is `status: waiting_for_dns` with the `dns_record` to
    add, and the saga waits (checking every minute, then every ten, for at most seven days) before
    switching, so the working address never breaks. A name on our preview domain starts at once; a name
    more than one label under a domain we own (`www.<name>.<preview domain>`) is refused with `422` and
    `refusal.rename.nameTooDeepForFreeAddress`, because no certificate on the estate can serve it. A
    name on a hosting platform's own domain (`*.netlify.app`, `*.vercel.app`, `*.github.io`,...) is
    refused with `422` and `refusal.site.hostedPlatformDomain` (the same code `HOSTED_PLATFORM_DOMAIN`
    `createSite` returns), unless the site runs on that platform. One of OUR domains is refused with
    `422` and `refusal.site.ownDomain` for a customer organization. A name another site already holds
    (another account's, or one of the caller's own other sites) is refused with `409` `DOMAIN_IN_USE`
    and `refusal.rename.domainInUse` before any run starts; the answer is identical either way and never
    says who holds it. Retrying the SAME name whose last run failed because another DNS account holds
    its zone (`domain_in_other_dns_account`) is refused with `409` `DOMAIN_IN_OTHER_DNS_ACCOUNT` and
    `refusal.rename.domainInOtherDnsAccountUnchanged` before any run starts, while the name still does
    not reach the site AND that DNS provider still positively refuses the zone; once either changes (the
    name is pointed, or its zone was deleted from the other account) the retry starts. An unknown answer
    from the provider never blocks. A name whose registry says it is NOT registered (RDAP 404 for its
    registrable domain) is refused with `422` `DOMAIN_NOT_REGISTERED` and
    `refusal.rename.domainNotRegistered` (param `domain`) before any run starts, so the dashboard can
    offer to register it; a registry with no RDAP service, a timeout or any failure never refuses
    (SIGNUP422 r8). A different name while it waits retargets that run (its prepared zones are undone);
    `in_progress` means a run already past its DNS wait finishes first. A name in a zone the SAME org
    holds on our DNS, delegated to us, whose target carries only the holder page needs no record: the
    saga points it itself (apex and `www`) through that domain's own DNS placement, and its undo puts
    the holder page back.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RenameDomainRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RenameDomainAccepted]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RenameDomainRequest,
) -> Error | RenameDomainAccepted | None:
    """Change a site's primary domain (asynchronous).

     Starts the durable **rename-domain** saga for a site (new-side setup → flip → old-side teardown,
    register #91). Returns `202 Accepted` immediately — the work runs as a Temporal workflow; poll the
    site or subscribe to `site.*` events for completion. Requires `sites.create` (the same authority
    that provisions a site). Idempotent on the site: a repeat call while the saga is running is accepted
    and does not start a second run. ONE STEP for any site (whatever its current name): when the new
    name does not reach the site yet the reply is `status: waiting_for_dns` with the `dns_record` to
    add, and the saga waits (checking every minute, then every ten, for at most seven days) before
    switching, so the working address never breaks. A name on our preview domain starts at once; a name
    more than one label under a domain we own (`www.<name>.<preview domain>`) is refused with `422` and
    `refusal.rename.nameTooDeepForFreeAddress`, because no certificate on the estate can serve it. A
    name on a hosting platform's own domain (`*.netlify.app`, `*.vercel.app`, `*.github.io`,...) is
    refused with `422` and `refusal.site.hostedPlatformDomain` (the same code `HOSTED_PLATFORM_DOMAIN`
    `createSite` returns), unless the site runs on that platform. One of OUR domains is refused with
    `422` and `refusal.site.ownDomain` for a customer organization. A name another site already holds
    (another account's, or one of the caller's own other sites) is refused with `409` `DOMAIN_IN_USE`
    and `refusal.rename.domainInUse` before any run starts; the answer is identical either way and never
    says who holds it. Retrying the SAME name whose last run failed because another DNS account holds
    its zone (`domain_in_other_dns_account`) is refused with `409` `DOMAIN_IN_OTHER_DNS_ACCOUNT` and
    `refusal.rename.domainInOtherDnsAccountUnchanged` before any run starts, while the name still does
    not reach the site AND that DNS provider still positively refuses the zone; once either changes (the
    name is pointed, or its zone was deleted from the other account) the retry starts. An unknown answer
    from the provider never blocks. A name whose registry says it is NOT registered (RDAP 404 for its
    registrable domain) is refused with `422` `DOMAIN_NOT_REGISTERED` and
    `refusal.rename.domainNotRegistered` (param `domain`) before any run starts, so the dashboard can
    offer to register it; a registry with no RDAP service, a timeout or any failure never refuses
    (SIGNUP422 r8). A different name while it waits retargets that run (its prepared zones are undone);
    `in_progress` means a run already past its DNS wait finishes first. A name in a zone the SAME org
    holds on our DNS, delegated to us, whose target carries only the holder page needs no record: the
    saga points it itself (apex and `www`) through that domain's own DNS placement, and its undo puts
    the holder page back.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RenameDomainRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RenameDomainAccepted
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RenameDomainRequest,
) -> Response[Error | RenameDomainAccepted]:
    """Change a site's primary domain (asynchronous).

     Starts the durable **rename-domain** saga for a site (new-side setup → flip → old-side teardown,
    register #91). Returns `202 Accepted` immediately — the work runs as a Temporal workflow; poll the
    site or subscribe to `site.*` events for completion. Requires `sites.create` (the same authority
    that provisions a site). Idempotent on the site: a repeat call while the saga is running is accepted
    and does not start a second run. ONE STEP for any site (whatever its current name): when the new
    name does not reach the site yet the reply is `status: waiting_for_dns` with the `dns_record` to
    add, and the saga waits (checking every minute, then every ten, for at most seven days) before
    switching, so the working address never breaks. A name on our preview domain starts at once; a name
    more than one label under a domain we own (`www.<name>.<preview domain>`) is refused with `422` and
    `refusal.rename.nameTooDeepForFreeAddress`, because no certificate on the estate can serve it. A
    name on a hosting platform's own domain (`*.netlify.app`, `*.vercel.app`, `*.github.io`,...) is
    refused with `422` and `refusal.site.hostedPlatformDomain` (the same code `HOSTED_PLATFORM_DOMAIN`
    `createSite` returns), unless the site runs on that platform. One of OUR domains is refused with
    `422` and `refusal.site.ownDomain` for a customer organization. A name another site already holds
    (another account's, or one of the caller's own other sites) is refused with `409` `DOMAIN_IN_USE`
    and `refusal.rename.domainInUse` before any run starts; the answer is identical either way and never
    says who holds it. Retrying the SAME name whose last run failed because another DNS account holds
    its zone (`domain_in_other_dns_account`) is refused with `409` `DOMAIN_IN_OTHER_DNS_ACCOUNT` and
    `refusal.rename.domainInOtherDnsAccountUnchanged` before any run starts, while the name still does
    not reach the site AND that DNS provider still positively refuses the zone; once either changes (the
    name is pointed, or its zone was deleted from the other account) the retry starts. An unknown answer
    from the provider never blocks. A name whose registry says it is NOT registered (RDAP 404 for its
    registrable domain) is refused with `422` `DOMAIN_NOT_REGISTERED` and
    `refusal.rename.domainNotRegistered` (param `domain`) before any run starts, so the dashboard can
    offer to register it; a registry with no RDAP service, a timeout or any failure never refuses
    (SIGNUP422 r8). A different name while it waits retargets that run (its prepared zones are undone);
    `in_progress` means a run already past its DNS wait finishes first. A name in a zone the SAME org
    holds on our DNS, delegated to us, whose target carries only the holder page needs no record: the
    saga points it itself (apex and `www`) through that domain's own DNS placement, and its undo puts
    the holder page back.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RenameDomainRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RenameDomainAccepted]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RenameDomainRequest,
) -> Error | RenameDomainAccepted | None:
    """Change a site's primary domain (asynchronous).

     Starts the durable **rename-domain** saga for a site (new-side setup → flip → old-side teardown,
    register #91). Returns `202 Accepted` immediately — the work runs as a Temporal workflow; poll the
    site or subscribe to `site.*` events for completion. Requires `sites.create` (the same authority
    that provisions a site). Idempotent on the site: a repeat call while the saga is running is accepted
    and does not start a second run. ONE STEP for any site (whatever its current name): when the new
    name does not reach the site yet the reply is `status: waiting_for_dns` with the `dns_record` to
    add, and the saga waits (checking every minute, then every ten, for at most seven days) before
    switching, so the working address never breaks. A name on our preview domain starts at once; a name
    more than one label under a domain we own (`www.<name>.<preview domain>`) is refused with `422` and
    `refusal.rename.nameTooDeepForFreeAddress`, because no certificate on the estate can serve it. A
    name on a hosting platform's own domain (`*.netlify.app`, `*.vercel.app`, `*.github.io`,...) is
    refused with `422` and `refusal.site.hostedPlatformDomain` (the same code `HOSTED_PLATFORM_DOMAIN`
    `createSite` returns), unless the site runs on that platform. One of OUR domains is refused with
    `422` and `refusal.site.ownDomain` for a customer organization. A name another site already holds
    (another account's, or one of the caller's own other sites) is refused with `409` `DOMAIN_IN_USE`
    and `refusal.rename.domainInUse` before any run starts; the answer is identical either way and never
    says who holds it. Retrying the SAME name whose last run failed because another DNS account holds
    its zone (`domain_in_other_dns_account`) is refused with `409` `DOMAIN_IN_OTHER_DNS_ACCOUNT` and
    `refusal.rename.domainInOtherDnsAccountUnchanged` before any run starts, while the name still does
    not reach the site AND that DNS provider still positively refuses the zone; once either changes (the
    name is pointed, or its zone was deleted from the other account) the retry starts. An unknown answer
    from the provider never blocks. A name whose registry says it is NOT registered (RDAP 404 for its
    registrable domain) is refused with `422` `DOMAIN_NOT_REGISTERED` and
    `refusal.rename.domainNotRegistered` (param `domain`) before any run starts, so the dashboard can
    offer to register it; a registry with no RDAP service, a timeout or any failure never refuses
    (SIGNUP422 r8). A different name while it waits retargets that run (its prepared zones are undone);
    `in_progress` means a run already past its DNS wait finishes first. A name in a zone the SAME org
    holds on our DNS, delegated to us, whose target carries only the holder page needs no record: the
    saga points it itself (apex and `www`) through that domain's own DNS placement, and its undo puts
    the holder page back.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RenameDomainRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RenameDomainAccepted
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
