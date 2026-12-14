from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.set_visibility_own_pages_body import SetVisibilityOwnPagesBody
from ...models.visibility_target import VisibilityTarget
from ...types import Response


def _get_kwargs(
    target_id: UUID,
    *,
    body: SetVisibilityOwnPagesBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/visibility/targets/{target_id}/own-pages".format(
            target_id=quote(str(target_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | VisibilityTarget | None:
    if response.status_code == 200:
        response_200 = VisibilityTarget.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | VisibilityTarget]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    body: SetVisibilityOwnPagesBody,
) -> Response[Error | VisibilityTarget]:
    """Set the brand's own pages on other sites, so mentions there are not counted.

     Replaces this domain's own-page list wholesale: pages that are the brand talking about itself
    although the host is someone else's (a plugin listing, a marketplace profile). Each entry is an
    address prefix; scheme and `www.` are ignored. A mention on one is not stored, and the ones already
    stored for the organisation are removed on save. Never calls a data provider and never charges. A
    `*` in the host covers a family of sites: `*.wordpress.org/plugins/zinn-` (every locale subdomain
    and the bare host) or `lifestyle.*/story/` (one syndication network); the path stays a prefix.

    Refused with `422`, never truncated: an entry with no path (a whole site is a domain to follow, not
    a page), a wildcard host with no real name in it (`*.com/news/`), or more than 100 entries.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetVisibilityOwnPagesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VisibilityTarget]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    body: SetVisibilityOwnPagesBody,
) -> Error | VisibilityTarget | None:
    """Set the brand's own pages on other sites, so mentions there are not counted.

     Replaces this domain's own-page list wholesale: pages that are the brand talking about itself
    although the host is someone else's (a plugin listing, a marketplace profile). Each entry is an
    address prefix; scheme and `www.` are ignored. A mention on one is not stored, and the ones already
    stored for the organisation are removed on save. Never calls a data provider and never charges. A
    `*` in the host covers a family of sites: `*.wordpress.org/plugins/zinn-` (every locale subdomain
    and the bare host) or `lifestyle.*/story/` (one syndication network); the path stays a prefix.

    Refused with `422`, never truncated: an entry with no path (a whole site is a domain to follow, not
    a page), a wildcard host with no real name in it (`*.com/news/`), or more than 100 entries.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetVisibilityOwnPagesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VisibilityTarget
    """

    return sync_detailed(
        target_id=target_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    body: SetVisibilityOwnPagesBody,
) -> Response[Error | VisibilityTarget]:
    """Set the brand's own pages on other sites, so mentions there are not counted.

     Replaces this domain's own-page list wholesale: pages that are the brand talking about itself
    although the host is someone else's (a plugin listing, a marketplace profile). Each entry is an
    address prefix; scheme and `www.` are ignored. A mention on one is not stored, and the ones already
    stored for the organisation are removed on save. Never calls a data provider and never charges. A
    `*` in the host covers a family of sites: `*.wordpress.org/plugins/zinn-` (every locale subdomain
    and the bare host) or `lifestyle.*/story/` (one syndication network); the path stays a prefix.

    Refused with `422`, never truncated: an entry with no path (a whole site is a domain to follow, not
    a page), a wildcard host with no real name in it (`*.com/news/`), or more than 100 entries.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetVisibilityOwnPagesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VisibilityTarget]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    body: SetVisibilityOwnPagesBody,
) -> Error | VisibilityTarget | None:
    """Set the brand's own pages on other sites, so mentions there are not counted.

     Replaces this domain's own-page list wholesale: pages that are the brand talking about itself
    although the host is someone else's (a plugin listing, a marketplace profile). Each entry is an
    address prefix; scheme and `www.` are ignored. A mention on one is not stored, and the ones already
    stored for the organisation are removed on save. Never calls a data provider and never charges. A
    `*` in the host covers a family of sites: `*.wordpress.org/plugins/zinn-` (every locale subdomain
    and the bare host) or `lifestyle.*/story/` (one syndication network); the path stays a prefix.

    Refused with `422`, never truncated: an entry with no path (a whole site is a domain to follow, not
    a page), a wildcard host with no real name in it (`*.com/news/`), or more than 100 entries.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetVisibilityOwnPagesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VisibilityTarget
    """

    return (
        await asyncio_detailed(
            target_id=target_id,
            client=client,
            body=body,
        )
    ).parsed
