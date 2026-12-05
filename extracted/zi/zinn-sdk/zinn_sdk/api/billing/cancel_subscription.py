from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.subscription import Subscription
from ...types import Response


def _get_kwargs(
    subscription_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/subscriptions/{subscription_id}/cancel".format(
            subscription_id=quote(str(subscription_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | Subscription | None:
    if response.status_code == 200:
        response_200 = Subscription.from_dict(response.json())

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
) -> Response[Error | Subscription]:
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
) -> Response[Error | Subscription]:
    """Cancel a plan; it ends when the period already paid for ends.

     **Cancel plan** (owner answer A022, ANS-022). Every day already paid for is kept; at
    `current_period_end` the plan is `expired` and nothing is charged. No refund. Any PayPal agreement
    and NOWPayments plan is cancelled at the provider FIRST; a refused PayPal cancel refuses the request
    with the plan untouched (`422`, or `503` to retry). Undo before the period ends with `POST
    /v1/subscriptions/{subscriptionId}/auto-renew` and `true`. Requires `billing.payment.manage`;
    another tenant's plan is `404`; an ended plan is `422` (`SUBSCRIPTION_ENDED`). Audited as
    `billing.subscription.cancel`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Subscription]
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
) -> Error | Subscription | None:
    """Cancel a plan; it ends when the period already paid for ends.

     **Cancel plan** (owner answer A022, ANS-022). Every day already paid for is kept; at
    `current_period_end` the plan is `expired` and nothing is charged. No refund. Any PayPal agreement
    and NOWPayments plan is cancelled at the provider FIRST; a refused PayPal cancel refuses the request
    with the plan untouched (`422`, or `503` to retry). Undo before the period ends with `POST
    /v1/subscriptions/{subscriptionId}/auto-renew` and `true`. Requires `billing.payment.manage`;
    another tenant's plan is `404`; an ended plan is `422` (`SUBSCRIPTION_ENDED`). Audited as
    `billing.subscription.cancel`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Subscription
    """

    return sync_detailed(
        subscription_id=subscription_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | Subscription]:
    """Cancel a plan; it ends when the period already paid for ends.

     **Cancel plan** (owner answer A022, ANS-022). Every day already paid for is kept; at
    `current_period_end` the plan is `expired` and nothing is charged. No refund. Any PayPal agreement
    and NOWPayments plan is cancelled at the provider FIRST; a refused PayPal cancel refuses the request
    with the plan untouched (`422`, or `503` to retry). Undo before the period ends with `POST
    /v1/subscriptions/{subscriptionId}/auto-renew` and `true`. Requires `billing.payment.manage`;
    another tenant's plan is `404`; an ended plan is `422` (`SUBSCRIPTION_ENDED`). Audited as
    `billing.subscription.cancel`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Subscription]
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
) -> Error | Subscription | None:
    """Cancel a plan; it ends when the period already paid for ends.

     **Cancel plan** (owner answer A022, ANS-022). Every day already paid for is kept; at
    `current_period_end` the plan is `expired` and nothing is charged. No refund. Any PayPal agreement
    and NOWPayments plan is cancelled at the provider FIRST; a refused PayPal cancel refuses the request
    with the plan untouched (`422`, or `503` to retry). Undo before the period ends with `POST
    /v1/subscriptions/{subscriptionId}/auto-renew` and `true`. Requires `billing.payment.manage`;
    another tenant's plan is `404`; an ended plan is `422` (`SUBSCRIPTION_ENDED`). Audited as
    `billing.subscription.cancel`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Subscription
    """

    return (
        await asyncio_detailed(
            subscription_id=subscription_id,
            client=client,
        )
    ).parsed
