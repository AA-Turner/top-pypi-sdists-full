from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.subscription import Subscription
from ...models.subscription_auto_renew_request import SubscriptionAutoRenewRequest
from ...types import Response


def _get_kwargs(
    subscription_id: UUID,
    *,
    body: SubscriptionAutoRenewRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/subscriptions/{subscription_id}/auto-renew".format(
            subscription_id=quote(str(subscription_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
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
    body: SubscriptionAutoRenewRequest,
) -> Response[Error | Subscription]:
    """Turn a subscription's renewal on or off.

     **The customer's auto-renew switch** (owner answer A022, ANS-022: *off means invoice me each
    period*). With `auto_renew` **false** the plan is KEPT: it is still invoiced ahead every period and
    the customer pays the invoice (account credit settles it first), but no stored card, PayPal
    agreement or crypto plan is charged. Any PayPal agreement and NOWPayments plan is cancelled at the
    provider FIRST; a refused PayPal cancel refuses the switch with nothing changed (`422`/`503`). The
    response then carries `auto_renew: true` and `renew_by_hand: true`. Ending the plan at its term is
    `POST /v1/subscriptions/{subscriptionId}/cancel`; ending it now is `POST
    /v1/subscriptions/{subscriptionId}/close`.

    With it **true** the plan renews automatically: at `current_period_end` an order is minted and the
    payment method is charged (`renew_by_hand` becomes `false`). It is also the undo for a Cancel plan,
    right up to the end of the paid period.

    For a compute server the machine follows on its own: the provider's own renewal flag is pinned to
    "hold" for the life of every machine and is never exposed, so an unrenewed contract keeps serving
    for 24 hours, is powered down, and is deleted six days after that. Zinn® issues each vendor renewal
    explicitly, after the money is captured. Find a server's subscription with `subscription_id` on `GET
    /v1/compute/servers/{serverId}/renewal`.

    The response is the subscription **as the database now holds it**, not an echo of the request.
    Requires `billing.payment.manage` — the authority to decide what this account is charged. It
    deliberately does **not** require `sites.view`: a subscription is not a site, and this endpoint
    governs every plan, including ones that own no site.

    `404` for a subscription in another tenant as well as for one that does not exist — a `403` would
    confirm that an id belongs to somebody. `422` when the subscription has already ended
    (`canceled`/`expired`): writing `true` to a row the sweep can never select again would tell the
    customer they were covered when nothing will charge or serve them.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SubscriptionAutoRenewRequest): The renewal switch. `auto_renew` is **required**
            rather than defaulted: a missing field on a control that decides whether somebody is
            charged again must be a 422, never an assumed "on".

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Subscription]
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
    body: SubscriptionAutoRenewRequest,
) -> Error | Subscription | None:
    """Turn a subscription's renewal on or off.

     **The customer's auto-renew switch** (owner answer A022, ANS-022: *off means invoice me each
    period*). With `auto_renew` **false** the plan is KEPT: it is still invoiced ahead every period and
    the customer pays the invoice (account credit settles it first), but no stored card, PayPal
    agreement or crypto plan is charged. Any PayPal agreement and NOWPayments plan is cancelled at the
    provider FIRST; a refused PayPal cancel refuses the switch with nothing changed (`422`/`503`). The
    response then carries `auto_renew: true` and `renew_by_hand: true`. Ending the plan at its term is
    `POST /v1/subscriptions/{subscriptionId}/cancel`; ending it now is `POST
    /v1/subscriptions/{subscriptionId}/close`.

    With it **true** the plan renews automatically: at `current_period_end` an order is minted and the
    payment method is charged (`renew_by_hand` becomes `false`). It is also the undo for a Cancel plan,
    right up to the end of the paid period.

    For a compute server the machine follows on its own: the provider's own renewal flag is pinned to
    "hold" for the life of every machine and is never exposed, so an unrenewed contract keeps serving
    for 24 hours, is powered down, and is deleted six days after that. Zinn® issues each vendor renewal
    explicitly, after the money is captured. Find a server's subscription with `subscription_id` on `GET
    /v1/compute/servers/{serverId}/renewal`.

    The response is the subscription **as the database now holds it**, not an echo of the request.
    Requires `billing.payment.manage` — the authority to decide what this account is charged. It
    deliberately does **not** require `sites.view`: a subscription is not a site, and this endpoint
    governs every plan, including ones that own no site.

    `404` for a subscription in another tenant as well as for one that does not exist — a `403` would
    confirm that an id belongs to somebody. `422` when the subscription has already ended
    (`canceled`/`expired`): writing `true` to a row the sweep can never select again would tell the
    customer they were covered when nothing will charge or serve them.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SubscriptionAutoRenewRequest): The renewal switch. `auto_renew` is **required**
            rather than defaulted: a missing field on a control that decides whether somebody is
            charged again must be a 422, never an assumed "on".

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Subscription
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
    body: SubscriptionAutoRenewRequest,
) -> Response[Error | Subscription]:
    """Turn a subscription's renewal on or off.

     **The customer's auto-renew switch** (owner answer A022, ANS-022: *off means invoice me each
    period*). With `auto_renew` **false** the plan is KEPT: it is still invoiced ahead every period and
    the customer pays the invoice (account credit settles it first), but no stored card, PayPal
    agreement or crypto plan is charged. Any PayPal agreement and NOWPayments plan is cancelled at the
    provider FIRST; a refused PayPal cancel refuses the switch with nothing changed (`422`/`503`). The
    response then carries `auto_renew: true` and `renew_by_hand: true`. Ending the plan at its term is
    `POST /v1/subscriptions/{subscriptionId}/cancel`; ending it now is `POST
    /v1/subscriptions/{subscriptionId}/close`.

    With it **true** the plan renews automatically: at `current_period_end` an order is minted and the
    payment method is charged (`renew_by_hand` becomes `false`). It is also the undo for a Cancel plan,
    right up to the end of the paid period.

    For a compute server the machine follows on its own: the provider's own renewal flag is pinned to
    "hold" for the life of every machine and is never exposed, so an unrenewed contract keeps serving
    for 24 hours, is powered down, and is deleted six days after that. Zinn® issues each vendor renewal
    explicitly, after the money is captured. Find a server's subscription with `subscription_id` on `GET
    /v1/compute/servers/{serverId}/renewal`.

    The response is the subscription **as the database now holds it**, not an echo of the request.
    Requires `billing.payment.manage` — the authority to decide what this account is charged. It
    deliberately does **not** require `sites.view`: a subscription is not a site, and this endpoint
    governs every plan, including ones that own no site.

    `404` for a subscription in another tenant as well as for one that does not exist — a `403` would
    confirm that an id belongs to somebody. `422` when the subscription has already ended
    (`canceled`/`expired`): writing `true` to a row the sweep can never select again would tell the
    customer they were covered when nothing will charge or serve them.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SubscriptionAutoRenewRequest): The renewal switch. `auto_renew` is **required**
            rather than defaulted: a missing field on a control that decides whether somebody is
            charged again must be a 422, never an assumed "on".

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Subscription]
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
    body: SubscriptionAutoRenewRequest,
) -> Error | Subscription | None:
    """Turn a subscription's renewal on or off.

     **The customer's auto-renew switch** (owner answer A022, ANS-022: *off means invoice me each
    period*). With `auto_renew` **false** the plan is KEPT: it is still invoiced ahead every period and
    the customer pays the invoice (account credit settles it first), but no stored card, PayPal
    agreement or crypto plan is charged. Any PayPal agreement and NOWPayments plan is cancelled at the
    provider FIRST; a refused PayPal cancel refuses the switch with nothing changed (`422`/`503`). The
    response then carries `auto_renew: true` and `renew_by_hand: true`. Ending the plan at its term is
    `POST /v1/subscriptions/{subscriptionId}/cancel`; ending it now is `POST
    /v1/subscriptions/{subscriptionId}/close`.

    With it **true** the plan renews automatically: at `current_period_end` an order is minted and the
    payment method is charged (`renew_by_hand` becomes `false`). It is also the undo for a Cancel plan,
    right up to the end of the paid period.

    For a compute server the machine follows on its own: the provider's own renewal flag is pinned to
    "hold" for the life of every machine and is never exposed, so an unrenewed contract keeps serving
    for 24 hours, is powered down, and is deleted six days after that. Zinn® issues each vendor renewal
    explicitly, after the money is captured. Find a server's subscription with `subscription_id` on `GET
    /v1/compute/servers/{serverId}/renewal`.

    The response is the subscription **as the database now holds it**, not an echo of the request.
    Requires `billing.payment.manage` — the authority to decide what this account is charged. It
    deliberately does **not** require `sites.view`: a subscription is not a site, and this endpoint
    governs every plan, including ones that own no site.

    `404` for a subscription in another tenant as well as for one that does not exist — a `403` would
    confirm that an id belongs to somebody. `422` when the subscription has already ended
    (`canceled`/`expired`): writing `true` to a row the sweep can never select again would tell the
    customer they were covered when nothing will charge or serve them.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SubscriptionAutoRenewRequest): The renewal switch. `auto_renew` is **required**
            rather than defaulted: a missing field on a control that decides whether somebody is
            charged again must be a 422, never an assumed "on".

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
            body=body,
        )
    ).parsed
