from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.account_probe_result import AccountProbeResult
from ...models.error import Error
from ...models.provider_account_create import ProviderAccountCreate
from ...models.provider_account_with_probe import ProviderAccountWithProbe
from ...types import Response


def _get_kwargs(
    *,
    body: ProviderAccountCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/provider-accounts",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AccountProbeResult | Error | ProviderAccountWithProbe | None:
    if response.status_code == 200:
        response_200 = AccountProbeResult.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = ProviderAccountWithProbe.from_dict(response.json())

        return response_201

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
) -> Response[AccountProbeResult | Error | ProviderAccountWithProbe]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ProviderAccountCreate,
) -> Response[AccountProbeResult | Error | ProviderAccountWithProbe]:
    """Add a provider account, credential straight to Vault (staff, audit-logged).

     The credential in `credentials` is written **straight to Vault** and is never stored in, or readable
    back from, this API — the row keeps only a pointer. The engine probes the credential with a real
    authenticated call before storing it and persists the result on the row. Send `validate_only: true`
    to get that probe result **without storing anything**; that form answers `200` even for a dead
    credential, because "is this any good?" is the question and the answer is the response. Requires
    staff + `platform.provider_accounts.manage`.

    Args:
        body (ProviderAccountCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AccountProbeResult | Error | ProviderAccountWithProbe]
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
    body: ProviderAccountCreate,
) -> AccountProbeResult | Error | ProviderAccountWithProbe | None:
    """Add a provider account, credential straight to Vault (staff, audit-logged).

     The credential in `credentials` is written **straight to Vault** and is never stored in, or readable
    back from, this API — the row keeps only a pointer. The engine probes the credential with a real
    authenticated call before storing it and persists the result on the row. Send `validate_only: true`
    to get that probe result **without storing anything**; that form answers `200` even for a dead
    credential, because "is this any good?" is the question and the answer is the response. Requires
    staff + `platform.provider_accounts.manage`.

    Args:
        body (ProviderAccountCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AccountProbeResult | Error | ProviderAccountWithProbe
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ProviderAccountCreate,
) -> Response[AccountProbeResult | Error | ProviderAccountWithProbe]:
    """Add a provider account, credential straight to Vault (staff, audit-logged).

     The credential in `credentials` is written **straight to Vault** and is never stored in, or readable
    back from, this API — the row keeps only a pointer. The engine probes the credential with a real
    authenticated call before storing it and persists the result on the row. Send `validate_only: true`
    to get that probe result **without storing anything**; that form answers `200` even for a dead
    credential, because "is this any good?" is the question and the answer is the response. Requires
    staff + `platform.provider_accounts.manage`.

    Args:
        body (ProviderAccountCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AccountProbeResult | Error | ProviderAccountWithProbe]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ProviderAccountCreate,
) -> AccountProbeResult | Error | ProviderAccountWithProbe | None:
    """Add a provider account, credential straight to Vault (staff, audit-logged).

     The credential in `credentials` is written **straight to Vault** and is never stored in, or readable
    back from, this API — the row keeps only a pointer. The engine probes the credential with a real
    authenticated call before storing it and persists the result on the row. Send `validate_only: true`
    to get that probe result **without storing anything**; that form answers `200` even for a dead
    credential, because "is this any good?" is the question and the answer is the response. Requires
    staff + `platform.provider_accounts.manage`.

    Args:
        body (ProviderAccountCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AccountProbeResult | Error | ProviderAccountWithProbe
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
