from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_firewall import SiteFirewall
from ...models.site_firewall_update import SiteFirewallUpdate
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteFirewallUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/firewall".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteFirewall | None:
    if response.status_code == 202:
        response_202 = SiteFirewall.from_dict(response.json())

        return response_202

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
) -> Response[Error | SiteFirewall]:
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
    body: SiteFirewallUpdate,
) -> Response[Error | SiteFirewall]:
    """Change a site's own firewall rules.

     A **partial** update: an absent field is left as it is. Every control only tightens the site; none
    can loosen a platform rule. `challenge_hours` turns on the "check every visitor" mode for that many
    hours (1-24; `0` switches it off) and it switches itself off on time. `admin_trusted_only` needs at
    least one trusted address, or the owner could not sign in — refused `422`. On a site whose
    `wordpress_controls` is false, a WordPress-only rule set, a stricter `login`, `xmlrpc: blocked` or
    `admin_trusted_only` is refused `422` too (docs/1170).

    Answers `202`: the change is saved and pushed to the server as a background job; `apply_state` is
    `pending` until the server has proven it live, then `applied` (or `failed`, with `apply_error`).
    Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteFirewallUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteFirewall]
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
    body: SiteFirewallUpdate,
) -> Error | SiteFirewall | None:
    """Change a site's own firewall rules.

     A **partial** update: an absent field is left as it is. Every control only tightens the site; none
    can loosen a platform rule. `challenge_hours` turns on the "check every visitor" mode for that many
    hours (1-24; `0` switches it off) and it switches itself off on time. `admin_trusted_only` needs at
    least one trusted address, or the owner could not sign in — refused `422`. On a site whose
    `wordpress_controls` is false, a WordPress-only rule set, a stricter `login`, `xmlrpc: blocked` or
    `admin_trusted_only` is refused `422` too (docs/1170).

    Answers `202`: the change is saved and pushed to the server as a background job; `apply_state` is
    `pending` until the server has proven it live, then `applied` (or `failed`, with `apply_error`).
    Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteFirewallUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteFirewall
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
    body: SiteFirewallUpdate,
) -> Response[Error | SiteFirewall]:
    """Change a site's own firewall rules.

     A **partial** update: an absent field is left as it is. Every control only tightens the site; none
    can loosen a platform rule. `challenge_hours` turns on the "check every visitor" mode for that many
    hours (1-24; `0` switches it off) and it switches itself off on time. `admin_trusted_only` needs at
    least one trusted address, or the owner could not sign in — refused `422`. On a site whose
    `wordpress_controls` is false, a WordPress-only rule set, a stricter `login`, `xmlrpc: blocked` or
    `admin_trusted_only` is refused `422` too (docs/1170).

    Answers `202`: the change is saved and pushed to the server as a background job; `apply_state` is
    `pending` until the server has proven it live, then `applied` (or `failed`, with `apply_error`).
    Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteFirewallUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteFirewall]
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
    body: SiteFirewallUpdate,
) -> Error | SiteFirewall | None:
    """Change a site's own firewall rules.

     A **partial** update: an absent field is left as it is. Every control only tightens the site; none
    can loosen a platform rule. `challenge_hours` turns on the "check every visitor" mode for that many
    hours (1-24; `0` switches it off) and it switches itself off on time. `admin_trusted_only` needs at
    least one trusted address, or the owner could not sign in — refused `422`. On a site whose
    `wordpress_controls` is false, a WordPress-only rule set, a stricter `login`, `xmlrpc: blocked` or
    `admin_trusted_only` is refused `422` too (docs/1170).

    Answers `202`: the change is saved and pushed to the server as a background job; `apply_state` is
    `pending` until the server has proven it live, then `applied` (or `failed`, with `apply_error`).
    Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteFirewallUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteFirewall
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
