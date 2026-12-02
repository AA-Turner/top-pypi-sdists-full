from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_visit_usage import SiteVisitUsage
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/usage".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteVisitUsage | None:
    if response.status_code == 200:
        response_200 = SiteVisitUsage.from_dict(response.json())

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
) -> Response[Error | SiteVisitUsage]:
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
) -> Response[Error | SiteVisitUsage]:
    """Get one site's metered visits for the current billing period.

     This site's billable page views so far this billing period, alongside the organisation-wide
    allowance they count against. RLS-scoped to a site the caller can view (`sites.view`); an out-of-
    scope or unknown id is a `404`, exactly like `getSite`.

    **A visit is a human page view with bots excluded** (owner ruling 2026-08-11). Crawlers, automated
    agents, assets, redirects and error responses are all excluded, and `excludedPageViews` reports how
    many were — the rule is published so a customer can check it rather than take it on trust.

    **The organisation's totals are returned with the site's own** because a site figure cannot be read
    without its denominator: 40,000 views is unremarkable on Agency Growth and a chargeable overage on
    Starter. The allowance is granted to the plan, not to the site, and is shared across every site that
    plan pays for.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteVisitUsage]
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
) -> Error | SiteVisitUsage | None:
    """Get one site's metered visits for the current billing period.

     This site's billable page views so far this billing period, alongside the organisation-wide
    allowance they count against. RLS-scoped to a site the caller can view (`sites.view`); an out-of-
    scope or unknown id is a `404`, exactly like `getSite`.

    **A visit is a human page view with bots excluded** (owner ruling 2026-08-11). Crawlers, automated
    agents, assets, redirects and error responses are all excluded, and `excludedPageViews` reports how
    many were — the rule is published so a customer can check it rather than take it on trust.

    **The organisation's totals are returned with the site's own** because a site figure cannot be read
    without its denominator: 40,000 views is unremarkable on Agency Growth and a chargeable overage on
    Starter. The allowance is granted to the plan, not to the site, and is shared across every site that
    plan pays for.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteVisitUsage
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteVisitUsage]:
    """Get one site's metered visits for the current billing period.

     This site's billable page views so far this billing period, alongside the organisation-wide
    allowance they count against. RLS-scoped to a site the caller can view (`sites.view`); an out-of-
    scope or unknown id is a `404`, exactly like `getSite`.

    **A visit is a human page view with bots excluded** (owner ruling 2026-08-11). Crawlers, automated
    agents, assets, redirects and error responses are all excluded, and `excludedPageViews` reports how
    many were — the rule is published so a customer can check it rather than take it on trust.

    **The organisation's totals are returned with the site's own** because a site figure cannot be read
    without its denominator: 40,000 views is unremarkable on Agency Growth and a chargeable overage on
    Starter. The allowance is granted to the plan, not to the site, and is shared across every site that
    plan pays for.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteVisitUsage]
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
) -> Error | SiteVisitUsage | None:
    """Get one site's metered visits for the current billing period.

     This site's billable page views so far this billing period, alongside the organisation-wide
    allowance they count against. RLS-scoped to a site the caller can view (`sites.view`); an out-of-
    scope or unknown id is a `404`, exactly like `getSite`.

    **A visit is a human page view with bots excluded** (owner ruling 2026-08-11). Crawlers, automated
    agents, assets, redirects and error responses are all excluded, and `excludedPageViews` reports how
    many were — the rule is published so a customer can check it rather than take it on trust.

    **The organisation's totals are returned with the site's own** because a site figure cannot be read
    without its denominator: 40,000 views is unremarkable on Agency Growth and a chargeable overage on
    Starter. The allowance is granted to the plan, not to the site, and is shared across every site that
    plan pays for.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteVisitUsage
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
