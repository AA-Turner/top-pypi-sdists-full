from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.egress_credential_pointer import EgressCredentialPointer
from ...models.egress_credential_write import EgressCredentialWrite
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: EgressCredentialWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/egress/credentials",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EgressCredentialPointer | Error | None:
    if response.status_code == 200:
        response_200 = EgressCredentialPointer.from_dict(response.json())

        return response_200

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
) -> Response[EgressCredentialPointer | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EgressCredentialWrite,
) -> Response[EgressCredentialPointer | Error]:
    """Store the proxy provider account credential in Vault (staff).

     Writes the provider account's username/password to **Vault** and returns only the pointer. The
    credential is never stored on a proxy row, never returned by any endpoint, and never written to an
    audit entry (§2.4).

    One credential per provider **account**, not per proxy: every address on a SquidProxies account
    authenticates with the same pair, so a per-row copy would be fifty copies of one secret to rotate.

    `vault_path` must sit under a prefix the engine's own Vault policy grants (`platform/` or `orgs/`).
    A path outside them is refused here rather than accepted and then failing at runtime as
    `unresolvable: VaultError` — which is exactly how the pool came to be 100% dead with fifty rows
    pointing at an unreadable path.

    With `apply_to_all`, every proxy row is repointed at this pointer in the same request, because the
    `ZinnEgressPoolEmpty` runbook promises the pool can be fixed from the console. Requires staff +
    `platform.egress.manage`.

    Args:
        body (EgressCredentialWrite): A proxy provider account credential. Goes to Vault; never to
            a row, a response or a log.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EgressCredentialPointer | Error]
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
    body: EgressCredentialWrite,
) -> EgressCredentialPointer | Error | None:
    """Store the proxy provider account credential in Vault (staff).

     Writes the provider account's username/password to **Vault** and returns only the pointer. The
    credential is never stored on a proxy row, never returned by any endpoint, and never written to an
    audit entry (§2.4).

    One credential per provider **account**, not per proxy: every address on a SquidProxies account
    authenticates with the same pair, so a per-row copy would be fifty copies of one secret to rotate.

    `vault_path` must sit under a prefix the engine's own Vault policy grants (`platform/` or `orgs/`).
    A path outside them is refused here rather than accepted and then failing at runtime as
    `unresolvable: VaultError` — which is exactly how the pool came to be 100% dead with fifty rows
    pointing at an unreadable path.

    With `apply_to_all`, every proxy row is repointed at this pointer in the same request, because the
    `ZinnEgressPoolEmpty` runbook promises the pool can be fixed from the console. Requires staff +
    `platform.egress.manage`.

    Args:
        body (EgressCredentialWrite): A proxy provider account credential. Goes to Vault; never to
            a row, a response or a log.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EgressCredentialPointer | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EgressCredentialWrite,
) -> Response[EgressCredentialPointer | Error]:
    """Store the proxy provider account credential in Vault (staff).

     Writes the provider account's username/password to **Vault** and returns only the pointer. The
    credential is never stored on a proxy row, never returned by any endpoint, and never written to an
    audit entry (§2.4).

    One credential per provider **account**, not per proxy: every address on a SquidProxies account
    authenticates with the same pair, so a per-row copy would be fifty copies of one secret to rotate.

    `vault_path` must sit under a prefix the engine's own Vault policy grants (`platform/` or `orgs/`).
    A path outside them is refused here rather than accepted and then failing at runtime as
    `unresolvable: VaultError` — which is exactly how the pool came to be 100% dead with fifty rows
    pointing at an unreadable path.

    With `apply_to_all`, every proxy row is repointed at this pointer in the same request, because the
    `ZinnEgressPoolEmpty` runbook promises the pool can be fixed from the console. Requires staff +
    `platform.egress.manage`.

    Args:
        body (EgressCredentialWrite): A proxy provider account credential. Goes to Vault; never to
            a row, a response or a log.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EgressCredentialPointer | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: EgressCredentialWrite,
) -> EgressCredentialPointer | Error | None:
    """Store the proxy provider account credential in Vault (staff).

     Writes the provider account's username/password to **Vault** and returns only the pointer. The
    credential is never stored on a proxy row, never returned by any endpoint, and never written to an
    audit entry (§2.4).

    One credential per provider **account**, not per proxy: every address on a SquidProxies account
    authenticates with the same pair, so a per-row copy would be fifty copies of one secret to rotate.

    `vault_path` must sit under a prefix the engine's own Vault policy grants (`platform/` or `orgs/`).
    A path outside them is refused here rather than accepted and then failing at runtime as
    `unresolvable: VaultError` — which is exactly how the pool came to be 100% dead with fifty rows
    pointing at an unreadable path.

    With `apply_to_all`, every proxy row is repointed at this pointer in the same request, because the
    `ZinnEgressPoolEmpty` runbook promises the pool can be fixed from the console. Requires staff +
    `platform.egress.manage`.

    Args:
        body (EgressCredentialWrite): A proxy provider account credential. Goes to Vault; never to
            a row, a response or a log.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EgressCredentialPointer | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
