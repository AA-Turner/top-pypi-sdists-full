from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_word_press_user_list import SiteWordPressUserList
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/wordpress/users".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteWordPressUserList | None:
    if response.status_code == 200:
        response_200 = SiteWordPressUserList.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteWordPressUserList]:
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
) -> Response[Error | SiteWordPressUserList]:
    """List the accounts on a site's WordPress.

     Every WordPress account on the install, with its roles and whether it is an administrator. ⛔ **This
    read requires `sites.panel_access`, unlike every other read on this surface**: it carries the email
    address of every account on the customer's site — personal data about the customer's own users —
    which a read-only member of the organisation has no reason to hold.

    The rows come from two vendor endpoints behind two different capability flags (`wp_users` and
    `wp_admin_users`), and what the package permits decides which halves are merged. `is_administrator`
    is set from the endpoint a row came from, not guessed from a role string. `404` for a site with no
    vendor hosting package.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressUserList]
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
) -> Error | SiteWordPressUserList | None:
    """List the accounts on a site's WordPress.

     Every WordPress account on the install, with its roles and whether it is an administrator. ⛔ **This
    read requires `sites.panel_access`, unlike every other read on this surface**: it carries the email
    address of every account on the customer's site — personal data about the customer's own users —
    which a read-only member of the organisation has no reason to hold.

    The rows come from two vendor endpoints behind two different capability flags (`wp_users` and
    `wp_admin_users`), and what the package permits decides which halves are merged. `is_administrator`
    is set from the endpoint a row came from, not guessed from a role string. `404` for a site with no
    vendor hosting package.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressUserList
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteWordPressUserList]:
    """List the accounts on a site's WordPress.

     Every WordPress account on the install, with its roles and whether it is an administrator. ⛔ **This
    read requires `sites.panel_access`, unlike every other read on this surface**: it carries the email
    address of every account on the customer's site — personal data about the customer's own users —
    which a read-only member of the organisation has no reason to hold.

    The rows come from two vendor endpoints behind two different capability flags (`wp_users` and
    `wp_admin_users`), and what the package permits decides which halves are merged. `is_administrator`
    is set from the endpoint a row came from, not guessed from a role string. `404` for a site with no
    vendor hosting package.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressUserList]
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
) -> Error | SiteWordPressUserList | None:
    """List the accounts on a site's WordPress.

     Every WordPress account on the install, with its roles and whether it is an administrator. ⛔ **This
    read requires `sites.panel_access`, unlike every other read on this surface**: it carries the email
    address of every account on the customer's site — personal data about the customer's own users —
    which a read-only member of the organisation has no reason to hold.

    The rows come from two vendor endpoints behind two different capability flags (`wp_users` and
    `wp_admin_users`), and what the package permits decides which halves are merged. `is_administrator`
    is set from the endpoint a row came from, not guessed from a role string. `404` for a site with no
    vendor hosting package.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressUserList
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
