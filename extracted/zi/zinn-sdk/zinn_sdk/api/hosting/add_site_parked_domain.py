from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.add_site_parked_domain_body import AddSiteParkedDomainBody
from ...models.error import Error
from ...models.site_parked_domain import SiteParkedDomain
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: AddSiteParkedDomainBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/parked-domains".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteParkedDomain | None:
    if response.status_code == 202:
        response_202 = SiteParkedDomain.from_dict(response.json())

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
) -> Response[Error | SiteParkedDomain]:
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
    body: AddSiteParkedDomainBody,
) -> Response[Error | SiteParkedDomain]:
    """Serve this site on an extra domain as well.

     Validates the name, refuses one any other site uses, writes its `A` record when the organisation's
    own zone holds the name and otherwise answers the record to set, then answers `202`. When a CDN
    fronts the site the name must route through it (a zone the organisation holds with us, written
    proxied); any other name is refused with `PARKED_CDN_ROUTE` (a name under the site's own domain
    would work) or `PARKED_CDN_ROUTE_DNS` (the organisation holds no zone for the site's own domain,
    e.g. a preview host, so only moving the DNS or switching the CDN off helps) or
    `PARKED_CDN_ROUTE_ZONE` (the name's zone is already held with us on a DNS service the CDN cannot
    route through, so moving the DNS would not help; switch the CDN off). On a site still on its preview
    address any of the three starts a domain change instead (status `domain_change`), so a parked name
    never exposes the server around the CDN. A background job adds the name to the site's server
    configuration, re-decides the origin lock and issues a certificate that covers it; poll `GET`. A
    refusal is a `422` whose `details[0].code` is `PARKED_INVALID`, `PARKED_OWN_DOMAIN`, `PARKED_TAKEN`,
    `PARKED_LIMIT`, `PARKED_CDN_ROUTE`, `PARKED_CDN_ROUTE_DNS`, `PARKED_CDN_ROUTE_ZONE`,
    `PARKED_NOT_FLEET`, `PARKED_STILL_REMOVING` (this site is still removing that name; retry in a
    minute) or `PARKED_SERVER_REMOVED`. Requires `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AddSiteParkedDomainBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteParkedDomain]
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
    body: AddSiteParkedDomainBody,
) -> Error | SiteParkedDomain | None:
    """Serve this site on an extra domain as well.

     Validates the name, refuses one any other site uses, writes its `A` record when the organisation's
    own zone holds the name and otherwise answers the record to set, then answers `202`. When a CDN
    fronts the site the name must route through it (a zone the organisation holds with us, written
    proxied); any other name is refused with `PARKED_CDN_ROUTE` (a name under the site's own domain
    would work) or `PARKED_CDN_ROUTE_DNS` (the organisation holds no zone for the site's own domain,
    e.g. a preview host, so only moving the DNS or switching the CDN off helps) or
    `PARKED_CDN_ROUTE_ZONE` (the name's zone is already held with us on a DNS service the CDN cannot
    route through, so moving the DNS would not help; switch the CDN off). On a site still on its preview
    address any of the three starts a domain change instead (status `domain_change`), so a parked name
    never exposes the server around the CDN. A background job adds the name to the site's server
    configuration, re-decides the origin lock and issues a certificate that covers it; poll `GET`. A
    refusal is a `422` whose `details[0].code` is `PARKED_INVALID`, `PARKED_OWN_DOMAIN`, `PARKED_TAKEN`,
    `PARKED_LIMIT`, `PARKED_CDN_ROUTE`, `PARKED_CDN_ROUTE_DNS`, `PARKED_CDN_ROUTE_ZONE`,
    `PARKED_NOT_FLEET`, `PARKED_STILL_REMOVING` (this site is still removing that name; retry in a
    minute) or `PARKED_SERVER_REMOVED`. Requires `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AddSiteParkedDomainBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteParkedDomain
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
    body: AddSiteParkedDomainBody,
) -> Response[Error | SiteParkedDomain]:
    """Serve this site on an extra domain as well.

     Validates the name, refuses one any other site uses, writes its `A` record when the organisation's
    own zone holds the name and otherwise answers the record to set, then answers `202`. When a CDN
    fronts the site the name must route through it (a zone the organisation holds with us, written
    proxied); any other name is refused with `PARKED_CDN_ROUTE` (a name under the site's own domain
    would work) or `PARKED_CDN_ROUTE_DNS` (the organisation holds no zone for the site's own domain,
    e.g. a preview host, so only moving the DNS or switching the CDN off helps) or
    `PARKED_CDN_ROUTE_ZONE` (the name's zone is already held with us on a DNS service the CDN cannot
    route through, so moving the DNS would not help; switch the CDN off). On a site still on its preview
    address any of the three starts a domain change instead (status `domain_change`), so a parked name
    never exposes the server around the CDN. A background job adds the name to the site's server
    configuration, re-decides the origin lock and issues a certificate that covers it; poll `GET`. A
    refusal is a `422` whose `details[0].code` is `PARKED_INVALID`, `PARKED_OWN_DOMAIN`, `PARKED_TAKEN`,
    `PARKED_LIMIT`, `PARKED_CDN_ROUTE`, `PARKED_CDN_ROUTE_DNS`, `PARKED_CDN_ROUTE_ZONE`,
    `PARKED_NOT_FLEET`, `PARKED_STILL_REMOVING` (this site is still removing that name; retry in a
    minute) or `PARKED_SERVER_REMOVED`. Requires `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AddSiteParkedDomainBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteParkedDomain]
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
    body: AddSiteParkedDomainBody,
) -> Error | SiteParkedDomain | None:
    """Serve this site on an extra domain as well.

     Validates the name, refuses one any other site uses, writes its `A` record when the organisation's
    own zone holds the name and otherwise answers the record to set, then answers `202`. When a CDN
    fronts the site the name must route through it (a zone the organisation holds with us, written
    proxied); any other name is refused with `PARKED_CDN_ROUTE` (a name under the site's own domain
    would work) or `PARKED_CDN_ROUTE_DNS` (the organisation holds no zone for the site's own domain,
    e.g. a preview host, so only moving the DNS or switching the CDN off helps) or
    `PARKED_CDN_ROUTE_ZONE` (the name's zone is already held with us on a DNS service the CDN cannot
    route through, so moving the DNS would not help; switch the CDN off). On a site still on its preview
    address any of the three starts a domain change instead (status `domain_change`), so a parked name
    never exposes the server around the CDN. A background job adds the name to the site's server
    configuration, re-decides the origin lock and issues a certificate that covers it; poll `GET`. A
    refusal is a `422` whose `details[0].code` is `PARKED_INVALID`, `PARKED_OWN_DOMAIN`, `PARKED_TAKEN`,
    `PARKED_LIMIT`, `PARKED_CDN_ROUTE`, `PARKED_CDN_ROUTE_DNS`, `PARKED_CDN_ROUTE_ZONE`,
    `PARKED_NOT_FLEET`, `PARKED_STILL_REMOVING` (this site is still removing that name; retry in a
    minute) or `PARKED_SERVER_REMOVED`. Requires `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AddSiteParkedDomainBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteParkedDomain
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
