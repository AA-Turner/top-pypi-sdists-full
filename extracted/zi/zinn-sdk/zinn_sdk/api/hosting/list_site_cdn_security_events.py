from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_cdn_security_events import SiteCdnSecurityEvents
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    hours: int | Unset = 24,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["hours"] = hours

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/cdn/security-events".format(
            site_id=quote(str(site_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteCdnSecurityEvents | None:
    if response.status_code == 200:
        response_200 = SiteCdnSecurityEvents.from_dict(response.json())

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
) -> Response[Error | SiteCdnSecurityEvents]:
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
    hours: int | Unset = 24,
) -> Response[Error | SiteCdnSecurityEvents]:
    """List what the edge blocked or challenged for a site, and why.

     Requests the edge network acted on for the site's own hostnames (blocked, challenged, skipped or
    logged), most recent first, at most 100. `hours` is 1 to 24 (the provider keeps one day on the free
    plan) and defaults to 24. `feature` names the feature that acted (custom rule, rate limit, Under
    Attack, browser check ...) and `rule` the rule's description. Cached for a minute. `supported` is
    `false` when the site's CDN cannot report events. A site on a shared preview zone is refused with
    `422` (`refusal.edge.siteUsesSharedPreview2`): that zone's log belongs to every site on it. Requires
    `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        hours (int | Unset):  Default: 24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnSecurityEvents]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        hours=hours,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    hours: int | Unset = 24,
) -> Error | SiteCdnSecurityEvents | None:
    """List what the edge blocked or challenged for a site, and why.

     Requests the edge network acted on for the site's own hostnames (blocked, challenged, skipped or
    logged), most recent first, at most 100. `hours` is 1 to 24 (the provider keeps one day on the free
    plan) and defaults to 24. `feature` names the feature that acted (custom rule, rate limit, Under
    Attack, browser check ...) and `rule` the rule's description. Cached for a minute. `supported` is
    `false` when the site's CDN cannot report events. A site on a shared preview zone is refused with
    `422` (`refusal.edge.siteUsesSharedPreview2`): that zone's log belongs to every site on it. Requires
    `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        hours (int | Unset):  Default: 24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnSecurityEvents
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        hours=hours,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    hours: int | Unset = 24,
) -> Response[Error | SiteCdnSecurityEvents]:
    """List what the edge blocked or challenged for a site, and why.

     Requests the edge network acted on for the site's own hostnames (blocked, challenged, skipped or
    logged), most recent first, at most 100. `hours` is 1 to 24 (the provider keeps one day on the free
    plan) and defaults to 24. `feature` names the feature that acted (custom rule, rate limit, Under
    Attack, browser check ...) and `rule` the rule's description. Cached for a minute. `supported` is
    `false` when the site's CDN cannot report events. A site on a shared preview zone is refused with
    `422` (`refusal.edge.siteUsesSharedPreview2`): that zone's log belongs to every site on it. Requires
    `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        hours (int | Unset):  Default: 24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnSecurityEvents]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        hours=hours,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    hours: int | Unset = 24,
) -> Error | SiteCdnSecurityEvents | None:
    """List what the edge blocked or challenged for a site, and why.

     Requests the edge network acted on for the site's own hostnames (blocked, challenged, skipped or
    logged), most recent first, at most 100. `hours` is 1 to 24 (the provider keeps one day on the free
    plan) and defaults to 24. `feature` names the feature that acted (custom rule, rate limit, Under
    Attack, browser check ...) and `rule` the rule's description. Cached for a minute. `supported` is
    `false` when the site's CDN cannot report events. A site on a shared preview zone is refused with
    `422` (`refusal.edge.siteUsesSharedPreview2`): that zone's log belongs to every site on it. Requires
    `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        hours (int | Unset):  Default: 24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnSecurityEvents
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            hours=hours,
        )
    ).parsed
