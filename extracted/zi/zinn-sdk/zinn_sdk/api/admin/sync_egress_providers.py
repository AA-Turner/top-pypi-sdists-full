from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.egress_provider_sync_started import EgressProviderSyncStarted
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/egress/providers/sync",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EgressProviderSyncStarted | Error | None:
    if response.status_code == 202:
        response_202 = EgressProviderSyncStarted.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[EgressProviderSyncStarted | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[EgressProviderSyncStarted | Error]:
    """Start the proxy provider sync now (staff, audit-logged).

     Starts the same Temporal workflow the 15-minute schedule runs (list proxies, upsert rows, request
    replacements for dead ones within the plan allowance). Returns 202 with the workflow id; the work
    never runs in the request. Audit action `egress.provider.sync`. 503
    `refusal.egress.providerSyncNotStarted` when the workflow could not be started. Requires staff +
    `platform.egress.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EgressProviderSyncStarted | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> EgressProviderSyncStarted | Error | None:
    """Start the proxy provider sync now (staff, audit-logged).

     Starts the same Temporal workflow the 15-minute schedule runs (list proxies, upsert rows, request
    replacements for dead ones within the plan allowance). Returns 202 with the workflow id; the work
    never runs in the request. Audit action `egress.provider.sync`. 503
    `refusal.egress.providerSyncNotStarted` when the workflow could not be started. Requires staff +
    `platform.egress.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EgressProviderSyncStarted | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[EgressProviderSyncStarted | Error]:
    """Start the proxy provider sync now (staff, audit-logged).

     Starts the same Temporal workflow the 15-minute schedule runs (list proxies, upsert rows, request
    replacements for dead ones within the plan allowance). Returns 202 with the workflow id; the work
    never runs in the request. Audit action `egress.provider.sync`. 503
    `refusal.egress.providerSyncNotStarted` when the workflow could not be started. Requires staff +
    `platform.egress.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EgressProviderSyncStarted | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> EgressProviderSyncStarted | Error | None:
    """Start the proxy provider sync now (staff, audit-logged).

     Starts the same Temporal workflow the 15-minute schedule runs (list proxies, upsert rows, request
    replacements for dead ones within the plan allowance). Returns 202 with the workflow id; the work
    never runs in the request. Audit action `egress.provider.sync`. 503
    `refusal.egress.providerSyncNotStarted` when the workflow could not be started. Requires staff +
    `platform.egress.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EgressProviderSyncStarted | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
