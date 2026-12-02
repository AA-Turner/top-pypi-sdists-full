from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_php_version import SitePhpVersion
from ...models.site_php_version_update import SitePhpVersionUpdate
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SitePhpVersionUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/php-version".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SitePhpVersion | None:
    if response.status_code == 202:
        response_202 = SitePhpVersion.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SitePhpVersion]:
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
    body: SitePhpVersionUpdate,
) -> Response[Error | SitePhpVersion]:
    """Switch a site's PHP version.

     Sets the site's desired PHP version and returns `202 Accepted`. The target must be a version
    currently offered for the site's product line (or the site's own current version); anything else is
    a `422`. A retired version an existing site already runs is kept — this call never forces a
    migration. Requires `hosting.php.manage`.

    **The machine serving the site is told before the row is written**, on both lines: one ack-checked
    vendor call on the resold range, and one idempotent `cloudlinux-selector set --current-version=` on
    our own fleet. A version the machine refuses is a `422` and the row is left alone, so the platform
    never claims a runtime the box is not running. `202` therefore under-promises rather than over-
    promises.

    A site with no hosting vendor and no placed worker has nothing serving it yet: the desired version
    is recorded and provisioning applies it.

    **The site's PHP extensions move with it.** The PHP selector keeps extensions per version, so once
    the machine confirms the switch, the site's composed extension set is pushed for the new version:
    the platform floor, the customer's own toggles, and whatever its one-click application needs.
    Without this, a site landed on the new version's default set; a Drupal site answered 500 on every
    page with no `dom` (D24906). If that push fails, the switch still stands, and the hourly PHP-
    settings converge pushes the set on its next pass.

    A machine that cannot be **reached at all** — its account does not exist yet, SSH is down, the
    vendor is unavailable — is a `503`, not a `422` and not a `500`: the request was valid and a retry
    can succeed. The stored version is left exactly as it was, so a `503` here means nothing changed
    anywhere.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SitePhpVersionUpdate): The PHP version to switch a site to.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePhpVersion]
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
    body: SitePhpVersionUpdate,
) -> Error | SitePhpVersion | None:
    """Switch a site's PHP version.

     Sets the site's desired PHP version and returns `202 Accepted`. The target must be a version
    currently offered for the site's product line (or the site's own current version); anything else is
    a `422`. A retired version an existing site already runs is kept — this call never forces a
    migration. Requires `hosting.php.manage`.

    **The machine serving the site is told before the row is written**, on both lines: one ack-checked
    vendor call on the resold range, and one idempotent `cloudlinux-selector set --current-version=` on
    our own fleet. A version the machine refuses is a `422` and the row is left alone, so the platform
    never claims a runtime the box is not running. `202` therefore under-promises rather than over-
    promises.

    A site with no hosting vendor and no placed worker has nothing serving it yet: the desired version
    is recorded and provisioning applies it.

    **The site's PHP extensions move with it.** The PHP selector keeps extensions per version, so once
    the machine confirms the switch, the site's composed extension set is pushed for the new version:
    the platform floor, the customer's own toggles, and whatever its one-click application needs.
    Without this, a site landed on the new version's default set; a Drupal site answered 500 on every
    page with no `dom` (D24906). If that push fails, the switch still stands, and the hourly PHP-
    settings converge pushes the set on its next pass.

    A machine that cannot be **reached at all** — its account does not exist yet, SSH is down, the
    vendor is unavailable — is a `503`, not a `422` and not a `500`: the request was valid and a retry
    can succeed. The stored version is left exactly as it was, so a `503` here means nothing changed
    anywhere.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SitePhpVersionUpdate): The PHP version to switch a site to.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePhpVersion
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
    body: SitePhpVersionUpdate,
) -> Response[Error | SitePhpVersion]:
    """Switch a site's PHP version.

     Sets the site's desired PHP version and returns `202 Accepted`. The target must be a version
    currently offered for the site's product line (or the site's own current version); anything else is
    a `422`. A retired version an existing site already runs is kept — this call never forces a
    migration. Requires `hosting.php.manage`.

    **The machine serving the site is told before the row is written**, on both lines: one ack-checked
    vendor call on the resold range, and one idempotent `cloudlinux-selector set --current-version=` on
    our own fleet. A version the machine refuses is a `422` and the row is left alone, so the platform
    never claims a runtime the box is not running. `202` therefore under-promises rather than over-
    promises.

    A site with no hosting vendor and no placed worker has nothing serving it yet: the desired version
    is recorded and provisioning applies it.

    **The site's PHP extensions move with it.** The PHP selector keeps extensions per version, so once
    the machine confirms the switch, the site's composed extension set is pushed for the new version:
    the platform floor, the customer's own toggles, and whatever its one-click application needs.
    Without this, a site landed on the new version's default set; a Drupal site answered 500 on every
    page with no `dom` (D24906). If that push fails, the switch still stands, and the hourly PHP-
    settings converge pushes the set on its next pass.

    A machine that cannot be **reached at all** — its account does not exist yet, SSH is down, the
    vendor is unavailable — is a `503`, not a `422` and not a `500`: the request was valid and a retry
    can succeed. The stored version is left exactly as it was, so a `503` here means nothing changed
    anywhere.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SitePhpVersionUpdate): The PHP version to switch a site to.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePhpVersion]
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
    body: SitePhpVersionUpdate,
) -> Error | SitePhpVersion | None:
    """Switch a site's PHP version.

     Sets the site's desired PHP version and returns `202 Accepted`. The target must be a version
    currently offered for the site's product line (or the site's own current version); anything else is
    a `422`. A retired version an existing site already runs is kept — this call never forces a
    migration. Requires `hosting.php.manage`.

    **The machine serving the site is told before the row is written**, on both lines: one ack-checked
    vendor call on the resold range, and one idempotent `cloudlinux-selector set --current-version=` on
    our own fleet. A version the machine refuses is a `422` and the row is left alone, so the platform
    never claims a runtime the box is not running. `202` therefore under-promises rather than over-
    promises.

    A site with no hosting vendor and no placed worker has nothing serving it yet: the desired version
    is recorded and provisioning applies it.

    **The site's PHP extensions move with it.** The PHP selector keeps extensions per version, so once
    the machine confirms the switch, the site's composed extension set is pushed for the new version:
    the platform floor, the customer's own toggles, and whatever its one-click application needs.
    Without this, a site landed on the new version's default set; a Drupal site answered 500 on every
    page with no `dom` (D24906). If that push fails, the switch still stands, and the hourly PHP-
    settings converge pushes the set on its next pass.

    A machine that cannot be **reached at all** — its account does not exist yet, SSH is down, the
    vendor is unavailable — is a `503`, not a `422` and not a `500`: the request was valid and a retry
    can succeed. The stored version is left exactly as it was, so a `503` here means nothing changed
    anywhere.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SitePhpVersionUpdate): The PHP version to switch a site to.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePhpVersion
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
