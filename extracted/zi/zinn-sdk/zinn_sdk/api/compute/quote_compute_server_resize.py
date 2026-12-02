from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_resize_quote import ComputeResizeQuote
from ...models.compute_resize_request import ComputeResizeRequest
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    *,
    body: ComputeResizeRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/{server_id}/resize/quote".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeResizeQuote | Error | None:
    if response.status_code == 200:
        response_200 = ComputeResizeQuote.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ComputeResizeQuote | Error]:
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
    body: ComputeResizeRequest,
) -> Response[ComputeResizeQuote | Error]:
    """Get what resizing a server would cost, before the charge.

     The provider's own figure for moving this machine to another size. A `POST` that changes nothing,
    deliberately: the size being quoted is a body field, and a quote is not a cacheable representation
    of a resource. ⛔ Showing it is not optional — an upgrade charged at an unstated amount is a refund
    request (§2.8).

    ⛔ `amount` is the provider's own **string**, unparsed, and it carries **no currency field**.
    Inventing one to fit a money type would put a number in front of a customer in the wrong currency,
    so a client renders it exactly as the provider stated it and labels it as the provider's estimate.

    `404` for a server that is not the caller's; `422` for a size the provider does not offer or a
    machine that is not in an operable state. Requires `sites.view` — reading a price commits to
    nothing.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeResizeRequest): The machine size to move to. Send `plan_code` on an own-
            account range (W43-48): several plans are built on one machine type there, so a type alone
            is refused when it is ambiguous. At least one of the two is required.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeResizeQuote | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeResizeRequest,
) -> ComputeResizeQuote | Error | None:
    """Get what resizing a server would cost, before the charge.

     The provider's own figure for moving this machine to another size. A `POST` that changes nothing,
    deliberately: the size being quoted is a body field, and a quote is not a cacheable representation
    of a resource. ⛔ Showing it is not optional — an upgrade charged at an unstated amount is a refund
    request (§2.8).

    ⛔ `amount` is the provider's own **string**, unparsed, and it carries **no currency field**.
    Inventing one to fit a money type would put a number in front of a customer in the wrong currency,
    so a client renders it exactly as the provider stated it and labels it as the provider's estimate.

    `404` for a server that is not the caller's; `422` for a size the provider does not offer or a
    machine that is not in an operable state. Requires `sites.view` — reading a price commits to
    nothing.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeResizeRequest): The machine size to move to. Send `plan_code` on an own-
            account range (W43-48): several plans are built on one machine type there, so a type alone
            is refused when it is ambiguous. At least one of the two is required.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeResizeQuote | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeResizeRequest,
) -> Response[ComputeResizeQuote | Error]:
    """Get what resizing a server would cost, before the charge.

     The provider's own figure for moving this machine to another size. A `POST` that changes nothing,
    deliberately: the size being quoted is a body field, and a quote is not a cacheable representation
    of a resource. ⛔ Showing it is not optional — an upgrade charged at an unstated amount is a refund
    request (§2.8).

    ⛔ `amount` is the provider's own **string**, unparsed, and it carries **no currency field**.
    Inventing one to fit a money type would put a number in front of a customer in the wrong currency,
    so a client renders it exactly as the provider stated it and labels it as the provider's estimate.

    `404` for a server that is not the caller's; `422` for a size the provider does not offer or a
    machine that is not in an operable state. Requires `sites.view` — reading a price commits to
    nothing.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeResizeRequest): The machine size to move to. Send `plan_code` on an own-
            account range (W43-48): several plans are built on one machine type there, so a type alone
            is refused when it is ambiguous. At least one of the two is required.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeResizeQuote | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeResizeRequest,
) -> ComputeResizeQuote | Error | None:
    """Get what resizing a server would cost, before the charge.

     The provider's own figure for moving this machine to another size. A `POST` that changes nothing,
    deliberately: the size being quoted is a body field, and a quote is not a cacheable representation
    of a resource. ⛔ Showing it is not optional — an upgrade charged at an unstated amount is a refund
    request (§2.8).

    ⛔ `amount` is the provider's own **string**, unparsed, and it carries **no currency field**.
    Inventing one to fit a money type would put a number in front of a customer in the wrong currency,
    so a client renders it exactly as the provider stated it and labels it as the provider's estimate.

    `404` for a server that is not the caller's; `422` for a size the provider does not offer or a
    machine that is not in an operable state. Requires `sites.view` — reading a price commits to
    nothing.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeResizeRequest): The machine size to move to. Send `plan_code` on an own-
            account range (W43-48): several plans are built on one machine type there, so a type alone
            is refused when it is ambiguous. At least one of the two is required.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeResizeQuote | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
        )
    ).parsed
