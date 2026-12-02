from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_site_servers_response_200 import ListSiteServersResponse200
from ...models.site_status import SiteStatus
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    status: SiteStatus | Unset = UNSET,
    product_line: str | Unset = UNSET,
    group: UUID | Unset = UNSET,
    search: str | Unset = UNSET,
    x_zinn_org: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(x_zinn_org, Unset):
        headers["X-Zinn-Org"] = str(x_zinn_org)

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    params["product_line"] = product_line

    json_group: str | Unset = UNSET
    if not isinstance(group, Unset):
        json_group = str(group)
    params["group"] = json_group

    params["search"] = search

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/servers",
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListSiteServersResponse200 | None:
    if response.status_code == 200:
        response_200 = ListSiteServersResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | ListSiteServersResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    status: SiteStatus | Unset = UNSET,
    product_line: str | Unset = UNSET,
    group: UUID | Unset = UNSET,
    search: str | Unset = UNSET,
    x_zinn_org: UUID | Unset = UNSET,
) -> Response[Error | ListSiteServersResponse200]:
    """The servers the caller's sites run on, with how many sites each.

     ⚖️ Owner decision D43 (s1006): the site list shows *"sites on servers with clear labels"*, and a
    customer with thousands of sites needs the inverse question — which of my sites are on this server?
    This is the option list for `listSites`'s `server` filter.

    It applies the same scope and filters as `listSites` (`org_id`, `status`, `product_line`, `group`,
    `search`), so each `sites` count is exactly the number of rows `listSites?server=<key>` returns. One
    grouped read over the placement columns: a handful of entries however many sites the organization
    has.

    A server on our own fleet is named by **region and number** (`fleet:hel1-1`, rendered "Helsinki
    server 1"); its hostname and id are platform infrastructure and are never returned. A customer's own
    server and connected panel carry the name the customer gave them.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (SiteStatus | Unset): A site's lifecycle state (docs/04 §3). A newly created site
            is `pending` until the provisioning workflow picks it up; `deleted` is terminal.

            `restricted` and `quarantined` are the graduated **enforcement** rungs (docs/12 §6, #558)
            — states a site is put into because of a signal about it, rather than points in its own
            lifecycle. A `restricted` site **is still serving**: it has lost outbound mail, cron and
            every state-changing HTTP method (so writes, logins and checkout are refused), which is
            the rung a compromised site is put on while its owner cleans it. A `quarantined` site is
            offline **and** execution-disabled, with its files held as evidence — used for a confirmed
            compromise, and reached immediately for confirmed phishing.

            ⛔ Recovery from `quarantined` lands on `restricted`, never straight on `active`: docs/12
            §6 reverses quarantine after "cleanup **and review**", and the next clean scan completes
            the promotion.
        product_line (str | Unset):
        group (UUID | Unset):
        search (str | Unset):
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListSiteServersResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        status=status,
        product_line=product_line,
        group=group,
        search=search,
        x_zinn_org=x_zinn_org,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    status: SiteStatus | Unset = UNSET,
    product_line: str | Unset = UNSET,
    group: UUID | Unset = UNSET,
    search: str | Unset = UNSET,
    x_zinn_org: UUID | Unset = UNSET,
) -> Error | ListSiteServersResponse200 | None:
    """The servers the caller's sites run on, with how many sites each.

     ⚖️ Owner decision D43 (s1006): the site list shows *"sites on servers with clear labels"*, and a
    customer with thousands of sites needs the inverse question — which of my sites are on this server?
    This is the option list for `listSites`'s `server` filter.

    It applies the same scope and filters as `listSites` (`org_id`, `status`, `product_line`, `group`,
    `search`), so each `sites` count is exactly the number of rows `listSites?server=<key>` returns. One
    grouped read over the placement columns: a handful of entries however many sites the organization
    has.

    A server on our own fleet is named by **region and number** (`fleet:hel1-1`, rendered "Helsinki
    server 1"); its hostname and id are platform infrastructure and are never returned. A customer's own
    server and connected panel carry the name the customer gave them.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (SiteStatus | Unset): A site's lifecycle state (docs/04 §3). A newly created site
            is `pending` until the provisioning workflow picks it up; `deleted` is terminal.

            `restricted` and `quarantined` are the graduated **enforcement** rungs (docs/12 §6, #558)
            — states a site is put into because of a signal about it, rather than points in its own
            lifecycle. A `restricted` site **is still serving**: it has lost outbound mail, cron and
            every state-changing HTTP method (so writes, logins and checkout are refused), which is
            the rung a compromised site is put on while its owner cleans it. A `quarantined` site is
            offline **and** execution-disabled, with its files held as evidence — used for a confirmed
            compromise, and reached immediately for confirmed phishing.

            ⛔ Recovery from `quarantined` lands on `restricted`, never straight on `active`: docs/12
            §6 reverses quarantine after "cleanup **and review**", and the next clean scan completes
            the promotion.
        product_line (str | Unset):
        group (UUID | Unset):
        search (str | Unset):
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListSiteServersResponse200
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        status=status,
        product_line=product_line,
        group=group,
        search=search,
        x_zinn_org=x_zinn_org,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    status: SiteStatus | Unset = UNSET,
    product_line: str | Unset = UNSET,
    group: UUID | Unset = UNSET,
    search: str | Unset = UNSET,
    x_zinn_org: UUID | Unset = UNSET,
) -> Response[Error | ListSiteServersResponse200]:
    """The servers the caller's sites run on, with how many sites each.

     ⚖️ Owner decision D43 (s1006): the site list shows *"sites on servers with clear labels"*, and a
    customer with thousands of sites needs the inverse question — which of my sites are on this server?
    This is the option list for `listSites`'s `server` filter.

    It applies the same scope and filters as `listSites` (`org_id`, `status`, `product_line`, `group`,
    `search`), so each `sites` count is exactly the number of rows `listSites?server=<key>` returns. One
    grouped read over the placement columns: a handful of entries however many sites the organization
    has.

    A server on our own fleet is named by **region and number** (`fleet:hel1-1`, rendered "Helsinki
    server 1"); its hostname and id are platform infrastructure and are never returned. A customer's own
    server and connected panel carry the name the customer gave them.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (SiteStatus | Unset): A site's lifecycle state (docs/04 §3). A newly created site
            is `pending` until the provisioning workflow picks it up; `deleted` is terminal.

            `restricted` and `quarantined` are the graduated **enforcement** rungs (docs/12 §6, #558)
            — states a site is put into because of a signal about it, rather than points in its own
            lifecycle. A `restricted` site **is still serving**: it has lost outbound mail, cron and
            every state-changing HTTP method (so writes, logins and checkout are refused), which is
            the rung a compromised site is put on while its owner cleans it. A `quarantined` site is
            offline **and** execution-disabled, with its files held as evidence — used for a confirmed
            compromise, and reached immediately for confirmed phishing.

            ⛔ Recovery from `quarantined` lands on `restricted`, never straight on `active`: docs/12
            §6 reverses quarantine after "cleanup **and review**", and the next clean scan completes
            the promotion.
        product_line (str | Unset):
        group (UUID | Unset):
        search (str | Unset):
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListSiteServersResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        status=status,
        product_line=product_line,
        group=group,
        search=search,
        x_zinn_org=x_zinn_org,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    status: SiteStatus | Unset = UNSET,
    product_line: str | Unset = UNSET,
    group: UUID | Unset = UNSET,
    search: str | Unset = UNSET,
    x_zinn_org: UUID | Unset = UNSET,
) -> Error | ListSiteServersResponse200 | None:
    """The servers the caller's sites run on, with how many sites each.

     ⚖️ Owner decision D43 (s1006): the site list shows *"sites on servers with clear labels"*, and a
    customer with thousands of sites needs the inverse question — which of my sites are on this server?
    This is the option list for `listSites`'s `server` filter.

    It applies the same scope and filters as `listSites` (`org_id`, `status`, `product_line`, `group`,
    `search`), so each `sites` count is exactly the number of rows `listSites?server=<key>` returns. One
    grouped read over the placement columns: a handful of entries however many sites the organization
    has.

    A server on our own fleet is named by **region and number** (`fleet:hel1-1`, rendered "Helsinki
    server 1"); its hostname and id are platform infrastructure and are never returned. A customer's own
    server and connected panel carry the name the customer gave them.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (SiteStatus | Unset): A site's lifecycle state (docs/04 §3). A newly created site
            is `pending` until the provisioning workflow picks it up; `deleted` is terminal.

            `restricted` and `quarantined` are the graduated **enforcement** rungs (docs/12 §6, #558)
            — states a site is put into because of a signal about it, rather than points in its own
            lifecycle. A `restricted` site **is still serving**: it has lost outbound mail, cron and
            every state-changing HTTP method (so writes, logins and checkout are refused), which is
            the rung a compromised site is put on while its owner cleans it. A `quarantined` site is
            offline **and** execution-disabled, with its files held as evidence — used for a confirmed
            compromise, and reached immediately for confirmed phishing.

            ⛔ Recovery from `quarantined` lands on `restricted`, never straight on `active`: docs/12
            §6 reverses quarantine after "cleanup **and review**", and the next clean scan completes
            the promotion.
        product_line (str | Unset):
        group (UUID | Unset):
        search (str | Unset):
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListSiteServersResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            status=status,
            product_line=product_line,
            group=group,
            search=search,
            x_zinn_org=x_zinn_org,
        )
    ).parsed
