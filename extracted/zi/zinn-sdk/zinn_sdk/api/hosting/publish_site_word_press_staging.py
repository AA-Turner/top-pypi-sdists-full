from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_word_press_staging import SiteWordPressStaging
from ...models.site_word_press_staging_publish_request import SiteWordPressStagingPublishRequest
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteWordPressStagingPublishRequest | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/wordpress/staging/publish".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteWordPressStaging | None:
    if response.status_code == 202:
        response_202 = SiteWordPressStaging.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteWordPressStaging]:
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
    body: SiteWordPressStagingPublishRequest | Unset = UNSET,
) -> Response[Error | SiteWordPressStaging]:
    """Push a site's staging copy back over the live site (any stageable hosting type).

     P3-078: on a WordPress multisite network publishing staging over live is refused with `422` and the
    refusal key `refusal.wordpress.multisiteUnsafe`, because it would leave the sub-sites pointing at
    the wrong address; nothing is changed.
    ⛔ **The most destructive operation on the managed hosting line**: the live site's files and database
    are replaced by the staging clone's. Its own path, so no request aimed at any other staging
    operation can reach it.

    ⛔⛤ **The one optional field, `mode`, selects SCOPE and never DIRECTION.** This path exists
    separately from `createSiteWordPressStaging` precisely so that no field can flip which way the copy
    runs — on managed shared hosting both directions are driven from a single value, and one passthrough
    endpoint would let a request reading as *"refresh my staging copy"* publish a stale clone over a
    live shop. Every value of `mode` copies staging onto live; it says only how much travels. A field
    that could change the direction must never be added here.

    ⛔ **A scope the site's platform cannot honour is refused `422`.** Read `publish_modes` on
    `SiteWordPressStaging` first and offer only what it lists: the Zinn® autoscaling platform performs
    `files`, `db` and `both`, and managed shared hosting performs `both` only, because its staging
    operation takes no scope at all. That is a property of the platform, not of the customer's plan — a
    larger package does not add a database-only publish.

    ⭐ **Every stageable hosting type, not only WordPress** (owner 2026-11-05): the same path pushes back
    a staging copy of WordPress, WooCommerce, PHP, static (PBN included), Node, headless CMS, Joomla and
    the other one-click PHP applications, Nextcloud, ownCloud, Python, Ruby and .NET. A safety backup of
    the live site is taken first. On a non-WordPress stack the live site keeps its own configuration
    files, every `.env` and its `robots.txt`, so it keeps its own database credentials (and its own
    runtime environment and .NET variables); the application's stored address is moved back to the live
    domain and the application is restarted on the new files. A stack that cannot have a staging copy is
    refused `422` with the reason.

    Refused `422` when the site has **no staging clone** — the platform does not check, and would
    happily publish an empty staging environment over a live shop. The client is required to take a
    typed confirmation naming the site.

    `202` because the publish continues at the vendor after the acknowledgement. `404` for a site whose
    platform has no WordPress to manage. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteWordPressStagingPublishRequest | Unset): How much of the staging copy to publish
            over the live site.

            ⛔ Scope only. There is no field here that selects a direction, and none may be added — see
            `publishSiteWordPressStaging` for why each direction has its own path.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressStaging]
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
    body: SiteWordPressStagingPublishRequest | Unset = UNSET,
) -> Error | SiteWordPressStaging | None:
    """Push a site's staging copy back over the live site (any stageable hosting type).

     P3-078: on a WordPress multisite network publishing staging over live is refused with `422` and the
    refusal key `refusal.wordpress.multisiteUnsafe`, because it would leave the sub-sites pointing at
    the wrong address; nothing is changed.
    ⛔ **The most destructive operation on the managed hosting line**: the live site's files and database
    are replaced by the staging clone's. Its own path, so no request aimed at any other staging
    operation can reach it.

    ⛔⛤ **The one optional field, `mode`, selects SCOPE and never DIRECTION.** This path exists
    separately from `createSiteWordPressStaging` precisely so that no field can flip which way the copy
    runs — on managed shared hosting both directions are driven from a single value, and one passthrough
    endpoint would let a request reading as *"refresh my staging copy"* publish a stale clone over a
    live shop. Every value of `mode` copies staging onto live; it says only how much travels. A field
    that could change the direction must never be added here.

    ⛔ **A scope the site's platform cannot honour is refused `422`.** Read `publish_modes` on
    `SiteWordPressStaging` first and offer only what it lists: the Zinn® autoscaling platform performs
    `files`, `db` and `both`, and managed shared hosting performs `both` only, because its staging
    operation takes no scope at all. That is a property of the platform, not of the customer's plan — a
    larger package does not add a database-only publish.

    ⭐ **Every stageable hosting type, not only WordPress** (owner 2026-11-05): the same path pushes back
    a staging copy of WordPress, WooCommerce, PHP, static (PBN included), Node, headless CMS, Joomla and
    the other one-click PHP applications, Nextcloud, ownCloud, Python, Ruby and .NET. A safety backup of
    the live site is taken first. On a non-WordPress stack the live site keeps its own configuration
    files, every `.env` and its `robots.txt`, so it keeps its own database credentials (and its own
    runtime environment and .NET variables); the application's stored address is moved back to the live
    domain and the application is restarted on the new files. A stack that cannot have a staging copy is
    refused `422` with the reason.

    Refused `422` when the site has **no staging clone** — the platform does not check, and would
    happily publish an empty staging environment over a live shop. The client is required to take a
    typed confirmation naming the site.

    `202` because the publish continues at the vendor after the acknowledgement. `404` for a site whose
    platform has no WordPress to manage. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteWordPressStagingPublishRequest | Unset): How much of the staging copy to publish
            over the live site.

            ⛔ Scope only. There is no field here that selects a direction, and none may be added — see
            `publishSiteWordPressStaging` for why each direction has its own path.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressStaging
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
    body: SiteWordPressStagingPublishRequest | Unset = UNSET,
) -> Response[Error | SiteWordPressStaging]:
    """Push a site's staging copy back over the live site (any stageable hosting type).

     P3-078: on a WordPress multisite network publishing staging over live is refused with `422` and the
    refusal key `refusal.wordpress.multisiteUnsafe`, because it would leave the sub-sites pointing at
    the wrong address; nothing is changed.
    ⛔ **The most destructive operation on the managed hosting line**: the live site's files and database
    are replaced by the staging clone's. Its own path, so no request aimed at any other staging
    operation can reach it.

    ⛔⛤ **The one optional field, `mode`, selects SCOPE and never DIRECTION.** This path exists
    separately from `createSiteWordPressStaging` precisely so that no field can flip which way the copy
    runs — on managed shared hosting both directions are driven from a single value, and one passthrough
    endpoint would let a request reading as *"refresh my staging copy"* publish a stale clone over a
    live shop. Every value of `mode` copies staging onto live; it says only how much travels. A field
    that could change the direction must never be added here.

    ⛔ **A scope the site's platform cannot honour is refused `422`.** Read `publish_modes` on
    `SiteWordPressStaging` first and offer only what it lists: the Zinn® autoscaling platform performs
    `files`, `db` and `both`, and managed shared hosting performs `both` only, because its staging
    operation takes no scope at all. That is a property of the platform, not of the customer's plan — a
    larger package does not add a database-only publish.

    ⭐ **Every stageable hosting type, not only WordPress** (owner 2026-11-05): the same path pushes back
    a staging copy of WordPress, WooCommerce, PHP, static (PBN included), Node, headless CMS, Joomla and
    the other one-click PHP applications, Nextcloud, ownCloud, Python, Ruby and .NET. A safety backup of
    the live site is taken first. On a non-WordPress stack the live site keeps its own configuration
    files, every `.env` and its `robots.txt`, so it keeps its own database credentials (and its own
    runtime environment and .NET variables); the application's stored address is moved back to the live
    domain and the application is restarted on the new files. A stack that cannot have a staging copy is
    refused `422` with the reason.

    Refused `422` when the site has **no staging clone** — the platform does not check, and would
    happily publish an empty staging environment over a live shop. The client is required to take a
    typed confirmation naming the site.

    `202` because the publish continues at the vendor after the acknowledgement. `404` for a site whose
    platform has no WordPress to manage. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteWordPressStagingPublishRequest | Unset): How much of the staging copy to publish
            over the live site.

            ⛔ Scope only. There is no field here that selects a direction, and none may be added — see
            `publishSiteWordPressStaging` for why each direction has its own path.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressStaging]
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
    body: SiteWordPressStagingPublishRequest | Unset = UNSET,
) -> Error | SiteWordPressStaging | None:
    """Push a site's staging copy back over the live site (any stageable hosting type).

     P3-078: on a WordPress multisite network publishing staging over live is refused with `422` and the
    refusal key `refusal.wordpress.multisiteUnsafe`, because it would leave the sub-sites pointing at
    the wrong address; nothing is changed.
    ⛔ **The most destructive operation on the managed hosting line**: the live site's files and database
    are replaced by the staging clone's. Its own path, so no request aimed at any other staging
    operation can reach it.

    ⛔⛤ **The one optional field, `mode`, selects SCOPE and never DIRECTION.** This path exists
    separately from `createSiteWordPressStaging` precisely so that no field can flip which way the copy
    runs — on managed shared hosting both directions are driven from a single value, and one passthrough
    endpoint would let a request reading as *"refresh my staging copy"* publish a stale clone over a
    live shop. Every value of `mode` copies staging onto live; it says only how much travels. A field
    that could change the direction must never be added here.

    ⛔ **A scope the site's platform cannot honour is refused `422`.** Read `publish_modes` on
    `SiteWordPressStaging` first and offer only what it lists: the Zinn® autoscaling platform performs
    `files`, `db` and `both`, and managed shared hosting performs `both` only, because its staging
    operation takes no scope at all. That is a property of the platform, not of the customer's plan — a
    larger package does not add a database-only publish.

    ⭐ **Every stageable hosting type, not only WordPress** (owner 2026-11-05): the same path pushes back
    a staging copy of WordPress, WooCommerce, PHP, static (PBN included), Node, headless CMS, Joomla and
    the other one-click PHP applications, Nextcloud, ownCloud, Python, Ruby and .NET. A safety backup of
    the live site is taken first. On a non-WordPress stack the live site keeps its own configuration
    files, every `.env` and its `robots.txt`, so it keeps its own database credentials (and its own
    runtime environment and .NET variables); the application's stored address is moved back to the live
    domain and the application is restarted on the new files. A stack that cannot have a staging copy is
    refused `422` with the reason.

    Refused `422` when the site has **no staging clone** — the platform does not check, and would
    happily publish an empty staging environment over a live shop. The client is required to take a
    typed confirmation naming the site.

    `202` because the publish continues at the vendor after the acknowledgement. `404` for a site whose
    platform has no WordPress to manage. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteWordPressStagingPublishRequest | Unset): How much of the staging copy to publish
            over the live site.

            ⛔ Scope only. There is no field here that selects a direction, and none may be added — see
            `publishSiteWordPressStaging` for why each direction has its own path.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressStaging
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
