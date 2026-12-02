from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_cdn_profile import SiteCdnProfile
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/cdn/profile".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteCdnProfile | None:
    if response.status_code == 200:
        response_200 = SiteCdnProfile.from_dict(response.json())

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
) -> Response[Error | SiteCdnProfile]:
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
) -> Response[Error | SiteCdnProfile]:
    """Read a site's recommended CDN profile and where the zone has drifted from it.

     Every site is given a recommended edge configuration at provision time — settings plus ordered cache
    rules — chosen by product line and built entirely from **free** provider features. This reads what
    the provider currently has and names the difference.

    `drifted` lists the knobs whose live value differs from the recommendation, and includes
    `cache_rules` when a recommended rule is missing at the provider. A read **never** re-applies
    anything: a setting a customer or operator deliberately changed in the provider's own dashboard is
    shown as drift rather than silently overwritten, and putting it back is an explicit `POST`.

    `settings_supported` and `cache_rules_supported` are separate booleans because a provider may
    express one and not the other. A site that is not served through our CDN is a `404`. Requires
    `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnProfile]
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
) -> Error | SiteCdnProfile | None:
    """Read a site's recommended CDN profile and where the zone has drifted from it.

     Every site is given a recommended edge configuration at provision time — settings plus ordered cache
    rules — chosen by product line and built entirely from **free** provider features. This reads what
    the provider currently has and names the difference.

    `drifted` lists the knobs whose live value differs from the recommendation, and includes
    `cache_rules` when a recommended rule is missing at the provider. A read **never** re-applies
    anything: a setting a customer or operator deliberately changed in the provider's own dashboard is
    shown as drift rather than silently overwritten, and putting it back is an explicit `POST`.

    `settings_supported` and `cache_rules_supported` are separate booleans because a provider may
    express one and not the other. A site that is not served through our CDN is a `404`. Requires
    `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnProfile
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteCdnProfile]:
    """Read a site's recommended CDN profile and where the zone has drifted from it.

     Every site is given a recommended edge configuration at provision time — settings plus ordered cache
    rules — chosen by product line and built entirely from **free** provider features. This reads what
    the provider currently has and names the difference.

    `drifted` lists the knobs whose live value differs from the recommendation, and includes
    `cache_rules` when a recommended rule is missing at the provider. A read **never** re-applies
    anything: a setting a customer or operator deliberately changed in the provider's own dashboard is
    shown as drift rather than silently overwritten, and putting it back is an explicit `POST`.

    `settings_supported` and `cache_rules_supported` are separate booleans because a provider may
    express one and not the other. A site that is not served through our CDN is a `404`. Requires
    `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnProfile]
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
) -> Error | SiteCdnProfile | None:
    """Read a site's recommended CDN profile and where the zone has drifted from it.

     Every site is given a recommended edge configuration at provision time — settings plus ordered cache
    rules — chosen by product line and built entirely from **free** provider features. This reads what
    the provider currently has and names the difference.

    `drifted` lists the knobs whose live value differs from the recommendation, and includes
    `cache_rules` when a recommended rule is missing at the provider. A read **never** re-applies
    anything: a setting a customer or operator deliberately changed in the provider's own dashboard is
    shown as drift rather than silently overwritten, and putting it back is an explicit `POST`.

    `settings_supported` and `cache_rules_supported` are separate booleans because a provider may
    express one and not the other. A site that is not served through our CDN is a `404`. Requires
    `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnProfile
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
