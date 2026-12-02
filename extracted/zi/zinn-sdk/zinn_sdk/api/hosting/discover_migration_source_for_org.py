from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.migration_discovery_request import MigrationDiscoveryRequest
from ...models.migration_discovery_result import MigrationDiscoveryResult
from ...types import Response


def _get_kwargs(
    *,
    body: MigrationDiscoveryRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/migrations/discover",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MigrationDiscoveryResult | None:
    if response.status_code == 202:
        response_202 = MigrationDiscoveryResult.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | MigrationDiscoveryResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MigrationDiscoveryRequest,
) -> Response[Error | MigrationDiscoveryResult]:
    """Identify a host from its hostname, with no site yet.

     The org-scoped twin of `POST /v1/sites/{siteId}/migrations/discover`. Same workflow, same 202-plus-
    poll shape, and the same owner ruling behind it: **signed-in customers only, never a prospect** —
    the hostname is attacker-supplied by construction and *"probe this for me"* is the classic shape of
    a request to reach something the caller cannot.

    It exists because the customer it serves has **no sites at all**, which is exactly the customer
    being asked *"which control panel do you log in to?"* by a form they cannot answer.
    `hosting.import.manage` is an org permission, so every run still has a named actor and an org to
    rate-limit; only the site-level anchor is dropped, and nothing about the ruling rested on it.

    POST rather than GET, and not because of a secret — there is none in the body. It knocks on a third
    party's administrative ports, which is an act rather than a lookup, and must not be repeated by a
    browser prefetch, a CDN revalidation or a back button. Name the organisation with `X-Zinn-Org` when
    you belong to more than one; a caller in exactly one org may omit it.

    Args:
        body (MigrationDiscoveryRequest): ⛔ A hostname, and deliberately **nothing else**. The
            whole value of this step is that it runs before a password exists — a prospect can be told
            what they are on, and what we will be able to take, without having trusted us with
            anything. A credential field here would put a third party's login on the wire for a
            request that cannot use it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MigrationDiscoveryResult]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: MigrationDiscoveryRequest,
) -> Error | MigrationDiscoveryResult | None:
    """Identify a host from its hostname, with no site yet.

     The org-scoped twin of `POST /v1/sites/{siteId}/migrations/discover`. Same workflow, same 202-plus-
    poll shape, and the same owner ruling behind it: **signed-in customers only, never a prospect** —
    the hostname is attacker-supplied by construction and *"probe this for me"* is the classic shape of
    a request to reach something the caller cannot.

    It exists because the customer it serves has **no sites at all**, which is exactly the customer
    being asked *"which control panel do you log in to?"* by a form they cannot answer.
    `hosting.import.manage` is an org permission, so every run still has a named actor and an org to
    rate-limit; only the site-level anchor is dropped, and nothing about the ruling rested on it.

    POST rather than GET, and not because of a secret — there is none in the body. It knocks on a third
    party's administrative ports, which is an act rather than a lookup, and must not be repeated by a
    browser prefetch, a CDN revalidation or a back button. Name the organisation with `X-Zinn-Org` when
    you belong to more than one; a caller in exactly one org may omit it.

    Args:
        body (MigrationDiscoveryRequest): ⛔ A hostname, and deliberately **nothing else**. The
            whole value of this step is that it runs before a password exists — a prospect can be told
            what they are on, and what we will be able to take, without having trusted us with
            anything. A credential field here would put a third party's login on the wire for a
            request that cannot use it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MigrationDiscoveryResult
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MigrationDiscoveryRequest,
) -> Response[Error | MigrationDiscoveryResult]:
    """Identify a host from its hostname, with no site yet.

     The org-scoped twin of `POST /v1/sites/{siteId}/migrations/discover`. Same workflow, same 202-plus-
    poll shape, and the same owner ruling behind it: **signed-in customers only, never a prospect** —
    the hostname is attacker-supplied by construction and *"probe this for me"* is the classic shape of
    a request to reach something the caller cannot.

    It exists because the customer it serves has **no sites at all**, which is exactly the customer
    being asked *"which control panel do you log in to?"* by a form they cannot answer.
    `hosting.import.manage` is an org permission, so every run still has a named actor and an org to
    rate-limit; only the site-level anchor is dropped, and nothing about the ruling rested on it.

    POST rather than GET, and not because of a secret — there is none in the body. It knocks on a third
    party's administrative ports, which is an act rather than a lookup, and must not be repeated by a
    browser prefetch, a CDN revalidation or a back button. Name the organisation with `X-Zinn-Org` when
    you belong to more than one; a caller in exactly one org may omit it.

    Args:
        body (MigrationDiscoveryRequest): ⛔ A hostname, and deliberately **nothing else**. The
            whole value of this step is that it runs before a password exists — a prospect can be told
            what they are on, and what we will be able to take, without having trusted us with
            anything. A credential field here would put a third party's login on the wire for a
            request that cannot use it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MigrationDiscoveryResult]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: MigrationDiscoveryRequest,
) -> Error | MigrationDiscoveryResult | None:
    """Identify a host from its hostname, with no site yet.

     The org-scoped twin of `POST /v1/sites/{siteId}/migrations/discover`. Same workflow, same 202-plus-
    poll shape, and the same owner ruling behind it: **signed-in customers only, never a prospect** —
    the hostname is attacker-supplied by construction and *"probe this for me"* is the classic shape of
    a request to reach something the caller cannot.

    It exists because the customer it serves has **no sites at all**, which is exactly the customer
    being asked *"which control panel do you log in to?"* by a form they cannot answer.
    `hosting.import.manage` is an org permission, so every run still has a named actor and an org to
    rate-limit; only the site-level anchor is dropped, and nothing about the ruling rested on it.

    POST rather than GET, and not because of a secret — there is none in the body. It knocks on a third
    party's administrative ports, which is an act rather than a lookup, and must not be repeated by a
    browser prefetch, a CDN revalidation or a back button. Name the organisation with `X-Zinn-Org` when
    you belong to more than one; a caller in exactly one org may omit it.

    Args:
        body (MigrationDiscoveryRequest): ⛔ A hostname, and deliberately **nothing else**. The
            whole value of this step is that it runs before a password exists — a prospect can be told
            what they are on, and what we will be able to take, without having trusted us with
            anything. A credential field here would put a third party's login on the wire for a
            request that cannot use it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MigrationDiscoveryResult
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
