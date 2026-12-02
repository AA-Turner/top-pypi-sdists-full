from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_cache_health import SiteCacheHealth
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/cache-health".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteCacheHealth | None:
    if response.status_code == 200:
        response_200 = SiteCacheHealth.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteCacheHealth]:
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
) -> Response[Error | SiteCacheHealth]:
    """Get a site's latest Zinn® Cache Pro cache-health report.

     The newest hourly report Zinn® Cache Pro sent about the site's object cache — hit ratio, Redis
    memory, evicted keys, whether it is connected — and the `problems` the engine found in it, which are
    exactly the problems the customer is e-mailed about (edge-triggered, one message when a problem
    appears and one when it clears). RLS-scoped to a site the caller can view (`sites.view`); an out-of-
    scope or unknown id is a `404`. Until the site has reported, `reported` is `false`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCacheHealth]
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
) -> Error | SiteCacheHealth | None:
    """Get a site's latest Zinn® Cache Pro cache-health report.

     The newest hourly report Zinn® Cache Pro sent about the site's object cache — hit ratio, Redis
    memory, evicted keys, whether it is connected — and the `problems` the engine found in it, which are
    exactly the problems the customer is e-mailed about (edge-triggered, one message when a problem
    appears and one when it clears). RLS-scoped to a site the caller can view (`sites.view`); an out-of-
    scope or unknown id is a `404`. Until the site has reported, `reported` is `false`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCacheHealth
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteCacheHealth]:
    """Get a site's latest Zinn® Cache Pro cache-health report.

     The newest hourly report Zinn® Cache Pro sent about the site's object cache — hit ratio, Redis
    memory, evicted keys, whether it is connected — and the `problems` the engine found in it, which are
    exactly the problems the customer is e-mailed about (edge-triggered, one message when a problem
    appears and one when it clears). RLS-scoped to a site the caller can view (`sites.view`); an out-of-
    scope or unknown id is a `404`. Until the site has reported, `reported` is `false`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCacheHealth]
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
) -> Error | SiteCacheHealth | None:
    """Get a site's latest Zinn® Cache Pro cache-health report.

     The newest hourly report Zinn® Cache Pro sent about the site's object cache — hit ratio, Redis
    memory, evicted keys, whether it is connected — and the `problems` the engine found in it, which are
    exactly the problems the customer is e-mailed about (edge-triggered, one message when a problem
    appears and one when it clears). RLS-scoped to a site the caller can view (`sites.view`); an out-of-
    scope or unknown id is a `404`. Until the site has reported, `reported` is `false`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCacheHealth
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
