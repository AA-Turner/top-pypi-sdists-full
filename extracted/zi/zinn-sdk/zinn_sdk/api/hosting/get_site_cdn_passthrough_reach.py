from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_site_cdn_passthrough_reach_response_200 import GetSiteCdnPassthroughReachResponse200
from ...types import UNSET, Response


def _get_kwargs(
    site_id: UUID,
    *,
    host: str,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["host"] = host

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/cdn/passthrough-reach".format(
            site_id=quote(str(site_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetSiteCdnPassthroughReachResponse200 | None:
    if response.status_code == 200:
        response_200 = GetSiteCdnPassthroughReachResponse200.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetSiteCdnPassthroughReachResponse200]:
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
    host: str,
) -> Response[Error | GetSiteCdnPassthroughReachResponse200]:
    """Check whether an edge you run yourself already answers for this site's domain.

     The reading behind the confirm of a CDN move to `passthrough` ("an edge you run yourself", P6e-054).
    `host` is validated exactly as `startSiteCdnSwap` validates `passthrough_target` (a `422` for the
    same inputs: not a hostname, an IP address, a reserved example name, a name with no address in
    public DNS, the site's own address or one of our edges), then fetched ONCE as `GET https://<host>/`
    with the site's domain as the `Host` header, the request a visitor makes once the DNS has moved. TLS
    is verified against the edge's own name. Redirects are not followed.

    The fetch goes out through the SSRF-fenced egress client: a host that resolves to any address that
    is not public is never dialled and reads `private_address`. `reading` is `serves` (2xx or 3xx),
    `error` (4xx or 5xx: the edge is up and does not serve the domain), `private_address`, or
    `no_answer` (refused, timed out or TLS failed, which is "could not ask", never "does not serve").
    Nothing is written and nothing is refused on the reading. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        host (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetSiteCdnPassthroughReachResponse200]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        host=host,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    host: str,
) -> Error | GetSiteCdnPassthroughReachResponse200 | None:
    """Check whether an edge you run yourself already answers for this site's domain.

     The reading behind the confirm of a CDN move to `passthrough` ("an edge you run yourself", P6e-054).
    `host` is validated exactly as `startSiteCdnSwap` validates `passthrough_target` (a `422` for the
    same inputs: not a hostname, an IP address, a reserved example name, a name with no address in
    public DNS, the site's own address or one of our edges), then fetched ONCE as `GET https://<host>/`
    with the site's domain as the `Host` header, the request a visitor makes once the DNS has moved. TLS
    is verified against the edge's own name. Redirects are not followed.

    The fetch goes out through the SSRF-fenced egress client: a host that resolves to any address that
    is not public is never dialled and reads `private_address`. `reading` is `serves` (2xx or 3xx),
    `error` (4xx or 5xx: the edge is up and does not serve the domain), `private_address`, or
    `no_answer` (refused, timed out or TLS failed, which is "could not ask", never "does not serve").
    Nothing is written and nothing is refused on the reading. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        host (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetSiteCdnPassthroughReachResponse200
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        host=host,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    host: str,
) -> Response[Error | GetSiteCdnPassthroughReachResponse200]:
    """Check whether an edge you run yourself already answers for this site's domain.

     The reading behind the confirm of a CDN move to `passthrough` ("an edge you run yourself", P6e-054).
    `host` is validated exactly as `startSiteCdnSwap` validates `passthrough_target` (a `422` for the
    same inputs: not a hostname, an IP address, a reserved example name, a name with no address in
    public DNS, the site's own address or one of our edges), then fetched ONCE as `GET https://<host>/`
    with the site's domain as the `Host` header, the request a visitor makes once the DNS has moved. TLS
    is verified against the edge's own name. Redirects are not followed.

    The fetch goes out through the SSRF-fenced egress client: a host that resolves to any address that
    is not public is never dialled and reads `private_address`. `reading` is `serves` (2xx or 3xx),
    `error` (4xx or 5xx: the edge is up and does not serve the domain), `private_address`, or
    `no_answer` (refused, timed out or TLS failed, which is "could not ask", never "does not serve").
    Nothing is written and nothing is refused on the reading. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        host (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetSiteCdnPassthroughReachResponse200]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        host=host,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    host: str,
) -> Error | GetSiteCdnPassthroughReachResponse200 | None:
    """Check whether an edge you run yourself already answers for this site's domain.

     The reading behind the confirm of a CDN move to `passthrough` ("an edge you run yourself", P6e-054).
    `host` is validated exactly as `startSiteCdnSwap` validates `passthrough_target` (a `422` for the
    same inputs: not a hostname, an IP address, a reserved example name, a name with no address in
    public DNS, the site's own address or one of our edges), then fetched ONCE as `GET https://<host>/`
    with the site's domain as the `Host` header, the request a visitor makes once the DNS has moved. TLS
    is verified against the edge's own name. Redirects are not followed.

    The fetch goes out through the SSRF-fenced egress client: a host that resolves to any address that
    is not public is never dialled and reads `private_address`. `reading` is `serves` (2xx or 3xx),
    `error` (4xx or 5xx: the edge is up and does not serve the domain), `private_address`, or
    `no_answer` (refused, timed out or TLS failed, which is "could not ask", never "does not serve").
    Nothing is written and nothing is refused on the reading. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        host (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetSiteCdnPassthroughReachResponse200
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            host=host,
        )
    ).parsed
