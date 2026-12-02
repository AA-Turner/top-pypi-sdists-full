from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.cache_purge_request import CachePurgeRequest
from ...models.cache_purge_result import CachePurgeResult
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    domain_id: UUID,
    *,
    body: CachePurgeRequest | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/domains/{domain_id}/cache/purge".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CachePurgeResult | Error | None:
    if response.status_code == 200:
        response_200 = CachePurgeResult.from_dict(response.json())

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
) -> Response[CachePurgeResult | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CachePurgeRequest | Unset = UNSET,
) -> Response[CachePurgeResult | Error]:
    """Purge a domain's CDN cache.

     Purge the CDN cache for a domain now. Omit `urls` to purge everything, or pass a bounded list of
    absolute URLs to purge only those. Exposed on the dashboard and the MCP server through the same
    service, so the two cannot diverge (docs/19 §5.4). A domain not served through our CDN is a `404`.
    Requires `sites.cache.purge`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CachePurgeRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CachePurgeResult | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CachePurgeRequest | Unset = UNSET,
) -> CachePurgeResult | Error | None:
    """Purge a domain's CDN cache.

     Purge the CDN cache for a domain now. Omit `urls` to purge everything, or pass a bounded list of
    absolute URLs to purge only those. Exposed on the dashboard and the MCP server through the same
    service, so the two cannot diverge (docs/19 §5.4). A domain not served through our CDN is a `404`.
    Requires `sites.cache.purge`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CachePurgeRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CachePurgeResult | Error
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CachePurgeRequest | Unset = UNSET,
) -> Response[CachePurgeResult | Error]:
    """Purge a domain's CDN cache.

     Purge the CDN cache for a domain now. Omit `urls` to purge everything, or pass a bounded list of
    absolute URLs to purge only those. Exposed on the dashboard and the MCP server through the same
    service, so the two cannot diverge (docs/19 §5.4). A domain not served through our CDN is a `404`.
    Requires `sites.cache.purge`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CachePurgeRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CachePurgeResult | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CachePurgeRequest | Unset = UNSET,
) -> CachePurgeResult | Error | None:
    """Purge a domain's CDN cache.

     Purge the CDN cache for a domain now. Omit `urls` to purge everything, or pass a bounded list of
    absolute URLs to purge only those. Exposed on the dashboard and the MCP server through the same
    service, so the two cannot diverge (docs/19 §5.4). A domain not served through our CDN is a `404`.
    Requires `sites.cache.purge`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CachePurgeRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CachePurgeResult | Error
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
            body=body,
        )
    ).parsed
