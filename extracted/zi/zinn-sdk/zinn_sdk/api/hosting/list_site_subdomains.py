from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_subdomain_list import SiteSubdomainList
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/subdomains".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteSubdomainList | None:
    if response.status_code == 200:
        response_200 = SiteSubdomainList.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteSubdomainList]:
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
) -> Response[Error | SiteSubdomainList]:
    """List a site's subdomains.

     The subdomains served by the site's hosting package and the document root each one points at. ⛔
    Subdomains are the only surface here with a real **quantity** ceiling: `limit` is the lower of what
    the package template permits and what the customer bought, so `can_create` is arithmetic and not
    merely `permitted`.

    ⚖️ **On the Footprint-Free / PBN line the ceiling is the plan's `max_sites`, because a subdomain
    spends one of them** (owner ruling 2026-09-01). `limit` is then the site cap and `used` carries how
    much of it is already spent — by the customer's **sites as well as their subdomains** — so a client
    must render the caption from `used` and not from `data.length`.

    ⚖️ **On every other line (mainstream, app hosting) the ceiling is the plan's `subdomains` allowance
    plus every live `subdomains_10` pack (10 more each, USD 2.00 a month)** (owner ruling 2026-11-05).
    `used` counts the org's subdomains on those lines, `limit` is `null` when the plan states no cap,
    and a create at the cap is refused with `422 ALLOWANCE_EXCEEDED` (`details.limit`, `details.used`),
    whose message names the pack.

    Requires `sites.view`. `404` for a site with no managed hosting package and no own-fleet placement.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteSubdomainList]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteSubdomainList | None:
    """List a site's subdomains.

     The subdomains served by the site's hosting package and the document root each one points at. ⛔
    Subdomains are the only surface here with a real **quantity** ceiling: `limit` is the lower of what
    the package template permits and what the customer bought, so `can_create` is arithmetic and not
    merely `permitted`.

    ⚖️ **On the Footprint-Free / PBN line the ceiling is the plan's `max_sites`, because a subdomain
    spends one of them** (owner ruling 2026-09-01). `limit` is then the site cap and `used` carries how
    much of it is already spent — by the customer's **sites as well as their subdomains** — so a client
    must render the caption from `used` and not from `data.length`.

    ⚖️ **On every other line (mainstream, app hosting) the ceiling is the plan's `subdomains` allowance
    plus every live `subdomains_10` pack (10 more each, USD 2.00 a month)** (owner ruling 2026-11-05).
    `used` counts the org's subdomains on those lines, `limit` is `null` when the plan states no cap,
    and a create at the cap is refused with `422 ALLOWANCE_EXCEEDED` (`details.limit`, `details.used`),
    whose message names the pack.

    Requires `sites.view`. `404` for a site with no managed hosting package and no own-fleet placement.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteSubdomainList
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteSubdomainList]:
    """List a site's subdomains.

     The subdomains served by the site's hosting package and the document root each one points at. ⛔
    Subdomains are the only surface here with a real **quantity** ceiling: `limit` is the lower of what
    the package template permits and what the customer bought, so `can_create` is arithmetic and not
    merely `permitted`.

    ⚖️ **On the Footprint-Free / PBN line the ceiling is the plan's `max_sites`, because a subdomain
    spends one of them** (owner ruling 2026-09-01). `limit` is then the site cap and `used` carries how
    much of it is already spent — by the customer's **sites as well as their subdomains** — so a client
    must render the caption from `used` and not from `data.length`.

    ⚖️ **On every other line (mainstream, app hosting) the ceiling is the plan's `subdomains` allowance
    plus every live `subdomains_10` pack (10 more each, USD 2.00 a month)** (owner ruling 2026-11-05).
    `used` counts the org's subdomains on those lines, `limit` is `null` when the plan states no cap,
    and a create at the cap is refused with `422 ALLOWANCE_EXCEEDED` (`details.limit`, `details.used`),
    whose message names the pack.

    Requires `sites.view`. `404` for a site with no managed hosting package and no own-fleet placement.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteSubdomainList]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteSubdomainList | None:
    """List a site's subdomains.

     The subdomains served by the site's hosting package and the document root each one points at. ⛔
    Subdomains are the only surface here with a real **quantity** ceiling: `limit` is the lower of what
    the package template permits and what the customer bought, so `can_create` is arithmetic and not
    merely `permitted`.

    ⚖️ **On the Footprint-Free / PBN line the ceiling is the plan's `max_sites`, because a subdomain
    spends one of them** (owner ruling 2026-09-01). `limit` is then the site cap and `used` carries how
    much of it is already spent — by the customer's **sites as well as their subdomains** — so a client
    must render the caption from `used` and not from `data.length`.

    ⚖️ **On every other line (mainstream, app hosting) the ceiling is the plan's `subdomains` allowance
    plus every live `subdomains_10` pack (10 more each, USD 2.00 a month)** (owner ruling 2026-11-05).
    `used` counts the org's subdomains on those lines, `limit` is `null` when the plan states no cap,
    and a create at the cap is refused with `422 ALLOWANCE_EXCEEDED` (`details.limit`, `details.used`),
    whose message names the pack.

    Requires `sites.view`. `404` for a site with no managed hosting package and no own-fleet placement.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteSubdomainList
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
