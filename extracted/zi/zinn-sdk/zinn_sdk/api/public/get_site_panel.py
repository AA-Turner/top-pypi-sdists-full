from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_panel import SitePanel
from ...models.site_panel_request import SitePanelRequest
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SitePanelRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/wp/site-panel/{site_id}".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SitePanel | None:
    if response.status_code == 200:
        response_200 = SitePanel.from_dict(response.json())

        return response_200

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SitePanel]:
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
    body: SitePanelRequest,
) -> Response[Error | SitePanel]:
    """What the must-use plugin renders on a hosted site's WordPress dashboard.

     Called by the Zinn® Platform **must-use** plugin on a site we host, not by a person. It returns that
    site's plan, its allowances and current usage, and the cards, plan links and admin-bar items the
    platform is currently showing — so changing what every hosted site displays is an edit on one admin
    screen rather than a plugin release.

    Authenticated by the site's own secret, never by a bearer token: the caller is a WordPress site, not
    a principal. The request carries `X-Zinn-Cache-Signature: sha256=HMAC(timestamp + "\\n" + body)`
    keyed with that site's `ZINN_UPDATE_SECRET`, and the response is signed the same way in `X-Zinn-
    Signature` so a site can prove the answer came from us before rendering any of it.

    ⛔ Every unknown quantity is `null`, never `0`. A resource this kind of hosting cannot measure — a
    database on a static host, for instance — is permanently `null`, and the plugin renders that as
    *"not measured yet"*. A `0` would tell the customer their database is empty.

    ⛔ Anything unauthenticated, stale, unknown or deleted is a `404`, never a `401`, so this cannot
    become an oracle for which site ids exist.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SitePanelRequest): What the must-use plugin tells us about itself when it asks.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePanel]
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
    body: SitePanelRequest,
) -> Error | SitePanel | None:
    """What the must-use plugin renders on a hosted site's WordPress dashboard.

     Called by the Zinn® Platform **must-use** plugin on a site we host, not by a person. It returns that
    site's plan, its allowances and current usage, and the cards, plan links and admin-bar items the
    platform is currently showing — so changing what every hosted site displays is an edit on one admin
    screen rather than a plugin release.

    Authenticated by the site's own secret, never by a bearer token: the caller is a WordPress site, not
    a principal. The request carries `X-Zinn-Cache-Signature: sha256=HMAC(timestamp + "\\n" + body)`
    keyed with that site's `ZINN_UPDATE_SECRET`, and the response is signed the same way in `X-Zinn-
    Signature` so a site can prove the answer came from us before rendering any of it.

    ⛔ Every unknown quantity is `null`, never `0`. A resource this kind of hosting cannot measure — a
    database on a static host, for instance — is permanently `null`, and the plugin renders that as
    *"not measured yet"*. A `0` would tell the customer their database is empty.

    ⛔ Anything unauthenticated, stale, unknown or deleted is a `404`, never a `401`, so this cannot
    become an oracle for which site ids exist.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SitePanelRequest): What the must-use plugin tells us about itself when it asks.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePanel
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
    body: SitePanelRequest,
) -> Response[Error | SitePanel]:
    """What the must-use plugin renders on a hosted site's WordPress dashboard.

     Called by the Zinn® Platform **must-use** plugin on a site we host, not by a person. It returns that
    site's plan, its allowances and current usage, and the cards, plan links and admin-bar items the
    platform is currently showing — so changing what every hosted site displays is an edit on one admin
    screen rather than a plugin release.

    Authenticated by the site's own secret, never by a bearer token: the caller is a WordPress site, not
    a principal. The request carries `X-Zinn-Cache-Signature: sha256=HMAC(timestamp + "\\n" + body)`
    keyed with that site's `ZINN_UPDATE_SECRET`, and the response is signed the same way in `X-Zinn-
    Signature` so a site can prove the answer came from us before rendering any of it.

    ⛔ Every unknown quantity is `null`, never `0`. A resource this kind of hosting cannot measure — a
    database on a static host, for instance — is permanently `null`, and the plugin renders that as
    *"not measured yet"*. A `0` would tell the customer their database is empty.

    ⛔ Anything unauthenticated, stale, unknown or deleted is a `404`, never a `401`, so this cannot
    become an oracle for which site ids exist.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SitePanelRequest): What the must-use plugin tells us about itself when it asks.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePanel]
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
    body: SitePanelRequest,
) -> Error | SitePanel | None:
    """What the must-use plugin renders on a hosted site's WordPress dashboard.

     Called by the Zinn® Platform **must-use** plugin on a site we host, not by a person. It returns that
    site's plan, its allowances and current usage, and the cards, plan links and admin-bar items the
    platform is currently showing — so changing what every hosted site displays is an edit on one admin
    screen rather than a plugin release.

    Authenticated by the site's own secret, never by a bearer token: the caller is a WordPress site, not
    a principal. The request carries `X-Zinn-Cache-Signature: sha256=HMAC(timestamp + "\\n" + body)`
    keyed with that site's `ZINN_UPDATE_SECRET`, and the response is signed the same way in `X-Zinn-
    Signature` so a site can prove the answer came from us before rendering any of it.

    ⛔ Every unknown quantity is `null`, never `0`. A resource this kind of hosting cannot measure — a
    database on a static host, for instance — is permanently `null`, and the plugin renders that as
    *"not measured yet"*. A `0` would tell the customer their database is empty.

    ⛔ Anything unauthenticated, stale, unknown or deleted is a `404`, never a `401`, so this cannot
    become an oracle for which site ids exist.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SitePanelRequest): What the must-use plugin tells us about itself when it asks.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePanel
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
