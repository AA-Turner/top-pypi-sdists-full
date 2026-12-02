from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.zinn_fixer import ZinnFixer
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/ops/fixer",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | ZinnFixer | None:
    if response.status_code == 200:
        response_200 = ZinnFixer.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | ZinnFixer]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ZinnFixer]:
    """The Zinn® fixer — its switch, schedule, per-action authority and recent actions.

     docs/963 (owner D62, 2026-10-08). After the morning log review classifies the last 24
    hours of errors, the fixer runs a library of safe, tested remediations in staged
    authority per action (docs/133: `propose` → `canary` → `fleet`), proves each, moves the
    NEEDS DEVELOPER items a proven fix answered into the known-fix ledger, and the developer
    e-mail carries only what it could not fix. It never touches money, customer-data
    deletion or the protected live-customer org. `recent` is the audit trail (newest 200).
    Staff only (`ops.deploys.read`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ZinnFixer]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ZinnFixer | None:
    """The Zinn® fixer — its switch, schedule, per-action authority and recent actions.

     docs/963 (owner D62, 2026-10-08). After the morning log review classifies the last 24
    hours of errors, the fixer runs a library of safe, tested remediations in staged
    authority per action (docs/133: `propose` → `canary` → `fleet`), proves each, moves the
    NEEDS DEVELOPER items a proven fix answered into the known-fix ledger, and the developer
    e-mail carries only what it could not fix. It never touches money, customer-data
    deletion or the protected live-customer org. `recent` is the audit trail (newest 200).
    Staff only (`ops.deploys.read`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ZinnFixer
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ZinnFixer]:
    """The Zinn® fixer — its switch, schedule, per-action authority and recent actions.

     docs/963 (owner D62, 2026-10-08). After the morning log review classifies the last 24
    hours of errors, the fixer runs a library of safe, tested remediations in staged
    authority per action (docs/133: `propose` → `canary` → `fleet`), proves each, moves the
    NEEDS DEVELOPER items a proven fix answered into the known-fix ledger, and the developer
    e-mail carries only what it could not fix. It never touches money, customer-data
    deletion or the protected live-customer org. `recent` is the audit trail (newest 200).
    Staff only (`ops.deploys.read`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ZinnFixer]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ZinnFixer | None:
    """The Zinn® fixer — its switch, schedule, per-action authority and recent actions.

     docs/963 (owner D62, 2026-10-08). After the morning log review classifies the last 24
    hours of errors, the fixer runs a library of safe, tested remediations in staged
    authority per action (docs/133: `propose` → `canary` → `fleet`), proves each, moves the
    NEEDS DEVELOPER items a proven fix answered into the known-fix ledger, and the developer
    e-mail carries only what it could not fix. It never touches money, customer-data
    deletion or the protected live-customer org. `recent` is the audit trail (newest 200).
    Staff only (`ops.deploys.read`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ZinnFixer
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
