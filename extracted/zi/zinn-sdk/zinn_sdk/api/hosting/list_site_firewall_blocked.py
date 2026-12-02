from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_firewall_blocked import SiteFirewallBlocked
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    hours: int | Unset = 24,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["hours"] = hours

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/firewall/blocked".format(
            site_id=quote(str(site_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteFirewallBlocked | None:
    if response.status_code == 200:
        response_200 = SiteFirewallBlocked.from_dict(response.json())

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
) -> Response[Error | SiteFirewallBlocked]:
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
    hours: int | Unset = 24,
) -> Response[Error | SiteFirewallBlocked]:
    """List the newest requests the site's firewall refused.

     Refused requests (`403`/`429`) for the site's own hostnames, newest first, from the server's access
    log — at most 100, over the last `hours` (1-72, default 24). `reason` is a hint at the layer that
    answered (`secret_files`, `core_files`, `attack_tools`, `login`, `xmlrpc`, `admin_trusted_only`, a
    rule-set key, or `rule`), never a verdict. `available` is `false` when the log store could not be
    read — never an empty list that would read as "nothing was blocked". Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        hours (int | Unset):  Default: 24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteFirewallBlocked]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        hours=hours,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    hours: int | Unset = 24,
) -> Error | SiteFirewallBlocked | None:
    """List the newest requests the site's firewall refused.

     Refused requests (`403`/`429`) for the site's own hostnames, newest first, from the server's access
    log — at most 100, over the last `hours` (1-72, default 24). `reason` is a hint at the layer that
    answered (`secret_files`, `core_files`, `attack_tools`, `login`, `xmlrpc`, `admin_trusted_only`, a
    rule-set key, or `rule`), never a verdict. `available` is `false` when the log store could not be
    read — never an empty list that would read as "nothing was blocked". Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        hours (int | Unset):  Default: 24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteFirewallBlocked
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        hours=hours,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    hours: int | Unset = 24,
) -> Response[Error | SiteFirewallBlocked]:
    """List the newest requests the site's firewall refused.

     Refused requests (`403`/`429`) for the site's own hostnames, newest first, from the server's access
    log — at most 100, over the last `hours` (1-72, default 24). `reason` is a hint at the layer that
    answered (`secret_files`, `core_files`, `attack_tools`, `login`, `xmlrpc`, `admin_trusted_only`, a
    rule-set key, or `rule`), never a verdict. `available` is `false` when the log store could not be
    read — never an empty list that would read as "nothing was blocked". Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        hours (int | Unset):  Default: 24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteFirewallBlocked]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        hours=hours,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    hours: int | Unset = 24,
) -> Error | SiteFirewallBlocked | None:
    """List the newest requests the site's firewall refused.

     Refused requests (`403`/`429`) for the site's own hostnames, newest first, from the server's access
    log — at most 100, over the last `hours` (1-72, default 24). `reason` is a hint at the layer that
    answered (`secret_files`, `core_files`, `attack_tools`, `login`, `xmlrpc`, `admin_trusted_only`, a
    rule-set key, or `rule`), never a verdict. `available` is `false` when the log store could not be
    read — never an empty list that would read as "nothing was blocked". Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        hours (int | Unset):  Default: 24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteFirewallBlocked
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            hours=hours,
        )
    ).parsed
