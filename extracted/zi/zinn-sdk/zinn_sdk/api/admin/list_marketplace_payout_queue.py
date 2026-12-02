from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_payout_queue_page import MarketplacePayoutQueuePage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    hold_reason: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["hold_reason"] = hold_reason

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/marketplace/payout-queue",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplacePayoutQueuePage | None:
    if response.status_code == 200:
        response_200 = MarketplacePayoutQueuePage.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarketplacePayoutQueuePage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    hold_reason: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | MarketplacePayoutQueuePage]:
    """Payouts held for an operator to send by hand.

     ⚖️ The owner ruled on 2026-08-28 that driverless rails go live **staff-operated** — a person works
    this queue and sends the money. `payouts._send` holds those payouts under `awaiting_manual_send`,
    and the three alerts in `deploy/platform/observability/payout-queue-prometheusrule.yaml` page about
    exactly this population. Until W39-V there was no screen behind them: the CRITICAL alert's own text
    sent an operator to `#/marketplace-payouts`, which renders the payout-DESTINATION review queue —
    addresses, not money.

    Defaults to `awaiting_manual_send`. `hold_reason` narrows to any single named reason, and `all`
    widens to every held payout — so "why is this seller not paid" can be answered for the reasons the
    SELLER fixes without mixing them into the queue an operator is asked to clear.

    ⭐ The `summary` block is what makes an empty list readable (CLAUDE.md §2.44): a blind version of
    this endpoint returns an empty array and so does a genuinely empty queue, so the counts travel with
    the page. `held_total` non-zero beside `awaiting_manual_send: 0` says "payouts are held, none of
    them are yours".

    Args:
        hold_reason (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePayoutQueuePage]
    """

    kwargs = _get_kwargs(
        hold_reason=hold_reason,
        cursor=cursor,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    hold_reason: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | MarketplacePayoutQueuePage | None:
    """Payouts held for an operator to send by hand.

     ⚖️ The owner ruled on 2026-08-28 that driverless rails go live **staff-operated** — a person works
    this queue and sends the money. `payouts._send` holds those payouts under `awaiting_manual_send`,
    and the three alerts in `deploy/platform/observability/payout-queue-prometheusrule.yaml` page about
    exactly this population. Until W39-V there was no screen behind them: the CRITICAL alert's own text
    sent an operator to `#/marketplace-payouts`, which renders the payout-DESTINATION review queue —
    addresses, not money.

    Defaults to `awaiting_manual_send`. `hold_reason` narrows to any single named reason, and `all`
    widens to every held payout — so "why is this seller not paid" can be answered for the reasons the
    SELLER fixes without mixing them into the queue an operator is asked to clear.

    ⭐ The `summary` block is what makes an empty list readable (CLAUDE.md §2.44): a blind version of
    this endpoint returns an empty array and so does a genuinely empty queue, so the counts travel with
    the page. `held_total` non-zero beside `awaiting_manual_send: 0` says "payouts are held, none of
    them are yours".

    Args:
        hold_reason (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePayoutQueuePage
    """

    return sync_detailed(
        client=client,
        hold_reason=hold_reason,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    hold_reason: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | MarketplacePayoutQueuePage]:
    """Payouts held for an operator to send by hand.

     ⚖️ The owner ruled on 2026-08-28 that driverless rails go live **staff-operated** — a person works
    this queue and sends the money. `payouts._send` holds those payouts under `awaiting_manual_send`,
    and the three alerts in `deploy/platform/observability/payout-queue-prometheusrule.yaml` page about
    exactly this population. Until W39-V there was no screen behind them: the CRITICAL alert's own text
    sent an operator to `#/marketplace-payouts`, which renders the payout-DESTINATION review queue —
    addresses, not money.

    Defaults to `awaiting_manual_send`. `hold_reason` narrows to any single named reason, and `all`
    widens to every held payout — so "why is this seller not paid" can be answered for the reasons the
    SELLER fixes without mixing them into the queue an operator is asked to clear.

    ⭐ The `summary` block is what makes an empty list readable (CLAUDE.md §2.44): a blind version of
    this endpoint returns an empty array and so does a genuinely empty queue, so the counts travel with
    the page. `held_total` non-zero beside `awaiting_manual_send: 0` says "payouts are held, none of
    them are yours".

    Args:
        hold_reason (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePayoutQueuePage]
    """

    kwargs = _get_kwargs(
        hold_reason=hold_reason,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    hold_reason: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | MarketplacePayoutQueuePage | None:
    """Payouts held for an operator to send by hand.

     ⚖️ The owner ruled on 2026-08-28 that driverless rails go live **staff-operated** — a person works
    this queue and sends the money. `payouts._send` holds those payouts under `awaiting_manual_send`,
    and the three alerts in `deploy/platform/observability/payout-queue-prometheusrule.yaml` page about
    exactly this population. Until W39-V there was no screen behind them: the CRITICAL alert's own text
    sent an operator to `#/marketplace-payouts`, which renders the payout-DESTINATION review queue —
    addresses, not money.

    Defaults to `awaiting_manual_send`. `hold_reason` narrows to any single named reason, and `all`
    widens to every held payout — so "why is this seller not paid" can be answered for the reasons the
    SELLER fixes without mixing them into the queue an operator is asked to clear.

    ⭐ The `summary` block is what makes an empty list readable (CLAUDE.md §2.44): a blind version of
    this endpoint returns an empty array and so does a genuinely empty queue, so the counts travel with
    the page. `held_total` non-zero beside `awaiting_manual_send: 0` says "payouts are held, none of
    them are yours".

    Args:
        hold_reason (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePayoutQueuePage
    """

    return (
        await asyncio_detailed(
            client=client,
            hold_reason=hold_reason,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
