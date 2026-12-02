from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_cdn_firewall_rules import SiteCdnFirewallRules
from ...models.site_cdn_firewall_rules_update import SiteCdnFirewallRulesUpdate
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteCdnFirewallRulesUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/cdn/firewall-rules".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteCdnFirewallRules | None:
    if response.status_code == 200:
        response_200 = SiteCdnFirewallRules.from_dict(response.json())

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
) -> Response[Error | SiteCdnFirewallRules]:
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
    body: SiteCdnFirewallRulesUpdate,
) -> Response[Error | SiteCdnFirewallRules]:
    """Replace a site's custom edge firewall rules.

     **Convergent and whole-list.** The body is the complete ordered rule set and the provider is made to
    match it exactly, including removing what is gone. A client must send back every rule it was shown —
    `foreign` ones included — because sending a subset deletes the rest.

    **Order is the security property, not presentation.** Cloudflare's custom-rules phase is
    terminating: the first matching rule decides and no later rule runs, so reordering the list changes
    which rule wins.

    Requires `hosting.cdn.manage`. A provider without custom rules is a `422` with code
    `UNSUPPORTED_BY_PROVIDER`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnFirewallRulesUpdate): The complete ordered rule set. The write is convergent:
            the provider is made to match exactly, including removing what is gone, so a client that
            sends a subset of what it was shown deletes the rest.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnFirewallRules]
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
    body: SiteCdnFirewallRulesUpdate,
) -> Error | SiteCdnFirewallRules | None:
    """Replace a site's custom edge firewall rules.

     **Convergent and whole-list.** The body is the complete ordered rule set and the provider is made to
    match it exactly, including removing what is gone. A client must send back every rule it was shown —
    `foreign` ones included — because sending a subset deletes the rest.

    **Order is the security property, not presentation.** Cloudflare's custom-rules phase is
    terminating: the first matching rule decides and no later rule runs, so reordering the list changes
    which rule wins.

    Requires `hosting.cdn.manage`. A provider without custom rules is a `422` with code
    `UNSUPPORTED_BY_PROVIDER`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnFirewallRulesUpdate): The complete ordered rule set. The write is convergent:
            the provider is made to match exactly, including removing what is gone, so a client that
            sends a subset of what it was shown deletes the rest.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnFirewallRules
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
    body: SiteCdnFirewallRulesUpdate,
) -> Response[Error | SiteCdnFirewallRules]:
    """Replace a site's custom edge firewall rules.

     **Convergent and whole-list.** The body is the complete ordered rule set and the provider is made to
    match it exactly, including removing what is gone. A client must send back every rule it was shown —
    `foreign` ones included — because sending a subset deletes the rest.

    **Order is the security property, not presentation.** Cloudflare's custom-rules phase is
    terminating: the first matching rule decides and no later rule runs, so reordering the list changes
    which rule wins.

    Requires `hosting.cdn.manage`. A provider without custom rules is a `422` with code
    `UNSUPPORTED_BY_PROVIDER`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnFirewallRulesUpdate): The complete ordered rule set. The write is convergent:
            the provider is made to match exactly, including removing what is gone, so a client that
            sends a subset of what it was shown deletes the rest.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnFirewallRules]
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
    body: SiteCdnFirewallRulesUpdate,
) -> Error | SiteCdnFirewallRules | None:
    """Replace a site's custom edge firewall rules.

     **Convergent and whole-list.** The body is the complete ordered rule set and the provider is made to
    match it exactly, including removing what is gone. A client must send back every rule it was shown —
    `foreign` ones included — because sending a subset deletes the rest.

    **Order is the security property, not presentation.** Cloudflare's custom-rules phase is
    terminating: the first matching rule decides and no later rule runs, so reordering the list changes
    which rule wins.

    Requires `hosting.cdn.manage`. A provider without custom rules is a `422` with code
    `UNSUPPORTED_BY_PROVIDER`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnFirewallRulesUpdate): The complete ordered rule set. The write is convergent:
            the provider is made to match exactly, including removing what is gone, so a client that
            sends a subset of what it was shown deletes the rest.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnFirewallRules
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
