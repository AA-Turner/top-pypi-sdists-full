from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.subscription_term_switch_offer import SubscriptionTermSwitchOffer
from ...types import Response


def _get_kwargs(
    subscription_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/subscriptions/{subscription_id}/term".format(
            subscription_id=quote(str(subscription_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SubscriptionTermSwitchOffer | None:
    if response.status_code == 200:
        response_200 = SubscriptionTermSwitchOffer.from_dict(response.json())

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
) -> Response[Error | SubscriptionTermSwitchOffer]:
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
) -> Response[Error | SubscriptionTermSwitchOffer]:
    """Whether this subscription can switch to yearly billing now, and its price.

     The quote behind every "Pay yearly and save" prompt. **Takes no money and writes no row.**
    `available` is `false` with ONE `reason` code when the switch is not sold: `not_monthly` (already
    annual; a yearly plan is never moved back to monthly mid-term; it moves to monthly at the end of its
    paid year through `/v1/subscriptions/{subscriptionId}/term/schedule`), `free` (comped, free or $0),
    `no_price` (the plan is not sold annually in the subscription's currency), `subscription_not_live`,
    `renewal_unpaid` (pay the renewal first) or `billing_rail` (billed through a PayPal agreement and
    PayPal cannot be reached to end it). A PayPal-billed plan is otherwise switched like a card one,
    with `paypal_rejoin` true: see the POST.

    When available, `quote.total_minor` is what the switch takes today: the annual price less the unused
    part of the current paid window (rounded in the customer's favour), plus tax. `saving_minor` is
    twelve of the customer's own monthly price less the annual price, never negative. `new_period_end`
    is a year from now. Integer minor units.

    Requires `billing.view`. `404` for a subscription in another tenant as well as for one that does not
    exist.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SubscriptionTermSwitchOffer]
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
) -> Error | SubscriptionTermSwitchOffer | None:
    """Whether this subscription can switch to yearly billing now, and its price.

     The quote behind every "Pay yearly and save" prompt. **Takes no money and writes no row.**
    `available` is `false` with ONE `reason` code when the switch is not sold: `not_monthly` (already
    annual; a yearly plan is never moved back to monthly mid-term; it moves to monthly at the end of its
    paid year through `/v1/subscriptions/{subscriptionId}/term/schedule`), `free` (comped, free or $0),
    `no_price` (the plan is not sold annually in the subscription's currency), `subscription_not_live`,
    `renewal_unpaid` (pay the renewal first) or `billing_rail` (billed through a PayPal agreement and
    PayPal cannot be reached to end it). A PayPal-billed plan is otherwise switched like a card one,
    with `paypal_rejoin` true: see the POST.

    When available, `quote.total_minor` is what the switch takes today: the annual price less the unused
    part of the current paid window (rounded in the customer's favour), plus tax. `saving_minor` is
    twelve of the customer's own monthly price less the annual price, never negative. `new_period_end`
    is a year from now. Integer minor units.

    Requires `billing.view`. `404` for a subscription in another tenant as well as for one that does not
    exist.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SubscriptionTermSwitchOffer
    """

    return sync_detailed(
        subscription_id=subscription_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SubscriptionTermSwitchOffer]:
    """Whether this subscription can switch to yearly billing now, and its price.

     The quote behind every "Pay yearly and save" prompt. **Takes no money and writes no row.**
    `available` is `false` with ONE `reason` code when the switch is not sold: `not_monthly` (already
    annual; a yearly plan is never moved back to monthly mid-term; it moves to monthly at the end of its
    paid year through `/v1/subscriptions/{subscriptionId}/term/schedule`), `free` (comped, free or $0),
    `no_price` (the plan is not sold annually in the subscription's currency), `subscription_not_live`,
    `renewal_unpaid` (pay the renewal first) or `billing_rail` (billed through a PayPal agreement and
    PayPal cannot be reached to end it). A PayPal-billed plan is otherwise switched like a card one,
    with `paypal_rejoin` true: see the POST.

    When available, `quote.total_minor` is what the switch takes today: the annual price less the unused
    part of the current paid window (rounded in the customer's favour), plus tax. `saving_minor` is
    twelve of the customer's own monthly price less the annual price, never negative. `new_period_end`
    is a year from now. Integer minor units.

    Requires `billing.view`. `404` for a subscription in another tenant as well as for one that does not
    exist.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SubscriptionTermSwitchOffer]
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
) -> Error | SubscriptionTermSwitchOffer | None:
    """Whether this subscription can switch to yearly billing now, and its price.

     The quote behind every "Pay yearly and save" prompt. **Takes no money and writes no row.**
    `available` is `false` with ONE `reason` code when the switch is not sold: `not_monthly` (already
    annual; a yearly plan is never moved back to monthly mid-term; it moves to monthly at the end of its
    paid year through `/v1/subscriptions/{subscriptionId}/term/schedule`), `free` (comped, free or $0),
    `no_price` (the plan is not sold annually in the subscription's currency), `subscription_not_live`,
    `renewal_unpaid` (pay the renewal first) or `billing_rail` (billed through a PayPal agreement and
    PayPal cannot be reached to end it). A PayPal-billed plan is otherwise switched like a card one,
    with `paypal_rejoin` true: see the POST.

    When available, `quote.total_minor` is what the switch takes today: the annual price less the unused
    part of the current paid window (rounded in the customer's favour), plus tax. `saving_minor` is
    twelve of the customer's own monthly price less the annual price, never negative. `new_period_end`
    is a year from now. Integer minor units.

    Requires `billing.view`. `404` for a subscription in another tenant as well as for one that does not
    exist.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SubscriptionTermSwitchOffer
    """

    return (
        await asyncio_detailed(
            subscription_id=subscription_id,
            client=client,
        )
    ).parsed
