from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_geo_restriction import SiteGeoRestriction
from ...models.site_geo_restriction_update import SiteGeoRestrictionUpdate
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteGeoRestrictionUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/geo-restriction".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteGeoRestriction | None:
    if response.status_code == 200:
        response_200 = SiteGeoRestriction.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteGeoRestriction]:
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
    body: SiteGeoRestrictionUpdate,
) -> Response[Error | SiteGeoRestriction]:
    """Restrict this site to chosen countries, or refuse named ones.

     **Convergent, and `mode` plus `countries` must be sent together.** The same list means "only these
    may enter" under `allow` and "only these are refused" under `block`, so a partial update that
    changed one field would invert who can reach the site without naming a country.

    **The rule is pushed to every layer that can carry it** — the CDN edge where the provider supports
    it, and the origin. A provider that cannot express the requested direction is reported in
    `edge.detail` and the rule is never quietly narrowed to fit it. When *no* layer can carry it the
    call is refused with `422` rather than storing an intent nothing enforces.

    **`exempt_search_engines` defaults to `true`, and you usually want it.** A single-country allow-list
    otherwise blocks Googlebot, which crawls from US addresses, and removes the site from search. It is
    honoured only where the provider verifies the crawler by forward/reverse DNS;
    `search_engines_exempt_at_edge` reports whether it is actually in force, which is not the same as
    whether it was requested.

    **This is a customer-visible, revenue-affecting switch** — a wrong country refuses every real
    visitor to a live site. Clients must confirm before sending, and every call is audit-logged with the
    acting principal. Requires **both** `hosting.cdn.manage` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteGeoRestrictionUpdate): The whole intent. `mode` and `countries` are sent
            together because the same list inverts meaning between the two modes.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteGeoRestriction]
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
    body: SiteGeoRestrictionUpdate,
) -> Error | SiteGeoRestriction | None:
    """Restrict this site to chosen countries, or refuse named ones.

     **Convergent, and `mode` plus `countries` must be sent together.** The same list means "only these
    may enter" under `allow` and "only these are refused" under `block`, so a partial update that
    changed one field would invert who can reach the site without naming a country.

    **The rule is pushed to every layer that can carry it** — the CDN edge where the provider supports
    it, and the origin. A provider that cannot express the requested direction is reported in
    `edge.detail` and the rule is never quietly narrowed to fit it. When *no* layer can carry it the
    call is refused with `422` rather than storing an intent nothing enforces.

    **`exempt_search_engines` defaults to `true`, and you usually want it.** A single-country allow-list
    otherwise blocks Googlebot, which crawls from US addresses, and removes the site from search. It is
    honoured only where the provider verifies the crawler by forward/reverse DNS;
    `search_engines_exempt_at_edge` reports whether it is actually in force, which is not the same as
    whether it was requested.

    **This is a customer-visible, revenue-affecting switch** — a wrong country refuses every real
    visitor to a live site. Clients must confirm before sending, and every call is audit-logged with the
    acting principal. Requires **both** `hosting.cdn.manage` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteGeoRestrictionUpdate): The whole intent. `mode` and `countries` are sent
            together because the same list inverts meaning between the two modes.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteGeoRestriction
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
    body: SiteGeoRestrictionUpdate,
) -> Response[Error | SiteGeoRestriction]:
    """Restrict this site to chosen countries, or refuse named ones.

     **Convergent, and `mode` plus `countries` must be sent together.** The same list means "only these
    may enter" under `allow` and "only these are refused" under `block`, so a partial update that
    changed one field would invert who can reach the site without naming a country.

    **The rule is pushed to every layer that can carry it** — the CDN edge where the provider supports
    it, and the origin. A provider that cannot express the requested direction is reported in
    `edge.detail` and the rule is never quietly narrowed to fit it. When *no* layer can carry it the
    call is refused with `422` rather than storing an intent nothing enforces.

    **`exempt_search_engines` defaults to `true`, and you usually want it.** A single-country allow-list
    otherwise blocks Googlebot, which crawls from US addresses, and removes the site from search. It is
    honoured only where the provider verifies the crawler by forward/reverse DNS;
    `search_engines_exempt_at_edge` reports whether it is actually in force, which is not the same as
    whether it was requested.

    **This is a customer-visible, revenue-affecting switch** — a wrong country refuses every real
    visitor to a live site. Clients must confirm before sending, and every call is audit-logged with the
    acting principal. Requires **both** `hosting.cdn.manage` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteGeoRestrictionUpdate): The whole intent. `mode` and `countries` are sent
            together because the same list inverts meaning between the two modes.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteGeoRestriction]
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
    body: SiteGeoRestrictionUpdate,
) -> Error | SiteGeoRestriction | None:
    """Restrict this site to chosen countries, or refuse named ones.

     **Convergent, and `mode` plus `countries` must be sent together.** The same list means "only these
    may enter" under `allow` and "only these are refused" under `block`, so a partial update that
    changed one field would invert who can reach the site without naming a country.

    **The rule is pushed to every layer that can carry it** — the CDN edge where the provider supports
    it, and the origin. A provider that cannot express the requested direction is reported in
    `edge.detail` and the rule is never quietly narrowed to fit it. When *no* layer can carry it the
    call is refused with `422` rather than storing an intent nothing enforces.

    **`exempt_search_engines` defaults to `true`, and you usually want it.** A single-country allow-list
    otherwise blocks Googlebot, which crawls from US addresses, and removes the site from search. It is
    honoured only where the provider verifies the crawler by forward/reverse DNS;
    `search_engines_exempt_at_edge` reports whether it is actually in force, which is not the same as
    whether it was requested.

    **This is a customer-visible, revenue-affecting switch** — a wrong country refuses every real
    visitor to a live site. Clients must confirm before sending, and every call is audit-logged with the
    acting principal. Requires **both** `hosting.cdn.manage` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteGeoRestrictionUpdate): The whole intent. `mode` and `countries` are sent
            together because the same list inverts meaning between the two modes.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteGeoRestriction
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
