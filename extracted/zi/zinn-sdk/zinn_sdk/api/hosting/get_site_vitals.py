from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_vitals import SiteVitals
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/vitals".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteVitals | None:
    if response.status_code == 200:
        response_200 = SiteVitals.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SiteVitals]:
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
) -> Response[Error | SiteVitals]:
    """Get a site's homepage Core Web Vitals.

     The site's newest Core Web Vitals reading — LCP, CLS and INP for its **homepage**, with the "good /
    needs improvement / poor" band for each and for the reading as a whole. Backs the Performance tab's
    vitals card and the free SEO Basics tile, both of which are sold as included on every plan and every
    site. RLS-scoped to a site the caller can view (`sites.view`); an out-of-scope or unknown id is a
    `404`, exactly like `getSite`.

    **Homepage only, by design.** Every surface that sells this sells *homepage* Core Web Vitals.
    Measuring every URL of every site is a different product.

    **Collection is asynchronous.** Readings are taken off the request path by a scheduled collector and
    read back here — a live Lighthouse run would be a 20-second uncached external call on a tab that
    mounts for every site (CLAUDE.md §2.16). Until a site has been measured, `available` is `false`,
    every metric is `null` and every band is `unknown`.

    **`source` must be rendered.** A `lab` reading is a synthetic Lighthouse run; a `field` reading is
    what real Chrome users experienced (Chrome UX Report) and is what Google ranks on. Field data does
    not exist for sites below CrUX's traffic threshold — which is most low-traffic sites — so `lab` is
    the coverage tier. Presenting a lab score as though real users produced it is a false claim about
    what visitors experienced, so clients must label which one they are showing.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteVitals]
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
) -> Error | SiteVitals | None:
    """Get a site's homepage Core Web Vitals.

     The site's newest Core Web Vitals reading — LCP, CLS and INP for its **homepage**, with the "good /
    needs improvement / poor" band for each and for the reading as a whole. Backs the Performance tab's
    vitals card and the free SEO Basics tile, both of which are sold as included on every plan and every
    site. RLS-scoped to a site the caller can view (`sites.view`); an out-of-scope or unknown id is a
    `404`, exactly like `getSite`.

    **Homepage only, by design.** Every surface that sells this sells *homepage* Core Web Vitals.
    Measuring every URL of every site is a different product.

    **Collection is asynchronous.** Readings are taken off the request path by a scheduled collector and
    read back here — a live Lighthouse run would be a 20-second uncached external call on a tab that
    mounts for every site (CLAUDE.md §2.16). Until a site has been measured, `available` is `false`,
    every metric is `null` and every band is `unknown`.

    **`source` must be rendered.** A `lab` reading is a synthetic Lighthouse run; a `field` reading is
    what real Chrome users experienced (Chrome UX Report) and is what Google ranks on. Field data does
    not exist for sites below CrUX's traffic threshold — which is most low-traffic sites — so `lab` is
    the coverage tier. Presenting a lab score as though real users produced it is a false claim about
    what visitors experienced, so clients must label which one they are showing.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteVitals
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteVitals]:
    """Get a site's homepage Core Web Vitals.

     The site's newest Core Web Vitals reading — LCP, CLS and INP for its **homepage**, with the "good /
    needs improvement / poor" band for each and for the reading as a whole. Backs the Performance tab's
    vitals card and the free SEO Basics tile, both of which are sold as included on every plan and every
    site. RLS-scoped to a site the caller can view (`sites.view`); an out-of-scope or unknown id is a
    `404`, exactly like `getSite`.

    **Homepage only, by design.** Every surface that sells this sells *homepage* Core Web Vitals.
    Measuring every URL of every site is a different product.

    **Collection is asynchronous.** Readings are taken off the request path by a scheduled collector and
    read back here — a live Lighthouse run would be a 20-second uncached external call on a tab that
    mounts for every site (CLAUDE.md §2.16). Until a site has been measured, `available` is `false`,
    every metric is `null` and every band is `unknown`.

    **`source` must be rendered.** A `lab` reading is a synthetic Lighthouse run; a `field` reading is
    what real Chrome users experienced (Chrome UX Report) and is what Google ranks on. Field data does
    not exist for sites below CrUX's traffic threshold — which is most low-traffic sites — so `lab` is
    the coverage tier. Presenting a lab score as though real users produced it is a false claim about
    what visitors experienced, so clients must label which one they are showing.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteVitals]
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
) -> Error | SiteVitals | None:
    """Get a site's homepage Core Web Vitals.

     The site's newest Core Web Vitals reading — LCP, CLS and INP for its **homepage**, with the "good /
    needs improvement / poor" band for each and for the reading as a whole. Backs the Performance tab's
    vitals card and the free SEO Basics tile, both of which are sold as included on every plan and every
    site. RLS-scoped to a site the caller can view (`sites.view`); an out-of-scope or unknown id is a
    `404`, exactly like `getSite`.

    **Homepage only, by design.** Every surface that sells this sells *homepage* Core Web Vitals.
    Measuring every URL of every site is a different product.

    **Collection is asynchronous.** Readings are taken off the request path by a scheduled collector and
    read back here — a live Lighthouse run would be a 20-second uncached external call on a tab that
    mounts for every site (CLAUDE.md §2.16). Until a site has been measured, `available` is `false`,
    every metric is `null` and every band is `unknown`.

    **`source` must be rendered.** A `lab` reading is a synthetic Lighthouse run; a `field` reading is
    what real Chrome users experienced (Chrome UX Report) and is what Google ranks on. Field data does
    not exist for sites below CrUX's traffic threshold — which is most low-traffic sites — so `lab` is
    the coverage tier. Presenting a lab score as though real users produced it is a false claim about
    what visitors experienced, so clients must label which one they are showing.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteVitals
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
