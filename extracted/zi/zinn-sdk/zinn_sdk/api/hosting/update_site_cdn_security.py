from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_cdn_security import SiteCdnSecurity
from ...models.site_cdn_security_update import SiteCdnSecurityUpdate
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteCdnSecurityUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/cdn/security".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteCdnSecurity | None:
    if response.status_code == 200:
        response_200 = SiteCdnSecurity.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | SiteCdnSecurity]:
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
    body: SiteCdnSecurityUpdate,
) -> Response[Error | SiteCdnSecurity]:
    """Change a site's CDN security and bot settings.

     A **merge**: only the fields present are changed. A full-object write would turn a customer's AI-
    crawler policy off every time they changed their security level.

    The body carries settings and nothing else — `additionalProperties: false`, for the reason `PUT
    /v1/sites/{siteId}/cdn/settings` gives: these are pooled CDN accounts and a Cloudflare zone resolves
    by name alone, so a body key named `domain` or `zone_id` must be refused rather than discarded.

    The result is read back from the provider rather than echoed, because the provider silently ignores
    a bot control a zone's plan does not include — "we asked" and "it changed" are different facts.
    Requires `hosting.cdn.manage`.

    **Bot management is a sold entitlement (`protection_tier`).** Turning `bot_fight_mode` on, or
    setting `ai_bots_protection`/`crawler_protection` to `block` or `managed_challenge`, needs a plan
    that includes it and otherwise answers a plan refusal naming the tier held and the tier needed.

    Three things are deliberately NOT gated. Turning any control **off** is free on every plan — a
    customer whose plan changed must always be able to reach the floor rather than be stranded with a
    setting they cannot undo. `allow` is an explicit relaxation, not protection, so it is free too. And
    `security_level: under_attack` is free on every plan, for ever: it is the emergency DDoS response,
    and refusing it to a customer under active attack because of their plan is not a product decision
    this platform will make.

    **Bot Fight Mode is opt-in.** The platform never switches it on, and it can challenge automated
    traffic a site depends on — uptime monitors, payment callbacks and some crawlers. Switching it on
    for a site the platform itself runs answers `422` before anything reaches the provider.

    **Every field is zone-wide.** A site on a shared preview address is served by a zone every other
    preview site uses, so a write for it answers `422` before anything reaches the provider.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnSecurityUpdate): A partial update. Every field is optional and an absent
            field is left alone, never reset — a client written before a control existed must not
            switch it off on save.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnSecurity]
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
    body: SiteCdnSecurityUpdate,
) -> Error | SiteCdnSecurity | None:
    """Change a site's CDN security and bot settings.

     A **merge**: only the fields present are changed. A full-object write would turn a customer's AI-
    crawler policy off every time they changed their security level.

    The body carries settings and nothing else — `additionalProperties: false`, for the reason `PUT
    /v1/sites/{siteId}/cdn/settings` gives: these are pooled CDN accounts and a Cloudflare zone resolves
    by name alone, so a body key named `domain` or `zone_id` must be refused rather than discarded.

    The result is read back from the provider rather than echoed, because the provider silently ignores
    a bot control a zone's plan does not include — "we asked" and "it changed" are different facts.
    Requires `hosting.cdn.manage`.

    **Bot management is a sold entitlement (`protection_tier`).** Turning `bot_fight_mode` on, or
    setting `ai_bots_protection`/`crawler_protection` to `block` or `managed_challenge`, needs a plan
    that includes it and otherwise answers a plan refusal naming the tier held and the tier needed.

    Three things are deliberately NOT gated. Turning any control **off** is free on every plan — a
    customer whose plan changed must always be able to reach the floor rather than be stranded with a
    setting they cannot undo. `allow` is an explicit relaxation, not protection, so it is free too. And
    `security_level: under_attack` is free on every plan, for ever: it is the emergency DDoS response,
    and refusing it to a customer under active attack because of their plan is not a product decision
    this platform will make.

    **Bot Fight Mode is opt-in.** The platform never switches it on, and it can challenge automated
    traffic a site depends on — uptime monitors, payment callbacks and some crawlers. Switching it on
    for a site the platform itself runs answers `422` before anything reaches the provider.

    **Every field is zone-wide.** A site on a shared preview address is served by a zone every other
    preview site uses, so a write for it answers `422` before anything reaches the provider.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnSecurityUpdate): A partial update. Every field is optional and an absent
            field is left alone, never reset — a client written before a control existed must not
            switch it off on save.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnSecurity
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
    body: SiteCdnSecurityUpdate,
) -> Response[Error | SiteCdnSecurity]:
    """Change a site's CDN security and bot settings.

     A **merge**: only the fields present are changed. A full-object write would turn a customer's AI-
    crawler policy off every time they changed their security level.

    The body carries settings and nothing else — `additionalProperties: false`, for the reason `PUT
    /v1/sites/{siteId}/cdn/settings` gives: these are pooled CDN accounts and a Cloudflare zone resolves
    by name alone, so a body key named `domain` or `zone_id` must be refused rather than discarded.

    The result is read back from the provider rather than echoed, because the provider silently ignores
    a bot control a zone's plan does not include — "we asked" and "it changed" are different facts.
    Requires `hosting.cdn.manage`.

    **Bot management is a sold entitlement (`protection_tier`).** Turning `bot_fight_mode` on, or
    setting `ai_bots_protection`/`crawler_protection` to `block` or `managed_challenge`, needs a plan
    that includes it and otherwise answers a plan refusal naming the tier held and the tier needed.

    Three things are deliberately NOT gated. Turning any control **off** is free on every plan — a
    customer whose plan changed must always be able to reach the floor rather than be stranded with a
    setting they cannot undo. `allow` is an explicit relaxation, not protection, so it is free too. And
    `security_level: under_attack` is free on every plan, for ever: it is the emergency DDoS response,
    and refusing it to a customer under active attack because of their plan is not a product decision
    this platform will make.

    **Bot Fight Mode is opt-in.** The platform never switches it on, and it can challenge automated
    traffic a site depends on — uptime monitors, payment callbacks and some crawlers. Switching it on
    for a site the platform itself runs answers `422` before anything reaches the provider.

    **Every field is zone-wide.** A site on a shared preview address is served by a zone every other
    preview site uses, so a write for it answers `422` before anything reaches the provider.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnSecurityUpdate): A partial update. Every field is optional and an absent
            field is left alone, never reset — a client written before a control existed must not
            switch it off on save.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnSecurity]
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
    body: SiteCdnSecurityUpdate,
) -> Error | SiteCdnSecurity | None:
    """Change a site's CDN security and bot settings.

     A **merge**: only the fields present are changed. A full-object write would turn a customer's AI-
    crawler policy off every time they changed their security level.

    The body carries settings and nothing else — `additionalProperties: false`, for the reason `PUT
    /v1/sites/{siteId}/cdn/settings` gives: these are pooled CDN accounts and a Cloudflare zone resolves
    by name alone, so a body key named `domain` or `zone_id` must be refused rather than discarded.

    The result is read back from the provider rather than echoed, because the provider silently ignores
    a bot control a zone's plan does not include — "we asked" and "it changed" are different facts.
    Requires `hosting.cdn.manage`.

    **Bot management is a sold entitlement (`protection_tier`).** Turning `bot_fight_mode` on, or
    setting `ai_bots_protection`/`crawler_protection` to `block` or `managed_challenge`, needs a plan
    that includes it and otherwise answers a plan refusal naming the tier held and the tier needed.

    Three things are deliberately NOT gated. Turning any control **off** is free on every plan — a
    customer whose plan changed must always be able to reach the floor rather than be stranded with a
    setting they cannot undo. `allow` is an explicit relaxation, not protection, so it is free too. And
    `security_level: under_attack` is free on every plan, for ever: it is the emergency DDoS response,
    and refusing it to a customer under active attack because of their plan is not a product decision
    this platform will make.

    **Bot Fight Mode is opt-in.** The platform never switches it on, and it can challenge automated
    traffic a site depends on — uptime monitors, payment callbacks and some crawlers. Switching it on
    for a site the platform itself runs answers `422` before anything reaches the provider.

    **Every field is zone-wide.** A site on a shared preview address is served by a zone every other
    preview site uses, so a write for it answers `422` before anything reaches the provider.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnSecurityUpdate): A partial update. Every field is optional and an absent
            field is left alone, never reset — a client written before a control existed must not
            switch it off on save.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnSecurity
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
