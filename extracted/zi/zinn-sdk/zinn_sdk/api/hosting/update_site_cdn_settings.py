from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_cdn_settings import SiteCdnSettings
from ...models.site_cdn_settings_update import SiteCdnSettingsUpdate
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteCdnSettingsUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/cdn/settings".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteCdnSettings | None:
    if response.status_code == 200:
        response_200 = SiteCdnSettings.from_dict(response.json())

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
) -> Response[Error | SiteCdnSettings]:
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
    body: SiteCdnSettingsUpdate,
) -> Response[Error | SiteCdnSettings]:
    """Change a site's CDN zone settings.

     A **merge**: only the fields present in the body are changed and an absent field is left alone —
    never reset to a default. A client written before a setting existed must not switch it off on every
    save.

    The body carries settings and nothing else. `additionalProperties: false` is load-bearing rather
    than tidy: these are pooled CDN accounts holding other customers' zones and a Cloudflare zone
    resolves **by name alone**, so a body key named `domain` or `zone_id` must be refused rather than
    silently discarded. The hostname is always read off the site row.

    `ssl_mode` deliberately does not accept Cloudflare's `flexible`, which leaves the edge-to-origin leg
    in plaintext. An empty body is a `422`, not a no-op success. A provider without these controls is a
    `422` with code `UNSUPPORTED_BY_PROVIDER` — a save that reported success having changed nothing
    would be worse than a refusal. Every setting here is zone-wide, so a site on a shared preview
    address (whose zone serves other sites too) is a `422` before any provider call; reading still
    works. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnSettingsUpdate): A **partial** update — send only what should change. An
            absent field is left alone, never reset, so a client that predates a setting cannot switch
            it off. Unknown properties are refused rather than discarded: on a pooled CDN account a
            zone resolves by name alone, so a body key that looked like a hostname must be impossible
            to submit quietly.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnSettings]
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
    body: SiteCdnSettingsUpdate,
) -> Error | SiteCdnSettings | None:
    """Change a site's CDN zone settings.

     A **merge**: only the fields present in the body are changed and an absent field is left alone —
    never reset to a default. A client written before a setting existed must not switch it off on every
    save.

    The body carries settings and nothing else. `additionalProperties: false` is load-bearing rather
    than tidy: these are pooled CDN accounts holding other customers' zones and a Cloudflare zone
    resolves **by name alone**, so a body key named `domain` or `zone_id` must be refused rather than
    silently discarded. The hostname is always read off the site row.

    `ssl_mode` deliberately does not accept Cloudflare's `flexible`, which leaves the edge-to-origin leg
    in plaintext. An empty body is a `422`, not a no-op success. A provider without these controls is a
    `422` with code `UNSUPPORTED_BY_PROVIDER` — a save that reported success having changed nothing
    would be worse than a refusal. Every setting here is zone-wide, so a site on a shared preview
    address (whose zone serves other sites too) is a `422` before any provider call; reading still
    works. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnSettingsUpdate): A **partial** update — send only what should change. An
            absent field is left alone, never reset, so a client that predates a setting cannot switch
            it off. Unknown properties are refused rather than discarded: on a pooled CDN account a
            zone resolves by name alone, so a body key that looked like a hostname must be impossible
            to submit quietly.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnSettings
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
    body: SiteCdnSettingsUpdate,
) -> Response[Error | SiteCdnSettings]:
    """Change a site's CDN zone settings.

     A **merge**: only the fields present in the body are changed and an absent field is left alone —
    never reset to a default. A client written before a setting existed must not switch it off on every
    save.

    The body carries settings and nothing else. `additionalProperties: false` is load-bearing rather
    than tidy: these are pooled CDN accounts holding other customers' zones and a Cloudflare zone
    resolves **by name alone**, so a body key named `domain` or `zone_id` must be refused rather than
    silently discarded. The hostname is always read off the site row.

    `ssl_mode` deliberately does not accept Cloudflare's `flexible`, which leaves the edge-to-origin leg
    in plaintext. An empty body is a `422`, not a no-op success. A provider without these controls is a
    `422` with code `UNSUPPORTED_BY_PROVIDER` — a save that reported success having changed nothing
    would be worse than a refusal. Every setting here is zone-wide, so a site on a shared preview
    address (whose zone serves other sites too) is a `422` before any provider call; reading still
    works. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnSettingsUpdate): A **partial** update — send only what should change. An
            absent field is left alone, never reset, so a client that predates a setting cannot switch
            it off. Unknown properties are refused rather than discarded: on a pooled CDN account a
            zone resolves by name alone, so a body key that looked like a hostname must be impossible
            to submit quietly.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnSettings]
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
    body: SiteCdnSettingsUpdate,
) -> Error | SiteCdnSettings | None:
    """Change a site's CDN zone settings.

     A **merge**: only the fields present in the body are changed and an absent field is left alone —
    never reset to a default. A client written before a setting existed must not switch it off on every
    save.

    The body carries settings and nothing else. `additionalProperties: false` is load-bearing rather
    than tidy: these are pooled CDN accounts holding other customers' zones and a Cloudflare zone
    resolves **by name alone**, so a body key named `domain` or `zone_id` must be refused rather than
    silently discarded. The hostname is always read off the site row.

    `ssl_mode` deliberately does not accept Cloudflare's `flexible`, which leaves the edge-to-origin leg
    in plaintext. An empty body is a `422`, not a no-op success. A provider without these controls is a
    `422` with code `UNSUPPORTED_BY_PROVIDER` — a save that reported success having changed nothing
    would be worse than a refusal. Every setting here is zone-wide, so a site on a shared preview
    address (whose zone serves other sites too) is a `422` before any provider call; reading still
    works. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnSettingsUpdate): A **partial** update — send only what should change. An
            absent field is left alone, never reset, so a client that predates a setting cannot switch
            it off. Unknown properties are refused rather than discarded: on a pooled CDN account a
            zone resolves by name alone, so a body key that looked like a hostname must be impossible
            to submit quietly.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnSettings
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
