from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_preview_void_unbuilt_compute_server_response_200 import (
    AdminPreviewVoidUnbuiltComputeServerResponse200,
)
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/compute/servers/{server_id}/void-unbuilt".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminPreviewVoidUnbuiltComputeServerResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = AdminPreviewVoidUnbuiltComputeServerResponse200.from_dict(response.json())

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
) -> Response[AdminPreviewVoidUnbuiltComputeServerResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminPreviewVoidUnbuiltComputeServerResponse200 | Error]:
    """What voiding a never-built cloud server would return as Zinn® credit.

     DAY-0364 (VERIFY-X276 F1). Staff-only on `billing.refund`. Reads only: no supplier call, nothing
    written. Answers the Zinn® credit a void WOULD return per purse (`trial`, `general`) in integer
    minor units of `currency`, computed by the same code the void uses, so the confirm dialog names the
    exact amount. Once the server has been voided, `already` is true and the figures are what the first
    void returned.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPreviewVoidUnbuiltComputeServerResponse200 | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdminPreviewVoidUnbuiltComputeServerResponse200 | Error | None:
    """What voiding a never-built cloud server would return as Zinn® credit.

     DAY-0364 (VERIFY-X276 F1). Staff-only on `billing.refund`. Reads only: no supplier call, nothing
    written. Answers the Zinn® credit a void WOULD return per purse (`trial`, `general`) in integer
    minor units of `currency`, computed by the same code the void uses, so the confirm dialog names the
    exact amount. Once the server has been voided, `already` is true and the figures are what the first
    void returned.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPreviewVoidUnbuiltComputeServerResponse200 | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminPreviewVoidUnbuiltComputeServerResponse200 | Error]:
    """What voiding a never-built cloud server would return as Zinn® credit.

     DAY-0364 (VERIFY-X276 F1). Staff-only on `billing.refund`. Reads only: no supplier call, nothing
    written. Answers the Zinn® credit a void WOULD return per purse (`trial`, `general`) in integer
    minor units of `currency`, computed by the same code the void uses, so the confirm dialog names the
    exact amount. Once the server has been voided, `already` is true and the figures are what the first
    void returned.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPreviewVoidUnbuiltComputeServerResponse200 | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdminPreviewVoidUnbuiltComputeServerResponse200 | Error | None:
    """What voiding a never-built cloud server would return as Zinn® credit.

     DAY-0364 (VERIFY-X276 F1). Staff-only on `billing.refund`. Reads only: no supplier call, nothing
    written. Answers the Zinn® credit a void WOULD return per purse (`trial`, `general`) in integer
    minor units of `currency`, computed by the same code the void uses, so the confirm dialog names the
    exact amount. Once the server has been voided, `already` is true and the figures are what the first
    void returned.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPreviewVoidUnbuiltComputeServerResponse200 | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
        )
    ).parsed
