from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.board_webhook_delivery_page import BoardWebhookDeliveryPage
from ...models.board_webhook_delivery_status import BoardWebhookDeliveryStatus
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    board_id: UUID,
    *,
    subscription_id: UUID | Unset = UNSET,
    status: BoardWebhookDeliveryStatus | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_subscription_id: str | Unset = UNSET
    if not isinstance(subscription_id, Unset):
        json_subscription_id = str(subscription_id)
    params["subscriptionId"] = json_subscription_id

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    params["limit"] = limit

    params["cursor"] = cursor

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/agency/boards/{board_id}/webhook-deliveries".format(
            board_id=quote(str(board_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BoardWebhookDeliveryPage | Error | None:
    if response.status_code == 200:
        response_200 = BoardWebhookDeliveryPage.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[BoardWebhookDeliveryPage | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    board_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    subscription_id: UUID | Unset = UNSET,
    status: BoardWebhookDeliveryStatus | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Response[BoardWebhookDeliveryPage | Error]:
    """What we sent, when, and what came back.

     The body is stored exactly as it was signed and sent, because "did it work" and "what did you send
    me" are different questions and only the second one is ever actually asked.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        subscription_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02
            §8). Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (BoardWebhookDeliveryStatus | Unset):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BoardWebhookDeliveryPage | Error]
    """

    kwargs = _get_kwargs(
        board_id=board_id,
        subscription_id=subscription_id,
        status=status,
        limit=limit,
        cursor=cursor,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    board_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    subscription_id: UUID | Unset = UNSET,
    status: BoardWebhookDeliveryStatus | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> BoardWebhookDeliveryPage | Error | None:
    """What we sent, when, and what came back.

     The body is stored exactly as it was signed and sent, because "did it work" and "what did you send
    me" are different questions and only the second one is ever actually asked.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        subscription_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02
            §8). Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (BoardWebhookDeliveryStatus | Unset):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BoardWebhookDeliveryPage | Error
    """

    return sync_detailed(
        board_id=board_id,
        client=client,
        subscription_id=subscription_id,
        status=status,
        limit=limit,
        cursor=cursor,
    ).parsed


async def asyncio_detailed(
    board_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    subscription_id: UUID | Unset = UNSET,
    status: BoardWebhookDeliveryStatus | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Response[BoardWebhookDeliveryPage | Error]:
    """What we sent, when, and what came back.

     The body is stored exactly as it was signed and sent, because "did it work" and "what did you send
    me" are different questions and only the second one is ever actually asked.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        subscription_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02
            §8). Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (BoardWebhookDeliveryStatus | Unset):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BoardWebhookDeliveryPage | Error]
    """

    kwargs = _get_kwargs(
        board_id=board_id,
        subscription_id=subscription_id,
        status=status,
        limit=limit,
        cursor=cursor,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    board_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    subscription_id: UUID | Unset = UNSET,
    status: BoardWebhookDeliveryStatus | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> BoardWebhookDeliveryPage | Error | None:
    """What we sent, when, and what came back.

     The body is stored exactly as it was signed and sent, because "did it work" and "what did you send
    me" are different questions and only the second one is ever actually asked.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        subscription_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02
            §8). Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (BoardWebhookDeliveryStatus | Unset):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BoardWebhookDeliveryPage | Error
    """

    return (
        await asyncio_detailed(
            board_id=board_id,
            client=client,
            subscription_id=subscription_id,
            status=status,
            limit=limit,
            cursor=cursor,
        )
    ).parsed
