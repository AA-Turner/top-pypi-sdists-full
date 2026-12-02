from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.board_webhook_with_secret import BoardWebhookWithSecret
from ...models.board_webhook_write import BoardWebhookWrite
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    board_id: UUID,
    *,
    body: BoardWebhookWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/agency/boards/{board_id}/webhooks".format(
            board_id=quote(str(board_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BoardWebhookWithSecret | Error | None:
    if response.status_code == 201:
        response_201 = BoardWebhookWithSecret.from_dict(response.json())

        return response_201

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[BoardWebhookWithSecret | Error]:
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
    body: BoardWebhookWrite,
) -> Response[BoardWebhookWithSecret | Error]:
    """Add an outbound webhook.

     HTTPS only. We mint the signing secret and return it **once, in this response**. There is no
    endpoint that can read it back, so keep it — rotate to get a new one.

    Deliveries are signed `X-Zinn-Signature: sha256=<hmac over "<timestamp>.<body>">` with `X-Zinn-
    Timestamp`, `X-Zinn-Delivery` and `X-Zinn-Event` beside them. The timestamp is bound INTO the
    signature so a captured request cannot be replayed for ever, and so a receiver cannot be tricked
    about which timestamp it was.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BoardWebhookWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BoardWebhookWithSecret | Error]
    """

    kwargs = _get_kwargs(
        board_id=board_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    board_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BoardWebhookWrite,
) -> BoardWebhookWithSecret | Error | None:
    """Add an outbound webhook.

     HTTPS only. We mint the signing secret and return it **once, in this response**. There is no
    endpoint that can read it back, so keep it — rotate to get a new one.

    Deliveries are signed `X-Zinn-Signature: sha256=<hmac over "<timestamp>.<body>">` with `X-Zinn-
    Timestamp`, `X-Zinn-Delivery` and `X-Zinn-Event` beside them. The timestamp is bound INTO the
    signature so a captured request cannot be replayed for ever, and so a receiver cannot be tricked
    about which timestamp it was.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BoardWebhookWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BoardWebhookWithSecret | Error
    """

    return sync_detailed(
        board_id=board_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    board_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BoardWebhookWrite,
) -> Response[BoardWebhookWithSecret | Error]:
    """Add an outbound webhook.

     HTTPS only. We mint the signing secret and return it **once, in this response**. There is no
    endpoint that can read it back, so keep it — rotate to get a new one.

    Deliveries are signed `X-Zinn-Signature: sha256=<hmac over "<timestamp>.<body>">` with `X-Zinn-
    Timestamp`, `X-Zinn-Delivery` and `X-Zinn-Event` beside them. The timestamp is bound INTO the
    signature so a captured request cannot be replayed for ever, and so a receiver cannot be tricked
    about which timestamp it was.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BoardWebhookWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BoardWebhookWithSecret | Error]
    """

    kwargs = _get_kwargs(
        board_id=board_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    board_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BoardWebhookWrite,
) -> BoardWebhookWithSecret | Error | None:
    """Add an outbound webhook.

     HTTPS only. We mint the signing secret and return it **once, in this response**. There is no
    endpoint that can read it back, so keep it — rotate to get a new one.

    Deliveries are signed `X-Zinn-Signature: sha256=<hmac over "<timestamp>.<body>">` with `X-Zinn-
    Timestamp`, `X-Zinn-Delivery` and `X-Zinn-Event` beside them. The timestamp is bound INTO the
    signature so a captured request cannot be replayed for ever, and so a receiver cannot be tricked
    about which timestamp it was.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BoardWebhookWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BoardWebhookWithSecret | Error
    """

    return (
        await asyncio_detailed(
            board_id=board_id,
            client=client,
            body=body,
        )
    ).parsed
