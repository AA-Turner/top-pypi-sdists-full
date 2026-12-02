from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_security_fixes_response import SiteSecurityFixesResponse
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/wordpress/security-fixes".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteSecurityFixesResponse | None:
    if response.status_code == 200:
        response_200 = SiteSecurityFixesResponse.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteSecurityFixesResponse]:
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
) -> Response[Error | SiteSecurityFixesResponse]:
    """Whether this site receives automatic security fixes, and the last fix started.

     Owner-approved build 2026-11-27. With `enabled: true`, when the daily health check finds a plugin or
    theme on this site with a published security fix, exactly that fix is installed by a smart update
    (`startSiteWordPressSmartUpdate`'s run: a staging copy first, before/after pictures compared, the
    live site changed only if nothing broke, otherwise `held`). A held or failed fix is not retried for
    7 days. A suspended site still receives its fixes: a security fix is not charged for. `last_fix` is
    the newest run started this way, or null. Off by default for a customer site. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteSecurityFixesResponse]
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
) -> Error | SiteSecurityFixesResponse | None:
    """Whether this site receives automatic security fixes, and the last fix started.

     Owner-approved build 2026-11-27. With `enabled: true`, when the daily health check finds a plugin or
    theme on this site with a published security fix, exactly that fix is installed by a smart update
    (`startSiteWordPressSmartUpdate`'s run: a staging copy first, before/after pictures compared, the
    live site changed only if nothing broke, otherwise `held`). A held or failed fix is not retried for
    7 days. A suspended site still receives its fixes: a security fix is not charged for. `last_fix` is
    the newest run started this way, or null. Off by default for a customer site. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteSecurityFixesResponse
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteSecurityFixesResponse]:
    """Whether this site receives automatic security fixes, and the last fix started.

     Owner-approved build 2026-11-27. With `enabled: true`, when the daily health check finds a plugin or
    theme on this site with a published security fix, exactly that fix is installed by a smart update
    (`startSiteWordPressSmartUpdate`'s run: a staging copy first, before/after pictures compared, the
    live site changed only if nothing broke, otherwise `held`). A held or failed fix is not retried for
    7 days. A suspended site still receives its fixes: a security fix is not charged for. `last_fix` is
    the newest run started this way, or null. Off by default for a customer site. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteSecurityFixesResponse]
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
) -> Error | SiteSecurityFixesResponse | None:
    """Whether this site receives automatic security fixes, and the last fix started.

     Owner-approved build 2026-11-27. With `enabled: true`, when the daily health check finds a plugin or
    theme on this site with a published security fix, exactly that fix is installed by a smart update
    (`startSiteWordPressSmartUpdate`'s run: a staging copy first, before/after pictures compared, the
    live site changed only if nothing broke, otherwise `held`). A held or failed fix is not retried for
    7 days. A suspended site still receives its fixes: a security fix is not charged for. `last_fix` is
    the newest run started this way, or null. Off by default for a customer site. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteSecurityFixesResponse
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
