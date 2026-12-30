from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.order_line_registrant_confirm_request import OrderLineRegistrantConfirmRequest
from ...models.order_line_registrant_confirmed import OrderLineRegistrantConfirmed
from ...types import Response


def _get_kwargs(
    order_id: UUID,
    line_id: UUID,
    *,
    body: OrderLineRegistrantConfirmRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/orders/{order_id}/lines/{line_id}/registrant/confirm".format(
            order_id=quote(str(order_id), safe=""),
            line_id=quote(str(line_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | OrderLineRegistrantConfirmed | None:
    if response.status_code == 202:
        response_202 = OrderLineRegistrantConfirmed.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | OrderLineRegistrantConfirmed]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    order_id: UUID,
    line_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrderLineRegistrantConfirmRequest,
) -> Response[Error | OrderLineRegistrantConfirmed]:
    """Confirm the new owner of your held domain transfer.

     Redeems the link mailed by `requestOrderLineRegistrantChange`. The new owner is saved and the
    transfer is sent again. The link works once; a used, replaced or expired link is a `409` with detail
    code `link_invalid`. Only the account owner, signed in, may confirm (`403` for every other member
    and for API keys). Audit-logged.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        line_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrderLineRegistrantConfirmRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrderLineRegistrantConfirmed]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
        line_id=line_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    order_id: UUID,
    line_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrderLineRegistrantConfirmRequest,
) -> Error | OrderLineRegistrantConfirmed | None:
    """Confirm the new owner of your held domain transfer.

     Redeems the link mailed by `requestOrderLineRegistrantChange`. The new owner is saved and the
    transfer is sent again. The link works once; a used, replaced or expired link is a `409` with detail
    code `link_invalid`. Only the account owner, signed in, may confirm (`403` for every other member
    and for API keys). Audit-logged.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        line_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrderLineRegistrantConfirmRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrderLineRegistrantConfirmed
    """

    return sync_detailed(
        order_id=order_id,
        line_id=line_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    order_id: UUID,
    line_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrderLineRegistrantConfirmRequest,
) -> Response[Error | OrderLineRegistrantConfirmed]:
    """Confirm the new owner of your held domain transfer.

     Redeems the link mailed by `requestOrderLineRegistrantChange`. The new owner is saved and the
    transfer is sent again. The link works once; a used, replaced or expired link is a `409` with detail
    code `link_invalid`. Only the account owner, signed in, may confirm (`403` for every other member
    and for API keys). Audit-logged.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        line_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrderLineRegistrantConfirmRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrderLineRegistrantConfirmed]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
        line_id=line_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    order_id: UUID,
    line_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrderLineRegistrantConfirmRequest,
) -> Error | OrderLineRegistrantConfirmed | None:
    """Confirm the new owner of your held domain transfer.

     Redeems the link mailed by `requestOrderLineRegistrantChange`. The new owner is saved and the
    transfer is sent again. The link works once; a used, replaced or expired link is a `409` with detail
    code `link_invalid`. Only the account owner, signed in, may confirm (`403` for every other member
    and for API keys). Audit-logged.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        line_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrderLineRegistrantConfirmRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrderLineRegistrantConfirmed
    """

    return (
        await asyncio_detailed(
            order_id=order_id,
            line_id=line_id,
            client=client,
            body=body,
        )
    ).parsed
