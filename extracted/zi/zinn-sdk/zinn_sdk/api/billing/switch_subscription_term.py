from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.subscription_plan_change_result import SubscriptionPlanChangeResult
from ...models.switch_subscription_term_request import SwitchSubscriptionTermRequest
from ...types import Response


def _get_kwargs(
    subscription_id: UUID,
    *,
    body: SwitchSubscriptionTermRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/subscriptions/{subscription_id}/term".format(
            subscription_id=quote(str(subscription_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SubscriptionPlanChangeResult | None:
    if response.status_code == 200:
        response_200 = SubscriptionPlanChangeResult.from_dict(response.json())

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
) -> Response[Error | SubscriptionPlanChangeResult]:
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
    body: SwitchSubscriptionTermRequest,
) -> Response[Error | SubscriptionPlanChangeResult]:
    """Switch a live monthly subscription to annual billing now.

     Moves the subscription onto the SAME plan billed annually, starting now and running a year. The
    charge is the annual price less the unused part of the current paid window, plus tax, taken exactly
    as a plan change takes it: account credit first, then a stored method. With nothing stored that can
    pay, the answer is `422` `PAYMENT_METHOD_REQUIRED` carrying the payment step for the order; pay that
    order (`POST /v1/orders/{orderId}/pay`) and repeat this request, which replays the same order and
    takes nothing further. Renewal settings (automatic or invoice me, the stored method) are kept.

    A PayPal-billed subscription (`paypal_rejoin` on the `GET`) switches too: after the charge its
    PayPal agreement is cancelled, the plan moves to yearly, and a new yearly agreement is opened from
    the new period end. The result's `paypal_approval_url` is where the customer approves it (the
    dashboard sends them there in the same tab); abandoned, the yearly plan renews by invoice, never
    billed twice. PayPal refusing the cancel applies nothing (`refusal.planChange.paypalNotStopped`).

    Send `expected_total_minor` (the figure the customer was shown): a quote that moved since is refused
    with nothing charged. Requires `billing.payment.manage`. `422` with nothing charged for every
    refusal `GET` names, plus `refusal.termSwitch.notSwitchable`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SwitchSubscriptionTermRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SubscriptionPlanChangeResult]
    """

    kwargs = _get_kwargs(
        subscription_id=subscription_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SwitchSubscriptionTermRequest,
) -> Error | SubscriptionPlanChangeResult | None:
    """Switch a live monthly subscription to annual billing now.

     Moves the subscription onto the SAME plan billed annually, starting now and running a year. The
    charge is the annual price less the unused part of the current paid window, plus tax, taken exactly
    as a plan change takes it: account credit first, then a stored method. With nothing stored that can
    pay, the answer is `422` `PAYMENT_METHOD_REQUIRED` carrying the payment step for the order; pay that
    order (`POST /v1/orders/{orderId}/pay`) and repeat this request, which replays the same order and
    takes nothing further. Renewal settings (automatic or invoice me, the stored method) are kept.

    A PayPal-billed subscription (`paypal_rejoin` on the `GET`) switches too: after the charge its
    PayPal agreement is cancelled, the plan moves to yearly, and a new yearly agreement is opened from
    the new period end. The result's `paypal_approval_url` is where the customer approves it (the
    dashboard sends them there in the same tab); abandoned, the yearly plan renews by invoice, never
    billed twice. PayPal refusing the cancel applies nothing (`refusal.planChange.paypalNotStopped`).

    Send `expected_total_minor` (the figure the customer was shown): a quote that moved since is refused
    with nothing charged. Requires `billing.payment.manage`. `422` with nothing charged for every
    refusal `GET` names, plus `refusal.termSwitch.notSwitchable`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SwitchSubscriptionTermRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SubscriptionPlanChangeResult
    """

    return sync_detailed(
        subscription_id=subscription_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SwitchSubscriptionTermRequest,
) -> Response[Error | SubscriptionPlanChangeResult]:
    """Switch a live monthly subscription to annual billing now.

     Moves the subscription onto the SAME plan billed annually, starting now and running a year. The
    charge is the annual price less the unused part of the current paid window, plus tax, taken exactly
    as a plan change takes it: account credit first, then a stored method. With nothing stored that can
    pay, the answer is `422` `PAYMENT_METHOD_REQUIRED` carrying the payment step for the order; pay that
    order (`POST /v1/orders/{orderId}/pay`) and repeat this request, which replays the same order and
    takes nothing further. Renewal settings (automatic or invoice me, the stored method) are kept.

    A PayPal-billed subscription (`paypal_rejoin` on the `GET`) switches too: after the charge its
    PayPal agreement is cancelled, the plan moves to yearly, and a new yearly agreement is opened from
    the new period end. The result's `paypal_approval_url` is where the customer approves it (the
    dashboard sends them there in the same tab); abandoned, the yearly plan renews by invoice, never
    billed twice. PayPal refusing the cancel applies nothing (`refusal.planChange.paypalNotStopped`).

    Send `expected_total_minor` (the figure the customer was shown): a quote that moved since is refused
    with nothing charged. Requires `billing.payment.manage`. `422` with nothing charged for every
    refusal `GET` names, plus `refusal.termSwitch.notSwitchable`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SwitchSubscriptionTermRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SubscriptionPlanChangeResult]
    """

    kwargs = _get_kwargs(
        subscription_id=subscription_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SwitchSubscriptionTermRequest,
) -> Error | SubscriptionPlanChangeResult | None:
    """Switch a live monthly subscription to annual billing now.

     Moves the subscription onto the SAME plan billed annually, starting now and running a year. The
    charge is the annual price less the unused part of the current paid window, plus tax, taken exactly
    as a plan change takes it: account credit first, then a stored method. With nothing stored that can
    pay, the answer is `422` `PAYMENT_METHOD_REQUIRED` carrying the payment step for the order; pay that
    order (`POST /v1/orders/{orderId}/pay`) and repeat this request, which replays the same order and
    takes nothing further. Renewal settings (automatic or invoice me, the stored method) are kept.

    A PayPal-billed subscription (`paypal_rejoin` on the `GET`) switches too: after the charge its
    PayPal agreement is cancelled, the plan moves to yearly, and a new yearly agreement is opened from
    the new period end. The result's `paypal_approval_url` is where the customer approves it (the
    dashboard sends them there in the same tab); abandoned, the yearly plan renews by invoice, never
    billed twice. PayPal refusing the cancel applies nothing (`refusal.planChange.paypalNotStopped`).

    Send `expected_total_minor` (the figure the customer was shown): a quote that moved since is refused
    with nothing charged. Requires `billing.payment.manage`. `422` with nothing charged for every
    refusal `GET` names, plus `refusal.termSwitch.notSwitchable`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SwitchSubscriptionTermRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SubscriptionPlanChangeResult
    """

    return (
        await asyncio_detailed(
            subscription_id=subscription_id,
            client=client,
            body=body,
        )
    ).parsed
