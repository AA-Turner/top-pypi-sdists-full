from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.convert_site_word_press_to_network_body import ConvertSiteWordPressToNetworkBody
from ...models.convert_site_word_press_to_network_response_201 import ConvertSiteWordPressToNetworkResponse201
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    body: ConvertSiteWordPressToNetworkBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/wordpress/network".format(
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
) -> ConvertSiteWordPressToNetworkResponse201 | Error | None:
    if response.status_code == 201:
        response_201 = ConvertSiteWordPressToNetworkResponse201.from_dict(response.json())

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
) -> Response[ConvertSiteWordPressToNetworkResponse201 | Error]:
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
    body: ConvertSiteWordPressToNetworkBody | Unset = UNSET,
) -> Response[ConvertSiteWordPressToNetworkResponse201 | Error]:
    """Turn a single-site WordPress install into a multisite network.

     Runs `wp core multisite-convert` on the site (ANS-060). The network uses SUBDIRECTORIES (sub-sites
    at `/<slug>/`); any sub-site can then be given its own domain with `mapSiteWordPressNetworkSite`.
    The existing site becomes sub-site 1 with its content, users and settings kept. The network's
    rewrite rules are written by a site converge queued straight after. `422` when the site already is a
    network.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ConvertSiteWordPressToNetworkBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConvertSiteWordPressToNetworkResponse201 | Error]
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
    body: ConvertSiteWordPressToNetworkBody | Unset = UNSET,
) -> ConvertSiteWordPressToNetworkResponse201 | Error | None:
    """Turn a single-site WordPress install into a multisite network.

     Runs `wp core multisite-convert` on the site (ANS-060). The network uses SUBDIRECTORIES (sub-sites
    at `/<slug>/`); any sub-site can then be given its own domain with `mapSiteWordPressNetworkSite`.
    The existing site becomes sub-site 1 with its content, users and settings kept. The network's
    rewrite rules are written by a site converge queued straight after. `422` when the site already is a
    network.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ConvertSiteWordPressToNetworkBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConvertSiteWordPressToNetworkResponse201 | Error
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
    body: ConvertSiteWordPressToNetworkBody | Unset = UNSET,
) -> Response[ConvertSiteWordPressToNetworkResponse201 | Error]:
    """Turn a single-site WordPress install into a multisite network.

     Runs `wp core multisite-convert` on the site (ANS-060). The network uses SUBDIRECTORIES (sub-sites
    at `/<slug>/`); any sub-site can then be given its own domain with `mapSiteWordPressNetworkSite`.
    The existing site becomes sub-site 1 with its content, users and settings kept. The network's
    rewrite rules are written by a site converge queued straight after. `422` when the site already is a
    network.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ConvertSiteWordPressToNetworkBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConvertSiteWordPressToNetworkResponse201 | Error]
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
    body: ConvertSiteWordPressToNetworkBody | Unset = UNSET,
) -> ConvertSiteWordPressToNetworkResponse201 | Error | None:
    """Turn a single-site WordPress install into a multisite network.

     Runs `wp core multisite-convert` on the site (ANS-060). The network uses SUBDIRECTORIES (sub-sites
    at `/<slug>/`); any sub-site can then be given its own domain with `mapSiteWordPressNetworkSite`.
    The existing site becomes sub-site 1 with its content, users and settings kept. The network's
    rewrite rules are written by a site converge queued straight after. `422` when the site already is a
    network.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ConvertSiteWordPressToNetworkBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConvertSiteWordPressToNetworkResponse201 | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
