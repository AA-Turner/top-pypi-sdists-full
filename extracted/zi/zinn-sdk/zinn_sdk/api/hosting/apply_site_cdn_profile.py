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
        "method": "post",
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
    """Re-apply the recommended CDN profile to a site's zone.

     Puts the zone back to our recommended settings and cache rules — the "reset to recommended defaults"
    action. Idempotent: applying a profile that is already in force changes nothing at the provider.

    There is **no request body**. These are pooled provider accounts carrying other customers' zones and
    a zone resolves by name alone, so the hostname is read from the site row and there is no field
    through which a neighbouring zone could be named.

    Settings are applied before cache rules, never the other way round: the rules include a cache-
    everything rule and the settings include the edge-to-origin TLS mode, so the reverse order would
    briefly cache pages fetched over a leg whose TLS mode had not yet been corrected. A provider that
    cannot express part of the profile is reported per capability in the response rather than failing
    the call. Requires `hosting.cdn.manage`.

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
    """Re-apply the recommended CDN profile to a site's zone.

     Puts the zone back to our recommended settings and cache rules — the "reset to recommended defaults"
    action. Idempotent: applying a profile that is already in force changes nothing at the provider.

    There is **no request body**. These are pooled provider accounts carrying other customers' zones and
    a zone resolves by name alone, so the hostname is read from the site row and there is no field
    through which a neighbouring zone could be named.

    Settings are applied before cache rules, never the other way round: the rules include a cache-
    everything rule and the settings include the edge-to-origin TLS mode, so the reverse order would
    briefly cache pages fetched over a leg whose TLS mode had not yet been corrected. A provider that
    cannot express part of the profile is reported per capability in the response rather than failing
    the call. Requires `hosting.cdn.manage`.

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
    """Re-apply the recommended CDN profile to a site's zone.

     Puts the zone back to our recommended settings and cache rules — the "reset to recommended defaults"
    action. Idempotent: applying a profile that is already in force changes nothing at the provider.

    There is **no request body**. These are pooled provider accounts carrying other customers' zones and
    a zone resolves by name alone, so the hostname is read from the site row and there is no field
    through which a neighbouring zone could be named.

    Settings are applied before cache rules, never the other way round: the rules include a cache-
    everything rule and the settings include the edge-to-origin TLS mode, so the reverse order would
    briefly cache pages fetched over a leg whose TLS mode had not yet been corrected. A provider that
    cannot express part of the profile is reported per capability in the response rather than failing
    the call. Requires `hosting.cdn.manage`.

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
    """Re-apply the recommended CDN profile to a site's zone.

     Puts the zone back to our recommended settings and cache rules — the "reset to recommended defaults"
    action. Idempotent: applying a profile that is already in force changes nothing at the provider.

    There is **no request body**. These are pooled provider accounts carrying other customers' zones and
    a zone resolves by name alone, so the hostname is read from the site row and there is no field
    through which a neighbouring zone could be named.

    Settings are applied before cache rules, never the other way round: the rules include a cache-
    everything rule and the settings include the edge-to-origin TLS mode, so the reverse order would
    briefly cache pages fetched over a leg whose TLS mode had not yet been corrected. A provider that
    cannot express part of the profile is reported per capability in the response rather than failing
    the call. Requires `hosting.cdn.manage`.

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
