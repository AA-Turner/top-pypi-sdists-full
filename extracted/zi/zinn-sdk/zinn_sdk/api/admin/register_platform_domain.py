from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.platform_domain import PlatformDomain
from ...models.register_platform_domain_request import RegisterPlatformDomainRequest
from ...types import Response


def _get_kwargs(
    *,
    body: RegisterPlatformDomainRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/platform-domains",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PlatformDomain | None:
    if response.status_code == 202:
        response_202 = PlatformDomain.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | PlatformDomain]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RegisterPlatformDomainRequest,
) -> Response[Error | PlatformDomain]:
    """Register a new domain in the platform's own name (staff).

     Buys `fqdn` through our own registrar path and starts the registration saga — register, delegate,
    create the DNS zone — compensating on failure. Requires `platform.domains.register` granted through
    a staff org.

    ⛔ **This spends money in Zinn Digital® Ltd's name**, which is why it is gated on its own permission
    rather than folded into `fleet.manage`: registering a domain and restarting a web server are not the
    same authority.

    Idempotent for the case that matters. `fqdn` is globally unique, so calling twice returns the
    existing row and starts nothing, and the saga underneath carries its own idempotency ledger — a
    duplicated start reconciles rather than buying the name twice. `202` because the registration is
    asynchronous; poll the `GET`.

    Args:
        body (RegisterPlatformDomainRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PlatformDomain]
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
    body: RegisterPlatformDomainRequest,
) -> Error | PlatformDomain | None:
    """Register a new domain in the platform's own name (staff).

     Buys `fqdn` through our own registrar path and starts the registration saga — register, delegate,
    create the DNS zone — compensating on failure. Requires `platform.domains.register` granted through
    a staff org.

    ⛔ **This spends money in Zinn Digital® Ltd's name**, which is why it is gated on its own permission
    rather than folded into `fleet.manage`: registering a domain and restarting a web server are not the
    same authority.

    Idempotent for the case that matters. `fqdn` is globally unique, so calling twice returns the
    existing row and starts nothing, and the saga underneath carries its own idempotency ledger — a
    duplicated start reconciles rather than buying the name twice. `202` because the registration is
    asynchronous; poll the `GET`.

    Args:
        body (RegisterPlatformDomainRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PlatformDomain
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RegisterPlatformDomainRequest,
) -> Response[Error | PlatformDomain]:
    """Register a new domain in the platform's own name (staff).

     Buys `fqdn` through our own registrar path and starts the registration saga — register, delegate,
    create the DNS zone — compensating on failure. Requires `platform.domains.register` granted through
    a staff org.

    ⛔ **This spends money in Zinn Digital® Ltd's name**, which is why it is gated on its own permission
    rather than folded into `fleet.manage`: registering a domain and restarting a web server are not the
    same authority.

    Idempotent for the case that matters. `fqdn` is globally unique, so calling twice returns the
    existing row and starts nothing, and the saga underneath carries its own idempotency ledger — a
    duplicated start reconciles rather than buying the name twice. `202` because the registration is
    asynchronous; poll the `GET`.

    Args:
        body (RegisterPlatformDomainRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PlatformDomain]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: RegisterPlatformDomainRequest,
) -> Error | PlatformDomain | None:
    """Register a new domain in the platform's own name (staff).

     Buys `fqdn` through our own registrar path and starts the registration saga — register, delegate,
    create the DNS zone — compensating on failure. Requires `platform.domains.register` granted through
    a staff org.

    ⛔ **This spends money in Zinn Digital® Ltd's name**, which is why it is gated on its own permission
    rather than folded into `fleet.manage`: registering a domain and restarting a web server are not the
    same authority.

    Idempotent for the case that matters. `fqdn` is globally unique, so calling twice returns the
    existing row and starts nothing, and the saga underneath carries its own idempotency ledger — a
    duplicated start reconciles rather than buying the name twice. `202` because the registration is
    asynchronous; poll the `GET`.

    Args:
        body (RegisterPlatformDomainRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PlatformDomain
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
