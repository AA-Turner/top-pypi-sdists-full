from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.crypto_auto_renew_state import CryptoAutoRenewState
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    subscription_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/subscriptions/{subscription_id}/crypto-auto-renew".format(
            subscription_id=quote(str(subscription_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CryptoAutoRenewState | Error | None:
    if response.status_code == 200:
        response_200 = CryptoAutoRenewState.from_dict(response.json())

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
) -> Response[CryptoAutoRenewState | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[CryptoAutoRenewState | Error]:
    """Read this subscription's crypto auto-renew choice.

     Whether the subscription renews by a crypto payment link that NOWPayments e-mails before each
    renewal (`docs/1032`). `available` is `false` while staff have the feature switched off or the
    processor login is not configured — the dashboard hides the choice then. Requires
    `billing.payment.manage`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CryptoAutoRenewState | Error]
    """

    kwargs = _get_kwargs(
        subscription_id=subscription_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> CryptoAutoRenewState | Error | None:
    """Read this subscription's crypto auto-renew choice.

     Whether the subscription renews by a crypto payment link that NOWPayments e-mails before each
    renewal (`docs/1032`). `available` is `false` while staff have the feature switched off or the
    processor login is not configured — the dashboard hides the choice then. Requires
    `billing.payment.manage`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CryptoAutoRenewState | Error
    """

    return sync_detailed(
        subscription_id=subscription_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[CryptoAutoRenewState | Error]:
    """Read this subscription's crypto auto-renew choice.

     Whether the subscription renews by a crypto payment link that NOWPayments e-mails before each
    renewal (`docs/1032`). `available` is `false` while staff have the feature switched off or the
    processor login is not configured — the dashboard hides the choice then. Requires
    `billing.payment.manage`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CryptoAutoRenewState | Error]
    """

    kwargs = _get_kwargs(
        subscription_id=subscription_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> CryptoAutoRenewState | Error | None:
    """Read this subscription's crypto auto-renew choice.

     Whether the subscription renews by a crypto payment link that NOWPayments e-mails before each
    renewal (`docs/1032`). `available` is `false` while staff have the feature switched off or the
    processor login is not configured — the dashboard hides the choice then. Requires
    `billing.payment.manage`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CryptoAutoRenewState | Error
    """

    return (
        await asyncio_detailed(
            subscription_id=subscription_id,
            client=client,
        )
    ).parsed
