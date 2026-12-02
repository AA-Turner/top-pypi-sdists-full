from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.board_webhook_delivery import BoardWebhookDelivery
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    board_id: UUID,
    delivery_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/agency/boards/{board_id}/webhook-deliveries/{delivery_id}/replay".format(
            board_id=quote(str(board_id), safe=""),
            delivery_id=quote(str(delivery_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BoardWebhookDelivery | Error | None:
    if response.status_code == 202:
        response_202 = BoardWebhookDelivery.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[BoardWebhookDelivery | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    board_id: UUID,
    delivery_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[BoardWebhookDelivery | Error]:
    """Send the same payload again.

     Re-sends the STORED bytes with a fresh timestamp and a fresh signature over those same bytes.
    Nothing is re-serialised — a different byte string would produce a signature the receiver cannot
    verify, which fails as *"your signatures are wrong"* on their side and is unfalsifiable from ours.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        delivery_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BoardWebhookDelivery | Error]
    """

    kwargs = _get_kwargs(
        board_id=board_id,
        delivery_id=delivery_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    board_id: UUID,
    delivery_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> BoardWebhookDelivery | Error | None:
    """Send the same payload again.

     Re-sends the STORED bytes with a fresh timestamp and a fresh signature over those same bytes.
    Nothing is re-serialised — a different byte string would produce a signature the receiver cannot
    verify, which fails as *"your signatures are wrong"* on their side and is unfalsifiable from ours.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        delivery_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BoardWebhookDelivery | Error
    """

    return sync_detailed(
        board_id=board_id,
        delivery_id=delivery_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    board_id: UUID,
    delivery_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[BoardWebhookDelivery | Error]:
    """Send the same payload again.

     Re-sends the STORED bytes with a fresh timestamp and a fresh signature over those same bytes.
    Nothing is re-serialised — a different byte string would produce a signature the receiver cannot
    verify, which fails as *"your signatures are wrong"* on their side and is unfalsifiable from ours.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        delivery_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BoardWebhookDelivery | Error]
    """

    kwargs = _get_kwargs(
        board_id=board_id,
        delivery_id=delivery_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    board_id: UUID,
    delivery_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> BoardWebhookDelivery | Error | None:
    """Send the same payload again.

     Re-sends the STORED bytes with a fresh timestamp and a fresh signature over those same bytes.
    Nothing is re-serialised — a different byte string would produce a signature the receiver cannot
    verify, which fails as *"your signatures are wrong"* on their side and is unfalsifiable from ours.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        delivery_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BoardWebhookDelivery | Error
    """

    return (
        await asyncio_detailed(
            board_id=board_id,
            delivery_id=delivery_id,
            client=client,
        )
    ).parsed
