from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_blocked_order_domain_envelope import AdminBlockedOrderDomainEnvelope
from ...models.admin_blocked_order_domain_update import AdminBlockedOrderDomainUpdate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    entry_id: UUID,
    *,
    body: AdminBlockedOrderDomainUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/blocked-order-domains/{entry_id}".format(
            entry_id=quote(str(entry_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminBlockedOrderDomainEnvelope | Error | None:
    if response.status_code == 200:
        response_200 = AdminBlockedOrderDomainEnvelope.from_dict(response.json())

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
) -> Response[AdminBlockedOrderDomainEnvelope | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    entry_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminBlockedOrderDomainUpdate,
) -> Response[AdminBlockedOrderDomainEnvelope | Error]:
    """Switch a blocked-domain entry on or off, or edit its note (staff, audit-logged).

     An entry is never deleted, so the history stays readable. Requires `abuse.manage`.

    Args:
        entry_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminBlockedOrderDomainUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminBlockedOrderDomainEnvelope | Error]
    """

    kwargs = _get_kwargs(
        entry_id=entry_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    entry_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminBlockedOrderDomainUpdate,
) -> AdminBlockedOrderDomainEnvelope | Error | None:
    """Switch a blocked-domain entry on or off, or edit its note (staff, audit-logged).

     An entry is never deleted, so the history stays readable. Requires `abuse.manage`.

    Args:
        entry_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminBlockedOrderDomainUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminBlockedOrderDomainEnvelope | Error
    """

    return sync_detailed(
        entry_id=entry_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    entry_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminBlockedOrderDomainUpdate,
) -> Response[AdminBlockedOrderDomainEnvelope | Error]:
    """Switch a blocked-domain entry on or off, or edit its note (staff, audit-logged).

     An entry is never deleted, so the history stays readable. Requires `abuse.manage`.

    Args:
        entry_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminBlockedOrderDomainUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminBlockedOrderDomainEnvelope | Error]
    """

    kwargs = _get_kwargs(
        entry_id=entry_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    entry_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminBlockedOrderDomainUpdate,
) -> AdminBlockedOrderDomainEnvelope | Error | None:
    """Switch a blocked-domain entry on or off, or edit its note (staff, audit-logged).

     An entry is never deleted, so the history stays readable. Requires `abuse.manage`.

    Args:
        entry_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminBlockedOrderDomainUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminBlockedOrderDomainEnvelope | Error
    """

    return (
        await asyncio_detailed(
            entry_id=entry_id,
            client=client,
            body=body,
        )
    ).parsed
