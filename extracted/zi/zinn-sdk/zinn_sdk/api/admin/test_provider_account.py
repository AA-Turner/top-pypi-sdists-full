from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.provider_account_with_probe import ProviderAccountWithProbe
from ...types import Response


def _get_kwargs(
    account_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/provider-accounts/{account_id}/test".format(
            account_id=quote(str(account_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ProviderAccountWithProbe | None:
    if response.status_code == 200:
        response_200 = ProviderAccountWithProbe.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ProviderAccountWithProbe]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    account_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ProviderAccountWithProbe]:
    """Test the connection for real, and persist the result (staff, audit-logged).

     Makes a **real authenticated, provider-specific call** that exercises the permission the platform
    needs — not a reachability check, because a revoked credential passes a TCP connect and fails every
    real call. Discovers capabilities rather than assuming them: a read-only Cloudflare token reports
    connected with `missing` naming what it cannot do, and a credential whose permissions the provider
    will not enumerate reports them in `unverified` (amber) rather than as a green tick. The result is
    persisted on the account and drives the balancer. Answers `200` even when the credential is dead.
    Requires staff + `platform.provider_accounts.manage`.

    Args:
        account_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProviderAccountWithProbe]
    """

    kwargs = _get_kwargs(
        account_id=account_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    account_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ProviderAccountWithProbe | None:
    """Test the connection for real, and persist the result (staff, audit-logged).

     Makes a **real authenticated, provider-specific call** that exercises the permission the platform
    needs — not a reachability check, because a revoked credential passes a TCP connect and fails every
    real call. Discovers capabilities rather than assuming them: a read-only Cloudflare token reports
    connected with `missing` naming what it cannot do, and a credential whose permissions the provider
    will not enumerate reports them in `unverified` (amber) rather than as a green tick. The result is
    persisted on the account and drives the balancer. Answers `200` even when the credential is dead.
    Requires staff + `platform.provider_accounts.manage`.

    Args:
        account_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProviderAccountWithProbe
    """

    return sync_detailed(
        account_id=account_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    account_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ProviderAccountWithProbe]:
    """Test the connection for real, and persist the result (staff, audit-logged).

     Makes a **real authenticated, provider-specific call** that exercises the permission the platform
    needs — not a reachability check, because a revoked credential passes a TCP connect and fails every
    real call. Discovers capabilities rather than assuming them: a read-only Cloudflare token reports
    connected with `missing` naming what it cannot do, and a credential whose permissions the provider
    will not enumerate reports them in `unverified` (amber) rather than as a green tick. The result is
    persisted on the account and drives the balancer. Answers `200` even when the credential is dead.
    Requires staff + `platform.provider_accounts.manage`.

    Args:
        account_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProviderAccountWithProbe]
    """

    kwargs = _get_kwargs(
        account_id=account_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    account_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ProviderAccountWithProbe | None:
    """Test the connection for real, and persist the result (staff, audit-logged).

     Makes a **real authenticated, provider-specific call** that exercises the permission the platform
    needs — not a reachability check, because a revoked credential passes a TCP connect and fails every
    real call. Discovers capabilities rather than assuming them: a read-only Cloudflare token reports
    connected with `missing` naming what it cannot do, and a credential whose permissions the provider
    will not enumerate reports them in `unverified` (amber) rather than as a green tick. The result is
    persisted on the account and drives the balancer. Answers `200` even when the credential is dead.
    Requires staff + `platform.provider_accounts.manage`.

    Args:
        account_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProviderAccountWithProbe
    """

    return (
        await asyncio_detailed(
            account_id=account_id,
            client=client,
        )
    ).parsed
