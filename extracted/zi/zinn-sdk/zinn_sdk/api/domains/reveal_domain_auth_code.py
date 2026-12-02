from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.auth_code import AuthCode
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    domain_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/domains/{domain_id}/auth-code".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AuthCode | Error | None:
    if response.status_code == 200:
        response_200 = AuthCode.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AuthCode | Error]:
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
) -> Response[AuthCode | Error]:
    """Reveal a domain's EPP transfer code.

     Returns the domain's EPP/auth code, which **authorizes transferring the domain to another
    registrar**. It is fetched from the registrar on demand, returned once, and never stored or logged
    by us; the response is `no-store`.

    A `POST` deliberately, despite reading: revealing a credential must not be something a page load, a
    prefetch, a browser-history entry or a cache can trigger. The reveal is audit-logged (the code
    itself never is). Requires `domains.dns.manage`.

    **422 where the registrar publishes no auth-code endpoint at all** (the Cloudflare route). The
    refusal names the way out rather than simply declining — a customer is entitled to leave, so support
    fetches the code rather than the transfer being delayed.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AuthCode | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AuthCode | Error | None:
    """Reveal a domain's EPP transfer code.

     Returns the domain's EPP/auth code, which **authorizes transferring the domain to another
    registrar**. It is fetched from the registrar on demand, returned once, and never stored or logged
    by us; the response is `no-store`.

    A `POST` deliberately, despite reading: revealing a credential must not be something a page load, a
    prefetch, a browser-history entry or a cache can trigger. The reveal is audit-logged (the code
    itself never is). Requires `domains.dns.manage`.

    **422 where the registrar publishes no auth-code endpoint at all** (the Cloudflare route). The
    refusal names the way out rather than simply declining — a customer is entitled to leave, so support
    fetches the code rather than the transfer being delayed.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AuthCode | Error
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AuthCode | Error]:
    """Reveal a domain's EPP transfer code.

     Returns the domain's EPP/auth code, which **authorizes transferring the domain to another
    registrar**. It is fetched from the registrar on demand, returned once, and never stored or logged
    by us; the response is `no-store`.

    A `POST` deliberately, despite reading: revealing a credential must not be something a page load, a
    prefetch, a browser-history entry or a cache can trigger. The reveal is audit-logged (the code
    itself never is). Requires `domains.dns.manage`.

    **422 where the registrar publishes no auth-code endpoint at all** (the Cloudflare route). The
    refusal names the way out rather than simply declining — a customer is entitled to leave, so support
    fetches the code rather than the transfer being delayed.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AuthCode | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AuthCode | Error | None:
    """Reveal a domain's EPP transfer code.

     Returns the domain's EPP/auth code, which **authorizes transferring the domain to another
    registrar**. It is fetched from the registrar on demand, returned once, and never stored or logged
    by us; the response is `no-store`.

    A `POST` deliberately, despite reading: revealing a credential must not be something a page load, a
    prefetch, a browser-history entry or a cache can trigger. The reveal is audit-logged (the code
    itself never is). Requires `domains.dns.manage`.

    **422 where the registrar publishes no auth-code endpoint at all** (the Cloudflare route). The
    refusal names the way out rather than simply declining — a customer is entitled to leave, so support
    fetches the code rather than the transfer being delayed.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AuthCode | Error
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
        )
    ).parsed
