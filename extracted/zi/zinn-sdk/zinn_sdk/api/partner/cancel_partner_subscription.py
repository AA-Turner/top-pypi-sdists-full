from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_subscription import PartnerSubscription
from ...models.partner_subscription_cancel import PartnerSubscriptionCancel
from ...types import UNSET, Response, Unset


def _get_kwargs(
    external_id: str,
    subscription_id: UUID,
    *,
    body: PartnerSubscriptionCancel | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/customers/{external_id}/subscriptions/{subscription_id}/cancel".format(
            external_id=quote(str(external_id), safe=""),
            subscription_id=quote(str(subscription_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerSubscription | None:
    if response.status_code == 200:
        response_200 = PartnerSubscription.from_dict(response.json())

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
) -> Response[Error | PartnerSubscription]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    external_id: str,
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSubscriptionCancel | Unset = UNSET,
) -> Response[Error | PartnerSubscription]:
    """Cancel a linked customer's subscription at the end of its paid period.

     Turns renewal **off** for a subscription you sold the customer. It is exactly the customer's own
    renewal switch in our dashboard (`setSubscriptionAutoRenew` with `auto_renew: false`): the plan
    **stays active until `current_period_end`**, keeps every entitlement until then, and then ends on
    its own. Nothing is torn down by this call. Requires `partner.domains`.

    **It never moves money.** No refund is issued. A body carrying `refund: true` is refused with
    `refund_not_offered` and **nothing is changed** — ask us about a refund separately.

    **It is idempotent.** Cancelling a subscription whose renewal is already off is a `200` carrying the
    current state, not a refusal, so a retry after a timeout is safe.

    **Refusals are machine-readable** under `error.details[].code` — `error.code` is the HTTP class and
    is not what you branch on. The set is published live as `subscriptions.cancel_refusal_codes` on
    `getPartnerCapabilities`:
    - `not_yours` — the subscription is in your linked customer's org, but it was not bought
      through you (the customer bought it themselves, or through another partner). The
      customer can stop it from their own dashboard.
    - `already_ended` — the subscription is `canceled` or `expired`; there is nothing to
      cancel.
    - `renews_on_paypal` — the customer moved this subscription onto a PayPal agreement, and
      PayPal, not us, takes the next payment. Turning our flag off would not stop PayPal
      charging, so we refuse rather than answer `200`. The customer cancels the agreement in
      PayPal first; the subscription then stays active on invoice billing (renewal off never
      means cancel), and a second call here cancels it.
    - `refund_not_offered` — you asked for a refund. Nothing was changed. - `not_applied` — the
    cancellation could not be recorded and nothing was changed. Safe
      to retry.


    A customer, subscription or link that does not exist, is not active, or is out of your reach is a
    `404` carrying `details[].code = unknown_reference`. The cases are deliberately indistinguishable:
    telling them apart would report on other tenants' data.

    Args:
        external_id (str):
        subscription_id (UUID):
        body (PartnerSubscriptionCancel | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerSubscription]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        subscription_id=subscription_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    external_id: str,
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSubscriptionCancel | Unset = UNSET,
) -> Error | PartnerSubscription | None:
    """Cancel a linked customer's subscription at the end of its paid period.

     Turns renewal **off** for a subscription you sold the customer. It is exactly the customer's own
    renewal switch in our dashboard (`setSubscriptionAutoRenew` with `auto_renew: false`): the plan
    **stays active until `current_period_end`**, keeps every entitlement until then, and then ends on
    its own. Nothing is torn down by this call. Requires `partner.domains`.

    **It never moves money.** No refund is issued. A body carrying `refund: true` is refused with
    `refund_not_offered` and **nothing is changed** — ask us about a refund separately.

    **It is idempotent.** Cancelling a subscription whose renewal is already off is a `200` carrying the
    current state, not a refusal, so a retry after a timeout is safe.

    **Refusals are machine-readable** under `error.details[].code` — `error.code` is the HTTP class and
    is not what you branch on. The set is published live as `subscriptions.cancel_refusal_codes` on
    `getPartnerCapabilities`:
    - `not_yours` — the subscription is in your linked customer's org, but it was not bought
      through you (the customer bought it themselves, or through another partner). The
      customer can stop it from their own dashboard.
    - `already_ended` — the subscription is `canceled` or `expired`; there is nothing to
      cancel.
    - `renews_on_paypal` — the customer moved this subscription onto a PayPal agreement, and
      PayPal, not us, takes the next payment. Turning our flag off would not stop PayPal
      charging, so we refuse rather than answer `200`. The customer cancels the agreement in
      PayPal first; the subscription then stays active on invoice billing (renewal off never
      means cancel), and a second call here cancels it.
    - `refund_not_offered` — you asked for a refund. Nothing was changed. - `not_applied` — the
    cancellation could not be recorded and nothing was changed. Safe
      to retry.


    A customer, subscription or link that does not exist, is not active, or is out of your reach is a
    `404` carrying `details[].code = unknown_reference`. The cases are deliberately indistinguishable:
    telling them apart would report on other tenants' data.

    Args:
        external_id (str):
        subscription_id (UUID):
        body (PartnerSubscriptionCancel | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerSubscription
    """

    return sync_detailed(
        external_id=external_id,
        subscription_id=subscription_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    external_id: str,
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSubscriptionCancel | Unset = UNSET,
) -> Response[Error | PartnerSubscription]:
    """Cancel a linked customer's subscription at the end of its paid period.

     Turns renewal **off** for a subscription you sold the customer. It is exactly the customer's own
    renewal switch in our dashboard (`setSubscriptionAutoRenew` with `auto_renew: false`): the plan
    **stays active until `current_period_end`**, keeps every entitlement until then, and then ends on
    its own. Nothing is torn down by this call. Requires `partner.domains`.

    **It never moves money.** No refund is issued. A body carrying `refund: true` is refused with
    `refund_not_offered` and **nothing is changed** — ask us about a refund separately.

    **It is idempotent.** Cancelling a subscription whose renewal is already off is a `200` carrying the
    current state, not a refusal, so a retry after a timeout is safe.

    **Refusals are machine-readable** under `error.details[].code` — `error.code` is the HTTP class and
    is not what you branch on. The set is published live as `subscriptions.cancel_refusal_codes` on
    `getPartnerCapabilities`:
    - `not_yours` — the subscription is in your linked customer's org, but it was not bought
      through you (the customer bought it themselves, or through another partner). The
      customer can stop it from their own dashboard.
    - `already_ended` — the subscription is `canceled` or `expired`; there is nothing to
      cancel.
    - `renews_on_paypal` — the customer moved this subscription onto a PayPal agreement, and
      PayPal, not us, takes the next payment. Turning our flag off would not stop PayPal
      charging, so we refuse rather than answer `200`. The customer cancels the agreement in
      PayPal first; the subscription then stays active on invoice billing (renewal off never
      means cancel), and a second call here cancels it.
    - `refund_not_offered` — you asked for a refund. Nothing was changed. - `not_applied` — the
    cancellation could not be recorded and nothing was changed. Safe
      to retry.


    A customer, subscription or link that does not exist, is not active, or is out of your reach is a
    `404` carrying `details[].code = unknown_reference`. The cases are deliberately indistinguishable:
    telling them apart would report on other tenants' data.

    Args:
        external_id (str):
        subscription_id (UUID):
        body (PartnerSubscriptionCancel | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerSubscription]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        subscription_id=subscription_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    external_id: str,
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSubscriptionCancel | Unset = UNSET,
) -> Error | PartnerSubscription | None:
    """Cancel a linked customer's subscription at the end of its paid period.

     Turns renewal **off** for a subscription you sold the customer. It is exactly the customer's own
    renewal switch in our dashboard (`setSubscriptionAutoRenew` with `auto_renew: false`): the plan
    **stays active until `current_period_end`**, keeps every entitlement until then, and then ends on
    its own. Nothing is torn down by this call. Requires `partner.domains`.

    **It never moves money.** No refund is issued. A body carrying `refund: true` is refused with
    `refund_not_offered` and **nothing is changed** — ask us about a refund separately.

    **It is idempotent.** Cancelling a subscription whose renewal is already off is a `200` carrying the
    current state, not a refusal, so a retry after a timeout is safe.

    **Refusals are machine-readable** under `error.details[].code` — `error.code` is the HTTP class and
    is not what you branch on. The set is published live as `subscriptions.cancel_refusal_codes` on
    `getPartnerCapabilities`:
    - `not_yours` — the subscription is in your linked customer's org, but it was not bought
      through you (the customer bought it themselves, or through another partner). The
      customer can stop it from their own dashboard.
    - `already_ended` — the subscription is `canceled` or `expired`; there is nothing to
      cancel.
    - `renews_on_paypal` — the customer moved this subscription onto a PayPal agreement, and
      PayPal, not us, takes the next payment. Turning our flag off would not stop PayPal
      charging, so we refuse rather than answer `200`. The customer cancels the agreement in
      PayPal first; the subscription then stays active on invoice billing (renewal off never
      means cancel), and a second call here cancels it.
    - `refund_not_offered` — you asked for a refund. Nothing was changed. - `not_applied` — the
    cancellation could not be recorded and nothing was changed. Safe
      to retry.


    A customer, subscription or link that does not exist, is not active, or is out of your reach is a
    `404` carrying `details[].code = unknown_reference`. The cases are deliberately indistinguishable:
    telling them apart would report on other tenants' data.

    Args:
        external_id (str):
        subscription_id (UUID):
        body (PartnerSubscriptionCancel | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerSubscription
    """

    return (
        await asyncio_detailed(
            external_id=external_id,
            subscription_id=subscription_id,
            client=client,
            body=body,
        )
    ).parsed
