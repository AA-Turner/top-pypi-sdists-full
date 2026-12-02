from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_site_word_press_user_body import CreateSiteWordPressUserBody
from ...models.error import Error
from ...models.site_word_press_user import SiteWordPressUser
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: CreateSiteWordPressUserBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/wordpress/users".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteWordPressUser | None:
    if response.status_code == 201:
        response_201 = SiteWordPressUser.from_dict(response.json())

        return response_201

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
) -> Response[Error | SiteWordPressUser]:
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
    body: CreateSiteWordPressUserBody,
) -> Response[Error | SiteWordPressUser]:
    """Create an account on a site's WordPress.

     Adds a WordPress account. **The caller chooses the password** and it travels in the request only: it
    is never echoed in the response, never written to our records and never logged.

    `login` and `email` are checked against WordPress's own rules here, so the customer gets our
    sentence about a field they can see rather than WordPress's about one they cannot. Refused `422`
    when the package type does not carry `wp_users`, or when WordPress is not installed. `404` for a
    site with no vendor hosting package. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreateSiteWordPressUserBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressUser]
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
    body: CreateSiteWordPressUserBody,
) -> Error | SiteWordPressUser | None:
    """Create an account on a site's WordPress.

     Adds a WordPress account. **The caller chooses the password** and it travels in the request only: it
    is never echoed in the response, never written to our records and never logged.

    `login` and `email` are checked against WordPress's own rules here, so the customer gets our
    sentence about a field they can see rather than WordPress's about one they cannot. Refused `422`
    when the package type does not carry `wp_users`, or when WordPress is not installed. `404` for a
    site with no vendor hosting package. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreateSiteWordPressUserBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressUser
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
    body: CreateSiteWordPressUserBody,
) -> Response[Error | SiteWordPressUser]:
    """Create an account on a site's WordPress.

     Adds a WordPress account. **The caller chooses the password** and it travels in the request only: it
    is never echoed in the response, never written to our records and never logged.

    `login` and `email` are checked against WordPress's own rules here, so the customer gets our
    sentence about a field they can see rather than WordPress's about one they cannot. Refused `422`
    when the package type does not carry `wp_users`, or when WordPress is not installed. `404` for a
    site with no vendor hosting package. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreateSiteWordPressUserBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressUser]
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
    body: CreateSiteWordPressUserBody,
) -> Error | SiteWordPressUser | None:
    """Create an account on a site's WordPress.

     Adds a WordPress account. **The caller chooses the password** and it travels in the request only: it
    is never echoed in the response, never written to our records and never logged.

    `login` and `email` are checked against WordPress's own rules here, so the customer gets our
    sentence about a field they can see rather than WordPress's about one they cannot. Refused `422`
    when the package type does not carry `wp_users`, or when WordPress is not installed. `404` for a
    site with no vendor hosting package. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreateSiteWordPressUserBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressUser
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
