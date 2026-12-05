from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.renewal_method import RenewalMethod
from ...types import Response


def _get_kwargs(
    subscription_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/subscriptions/{subscription_id}/renewal-method".format(
            subscription_id=quote(str(subscription_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | RenewalMethod | None:
    if response.status_code == 200:
        response_200 = RenewalMethod.from_dict(response.json())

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
) -> Response[Error | RenewalMethod]:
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
) -> Response[Error | RenewalMethod]:
    """Read how this plan renews (auto or by hand, and by which method).

     The one per-plan "How this renews" read: `mode` (`auto` or `by_hand`), the `method` an automatic
    renewal uses (`card` or `paypal`), or `crypto` under `by_hand` when the customer asked for a crypto
    payment link with each renewal invoice (P6c-026; null when by hand otherwise), and the paid-until
    date, which no change of method ever moves. Requires `billing.payment.manage`; another tenant's plan
    is 404.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RenewalMethod]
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
) -> Error | RenewalMethod | None:
    """Read how this plan renews (auto or by hand, and by which method).

     The one per-plan "How this renews" read: `mode` (`auto` or `by_hand`), the `method` an automatic
    renewal uses (`card` or `paypal`), or `crypto` under `by_hand` when the customer asked for a crypto
    payment link with each renewal invoice (P6c-026; null when by hand otherwise), and the paid-until
    date, which no change of method ever moves. Requires `billing.payment.manage`; another tenant's plan
    is 404.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RenewalMethod
    """

    return sync_detailed(
        subscription_id=subscription_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | RenewalMethod]:
    """Read how this plan renews (auto or by hand, and by which method).

     The one per-plan "How this renews" read: `mode` (`auto` or `by_hand`), the `method` an automatic
    renewal uses (`card` or `paypal`), or `crypto` under `by_hand` when the customer asked for a crypto
    payment link with each renewal invoice (P6c-026; null when by hand otherwise), and the paid-until
    date, which no change of method ever moves. Requires `billing.payment.manage`; another tenant's plan
    is 404.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RenewalMethod]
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
) -> Error | RenewalMethod | None:
    """Read how this plan renews (auto or by hand, and by which method).

     The one per-plan "How this renews" read: `mode` (`auto` or `by_hand`), the `method` an automatic
    renewal uses (`card` or `paypal`), or `crypto` under `by_hand` when the customer asked for a crypto
    payment link with each renewal invoice (P6c-026; null when by hand otherwise), and the paid-until
    date, which no change of method ever moves. Requires `billing.payment.manage`; another tenant's plan
    is 404.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RenewalMethod
    """

    return (
        await asyncio_detailed(
            subscription_id=subscription_id,
            client=client,
        )
    ).parsed
