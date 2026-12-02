from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    wp_user_id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/sites/{site_id}/wordpress/users/{wp_user_id}".format(
            site_id=quote(str(site_id), safe=""),
            wp_user_id=quote(str(wp_user_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    wp_user_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Delete an account from a site's WordPress.

     Removes the account. ⛔ **The last remaining administrator cannot be removed** — the refusal is ours,
    `422`, before the vendor is called, because a WordPress with no administrator is a site the customer
    has locked themselves out of and no action of theirs restores it.

    `404` for a site with no vendor hosting package, and for an id that is not on it. Requires
    `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        wp_user_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        wp_user_id=wp_user_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    wp_user_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Delete an account from a site's WordPress.

     Removes the account. ⛔ **The last remaining administrator cannot be removed** — the refusal is ours,
    `422`, before the vendor is called, because a WordPress with no administrator is a site the customer
    has locked themselves out of and no action of theirs restores it.

    `404` for a site with no vendor hosting package, and for an id that is not on it. Requires
    `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        wp_user_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        site_id=site_id,
        wp_user_id=wp_user_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    wp_user_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Delete an account from a site's WordPress.

     Removes the account. ⛔ **The last remaining administrator cannot be removed** — the refusal is ours,
    `422`, before the vendor is called, because a WordPress with no administrator is a site the customer
    has locked themselves out of and no action of theirs restores it.

    `404` for a site with no vendor hosting package, and for an id that is not on it. Requires
    `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        wp_user_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        wp_user_id=wp_user_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    wp_user_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Delete an account from a site's WordPress.

     Removes the account. ⛔ **The last remaining administrator cannot be removed** — the refusal is ours,
    `422`, before the vendor is called, because a WordPress with no administrator is a site the customer
    has locked themselves out of and no action of theirs restores it.

    `404` for a site with no vendor hosting package, and for an id that is not on it. Requires
    `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        wp_user_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            wp_user_id=wp_user_id,
            client=client,
        )
    ).parsed
