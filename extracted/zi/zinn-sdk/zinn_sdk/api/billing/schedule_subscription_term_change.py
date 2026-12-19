from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.subscription_term_schedule import SubscriptionTermSchedule
from ...types import Response


def _get_kwargs(
    subscription_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/subscriptions/{subscription_id}/term/schedule".format(
            subscription_id=quote(str(subscription_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SubscriptionTermSchedule | None:
    if response.status_code == 200:
        response_200 = SubscriptionTermSchedule.from_dict(response.json())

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
) -> Response[Error | SubscriptionTermSchedule]:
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
) -> Response[Error | SubscriptionTermSchedule]:
    """Schedule a yearly subscription to renew monthly at the end of its paid year.

     Records the change; **charges nothing and refunds nothing**. The renewal at the end of the paid year
    is priced at the monthly price snapshotted here and buys one month; the plan renews monthly from
    then on. An unpaid early renewal order (invoice me) for the coming year is voided. Requires
    `billing.payment.manage`. `422` with nothing written for every reason `GET` names
    (`refusal.termSchedule.notLive`, `refusal.termSchedule.notAvailable`,
    `refusal.termSchedule.renewalStarted`) and for `refusal.termSchedule.alreadyScheduled`. Audited as
    `billing.subscription.term.schedule`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SubscriptionTermSchedule]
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
) -> Error | SubscriptionTermSchedule | None:
    """Schedule a yearly subscription to renew monthly at the end of its paid year.

     Records the change; **charges nothing and refunds nothing**. The renewal at the end of the paid year
    is priced at the monthly price snapshotted here and buys one month; the plan renews monthly from
    then on. An unpaid early renewal order (invoice me) for the coming year is voided. Requires
    `billing.payment.manage`. `422` with nothing written for every reason `GET` names
    (`refusal.termSchedule.notLive`, `refusal.termSchedule.notAvailable`,
    `refusal.termSchedule.renewalStarted`) and for `refusal.termSchedule.alreadyScheduled`. Audited as
    `billing.subscription.term.schedule`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SubscriptionTermSchedule
    """

    return sync_detailed(
        subscription_id=subscription_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SubscriptionTermSchedule]:
    """Schedule a yearly subscription to renew monthly at the end of its paid year.

     Records the change; **charges nothing and refunds nothing**. The renewal at the end of the paid year
    is priced at the monthly price snapshotted here and buys one month; the plan renews monthly from
    then on. An unpaid early renewal order (invoice me) for the coming year is voided. Requires
    `billing.payment.manage`. `422` with nothing written for every reason `GET` names
    (`refusal.termSchedule.notLive`, `refusal.termSchedule.notAvailable`,
    `refusal.termSchedule.renewalStarted`) and for `refusal.termSchedule.alreadyScheduled`. Audited as
    `billing.subscription.term.schedule`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SubscriptionTermSchedule]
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
) -> Error | SubscriptionTermSchedule | None:
    """Schedule a yearly subscription to renew monthly at the end of its paid year.

     Records the change; **charges nothing and refunds nothing**. The renewal at the end of the paid year
    is priced at the monthly price snapshotted here and buys one month; the plan renews monthly from
    then on. An unpaid early renewal order (invoice me) for the coming year is voided. Requires
    `billing.payment.manage`. `422` with nothing written for every reason `GET` names
    (`refusal.termSchedule.notLive`, `refusal.termSchedule.notAvailable`,
    `refusal.termSchedule.renewalStarted`) and for `refusal.termSchedule.alreadyScheduled`. Audited as
    `billing.subscription.term.schedule`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SubscriptionTermSchedule
    """

    return (
        await asyncio_detailed(
            subscription_id=subscription_id,
            client=client,
        )
    ).parsed
