from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_site_word_press_network_site_body import CreateSiteWordPressNetworkSiteBody
from ...models.create_site_word_press_network_site_response_201 import CreateSiteWordPressNetworkSiteResponse201
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: CreateSiteWordPressNetworkSiteBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/wordpress/network/sites".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CreateSiteWordPressNetworkSiteResponse201 | Error | None:
    if response.status_code == 201:
        response_201 = CreateSiteWordPressNetworkSiteResponse201.from_dict(response.json())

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
) -> Response[CreateSiteWordPressNetworkSiteResponse201 | Error]:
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
    body: CreateSiteWordPressNetworkSiteBody,
) -> Response[CreateSiteWordPressNetworkSiteResponse201 | Error]:
    """Add a sub-site to a WordPress multisite network.

     Runs `wp site create` (ANS-060). The sub-site lives at `/<slug>/` on the network's domain; its
    administrator is the network's super admin, so no new account is made. `422` on a single-site
    install, a reserved or taken address, or an invalid slug.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreateSiteWordPressNetworkSiteBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateSiteWordPressNetworkSiteResponse201 | Error]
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
    body: CreateSiteWordPressNetworkSiteBody,
) -> CreateSiteWordPressNetworkSiteResponse201 | Error | None:
    """Add a sub-site to a WordPress multisite network.

     Runs `wp site create` (ANS-060). The sub-site lives at `/<slug>/` on the network's domain; its
    administrator is the network's super admin, so no new account is made. `422` on a single-site
    install, a reserved or taken address, or an invalid slug.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreateSiteWordPressNetworkSiteBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateSiteWordPressNetworkSiteResponse201 | Error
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
    body: CreateSiteWordPressNetworkSiteBody,
) -> Response[CreateSiteWordPressNetworkSiteResponse201 | Error]:
    """Add a sub-site to a WordPress multisite network.

     Runs `wp site create` (ANS-060). The sub-site lives at `/<slug>/` on the network's domain; its
    administrator is the network's super admin, so no new account is made. `422` on a single-site
    install, a reserved or taken address, or an invalid slug.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreateSiteWordPressNetworkSiteBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateSiteWordPressNetworkSiteResponse201 | Error]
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
    body: CreateSiteWordPressNetworkSiteBody,
) -> CreateSiteWordPressNetworkSiteResponse201 | Error | None:
    """Add a sub-site to a WordPress multisite network.

     Runs `wp site create` (ANS-060). The sub-site lives at `/<slug>/` on the network's domain; its
    administrator is the network's super admin, so no new account is made. `422` on a single-site
    install, a reserved or taken address, or an invalid slug.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreateSiteWordPressNetworkSiteBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateSiteWordPressNetworkSiteResponse201 | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
