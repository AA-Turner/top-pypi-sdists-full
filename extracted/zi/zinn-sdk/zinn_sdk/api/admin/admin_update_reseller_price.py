from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_reseller_price_update import AdminResellerPriceUpdate
from ...models.admin_reseller_price_updated import AdminResellerPriceUpdated
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    program_id: UUID,
    price_id: UUID,
    *,
    body: AdminResellerPriceUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/reseller/programs/{program_id}/prices/{price_id}".format(
            program_id=quote(str(program_id), safe=""),
            price_id=quote(str(price_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminResellerPriceUpdated | Error | None:
    if response.status_code == 200:
        response_200 = AdminResellerPriceUpdated.from_dict(response.json())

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
) -> Response[AdminResellerPriceUpdated | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    program_id: UUID,
    price_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminResellerPriceUpdate,
) -> Response[AdminResellerPriceUpdated | Error]:
    """Change what a reseller charges their client (staff).

     Owner ruling 2026-08-24. This edits somebody else's price list, and the audit row carrying the OLD
    and NEW amount is what makes it defensible — a reseller asking "who changed my price?" has an
    answer. Scoped by the programme, so a price belonging to another reseller answers 404. Requires
    staff `reseller.wholesale.manage`.

    Args:
        program_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        price_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminResellerPriceUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminResellerPriceUpdated | Error]
    """

    kwargs = _get_kwargs(
        program_id=program_id,
        price_id=price_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    program_id: UUID,
    price_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminResellerPriceUpdate,
) -> AdminResellerPriceUpdated | Error | None:
    """Change what a reseller charges their client (staff).

     Owner ruling 2026-08-24. This edits somebody else's price list, and the audit row carrying the OLD
    and NEW amount is what makes it defensible — a reseller asking "who changed my price?" has an
    answer. Scoped by the programme, so a price belonging to another reseller answers 404. Requires
    staff `reseller.wholesale.manage`.

    Args:
        program_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        price_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminResellerPriceUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminResellerPriceUpdated | Error
    """

    return sync_detailed(
        program_id=program_id,
        price_id=price_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    program_id: UUID,
    price_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminResellerPriceUpdate,
) -> Response[AdminResellerPriceUpdated | Error]:
    """Change what a reseller charges their client (staff).

     Owner ruling 2026-08-24. This edits somebody else's price list, and the audit row carrying the OLD
    and NEW amount is what makes it defensible — a reseller asking "who changed my price?" has an
    answer. Scoped by the programme, so a price belonging to another reseller answers 404. Requires
    staff `reseller.wholesale.manage`.

    Args:
        program_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        price_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminResellerPriceUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminResellerPriceUpdated | Error]
    """

    kwargs = _get_kwargs(
        program_id=program_id,
        price_id=price_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    program_id: UUID,
    price_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminResellerPriceUpdate,
) -> AdminResellerPriceUpdated | Error | None:
    """Change what a reseller charges their client (staff).

     Owner ruling 2026-08-24. This edits somebody else's price list, and the audit row carrying the OLD
    and NEW amount is what makes it defensible — a reseller asking "who changed my price?" has an
    answer. Scoped by the programme, so a price belonging to another reseller answers 404. Requires
    staff `reseller.wholesale.manage`.

    Args:
        program_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        price_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminResellerPriceUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminResellerPriceUpdated | Error
    """

    return (
        await asyncio_detailed(
            program_id=program_id,
            price_id=price_id,
            client=client,
            body=body,
        )
    ).parsed
