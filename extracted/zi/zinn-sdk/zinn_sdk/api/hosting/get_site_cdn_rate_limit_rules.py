from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_cdn_rate_limit_rules import SiteCdnRateLimitRules
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/cdn/rate-limit-rules".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteCdnRateLimitRules | None:
    if response.status_code == 200:
        response_200 = SiteCdnRateLimitRules.from_dict(response.json())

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

    if response.status_code == 502:
        response_502 = Error.from_dict(response.json())

        return response_502

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteCdnRateLimitRules]:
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
) -> Response[Error | SiteCdnRateLimitRules]:
    """Read a site's edge rate-limit rules and what the network plan allows.

     Each rule blocks (or, where the plan allows, challenges) a visitor IP that requests `path` (exactly,
    or anything under it with `match: prefix`) more than `requests_per_period` times inside
    `period_seconds`, for `timeout_seconds`. Rules are scoped to the site's own hostnames. The login-
    page rate limit (`/cdn/login-rate-limit`) is the rule with id `login`: one rule, two views. `limits`
    is the zone plan's allowance: `max_rules` per zone, of which `used_elsewhere` are held by rules that
    are not this site's (another site on the same zone, or one made at the provider), leaving
    `available_rules`; and the `periods`, `timeouts` and `actions` the plan accepts. On the free plan
    that is one rule, 10 seconds and block only (measured). `supported` is `false` when the site's CDN
    cannot express rate-limiting rules or the site is on a shared preview zone. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnRateLimitRules]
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
) -> Error | SiteCdnRateLimitRules | None:
    """Read a site's edge rate-limit rules and what the network plan allows.

     Each rule blocks (or, where the plan allows, challenges) a visitor IP that requests `path` (exactly,
    or anything under it with `match: prefix`) more than `requests_per_period` times inside
    `period_seconds`, for `timeout_seconds`. Rules are scoped to the site's own hostnames. The login-
    page rate limit (`/cdn/login-rate-limit`) is the rule with id `login`: one rule, two views. `limits`
    is the zone plan's allowance: `max_rules` per zone, of which `used_elsewhere` are held by rules that
    are not this site's (another site on the same zone, or one made at the provider), leaving
    `available_rules`; and the `periods`, `timeouts` and `actions` the plan accepts. On the free plan
    that is one rule, 10 seconds and block only (measured). `supported` is `false` when the site's CDN
    cannot express rate-limiting rules or the site is on a shared preview zone. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnRateLimitRules
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteCdnRateLimitRules]:
    """Read a site's edge rate-limit rules and what the network plan allows.

     Each rule blocks (or, where the plan allows, challenges) a visitor IP that requests `path` (exactly,
    or anything under it with `match: prefix`) more than `requests_per_period` times inside
    `period_seconds`, for `timeout_seconds`. Rules are scoped to the site's own hostnames. The login-
    page rate limit (`/cdn/login-rate-limit`) is the rule with id `login`: one rule, two views. `limits`
    is the zone plan's allowance: `max_rules` per zone, of which `used_elsewhere` are held by rules that
    are not this site's (another site on the same zone, or one made at the provider), leaving
    `available_rules`; and the `periods`, `timeouts` and `actions` the plan accepts. On the free plan
    that is one rule, 10 seconds and block only (measured). `supported` is `false` when the site's CDN
    cannot express rate-limiting rules or the site is on a shared preview zone. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnRateLimitRules]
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
) -> Error | SiteCdnRateLimitRules | None:
    """Read a site's edge rate-limit rules and what the network plan allows.

     Each rule blocks (or, where the plan allows, challenges) a visitor IP that requests `path` (exactly,
    or anything under it with `match: prefix`) more than `requests_per_period` times inside
    `period_seconds`, for `timeout_seconds`. Rules are scoped to the site's own hostnames. The login-
    page rate limit (`/cdn/login-rate-limit`) is the rule with id `login`: one rule, two views. `limits`
    is the zone plan's allowance: `max_rules` per zone, of which `used_elsewhere` are held by rules that
    are not this site's (another site on the same zone, or one made at the provider), leaving
    `available_rules`; and the `periods`, `timeouts` and `actions` the plan accepts. On the free plan
    that is one rule, 10 seconds and block only (measured). `supported` is `false` when the site's CDN
    cannot express rate-limiting rules or the site is on a shared preview zone. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnRateLimitRules
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
