from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.billing_rail_change import BillingRailChange
from ...models.billing_rail_request import BillingRailRequest
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    subscription_id: UUID,
    *,
    body: BillingRailRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/subscriptions/{subscription_id}/billing-rail".format(
            subscription_id=quote(str(subscription_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BillingRailChange | Error | None:
    if response.status_code == 200:
        response_200 = BillingRailChange.from_dict(response.json())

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
) -> Response[BillingRailChange | Error]:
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
    body: BillingRailRequest,
) -> Response[BillingRailChange | Error]:
    """Choose which clock charges this subscription.

     Move a subscription between the **engine** rail (we invoice and charge on the renewal date) and the
    **PayPal** rail (PayPal charges on its own schedule under an agreement the customer approved). ADR
    0029 records the boundary: PayPal owns only *when* the money is taken — the engine still owns what
    is owed, tax, entitlements, dunning and suspension.

    ⛔⛔ **Switching to PayPal returns an `approval_url` and grants nothing.** Until the buyer approves in
    PayPal's own interface and PayPal sends us a **signed** `BILLING.SUBSCRIPTION.ACTIVATED` webhook,
    the agreement cannot charge and the subscription's clock has not started. `active` is `false` for
    exactly that reason. The browser's return from the approval URL is an attacker-supplied claim and is
    never treated as approval.

    Switching **away** cancels the agreement at PayPal first and unbinds second. The reverse order would
    hand the subscription back to the engine's renewal sweep while PayPal was still entitled to charge
    it — a double charge for the window between the two calls. A 404 from PayPal on that cancel is
    success when a re-read shows the agreement cannot charge (never approved, cancelled, expired or
    gone); otherwise the subscription stays on PayPal and the answer is `422 PAYPAL_REFUSED`. A PayPal
    timeout or 5xx is `503` with `PAYPAL_REFUSED` (billing unchanged, safe to retry). No PayPal answer
    is ever a `500`.

    Requires `billing.payment.manage`. A plan renewing by crypto auto-renew keeps it unless the switch
    is accepted: it is stopped only after `rail=paypal` succeeds, never on a refusal. `422` carries a
    `code`: `ALREADY_ON_RAIL`, `PAYPAL_NOT_OFFERED` (the account's market row withholds PayPal renewals;
    refusal `refusal.billing.paypalNotOffered`, refused before PayPal is called), `NO_CATALOGUE_PRICE`,
    `PRICE_WOULD_CHANGE` (the subscription is on a price that differs from the published one, so
    switching would change what the customer pays — refused rather than done quietly), `NOT_SWITCHABLE`,
    `PAYPAL_REFUSED`, or `RENEWAL_UNPAID` (pay first: a renewal of this subscription is unpaid, so the
    switch onto PayPal is refused before PayPal is called; pay it on the billing page, then switch).

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BillingRailRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BillingRailChange | Error]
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
    body: BillingRailRequest,
) -> BillingRailChange | Error | None:
    """Choose which clock charges this subscription.

     Move a subscription between the **engine** rail (we invoice and charge on the renewal date) and the
    **PayPal** rail (PayPal charges on its own schedule under an agreement the customer approved). ADR
    0029 records the boundary: PayPal owns only *when* the money is taken — the engine still owns what
    is owed, tax, entitlements, dunning and suspension.

    ⛔⛔ **Switching to PayPal returns an `approval_url` and grants nothing.** Until the buyer approves in
    PayPal's own interface and PayPal sends us a **signed** `BILLING.SUBSCRIPTION.ACTIVATED` webhook,
    the agreement cannot charge and the subscription's clock has not started. `active` is `false` for
    exactly that reason. The browser's return from the approval URL is an attacker-supplied claim and is
    never treated as approval.

    Switching **away** cancels the agreement at PayPal first and unbinds second. The reverse order would
    hand the subscription back to the engine's renewal sweep while PayPal was still entitled to charge
    it — a double charge for the window between the two calls. A 404 from PayPal on that cancel is
    success when a re-read shows the agreement cannot charge (never approved, cancelled, expired or
    gone); otherwise the subscription stays on PayPal and the answer is `422 PAYPAL_REFUSED`. A PayPal
    timeout or 5xx is `503` with `PAYPAL_REFUSED` (billing unchanged, safe to retry). No PayPal answer
    is ever a `500`.

    Requires `billing.payment.manage`. A plan renewing by crypto auto-renew keeps it unless the switch
    is accepted: it is stopped only after `rail=paypal` succeeds, never on a refusal. `422` carries a
    `code`: `ALREADY_ON_RAIL`, `PAYPAL_NOT_OFFERED` (the account's market row withholds PayPal renewals;
    refusal `refusal.billing.paypalNotOffered`, refused before PayPal is called), `NO_CATALOGUE_PRICE`,
    `PRICE_WOULD_CHANGE` (the subscription is on a price that differs from the published one, so
    switching would change what the customer pays — refused rather than done quietly), `NOT_SWITCHABLE`,
    `PAYPAL_REFUSED`, or `RENEWAL_UNPAID` (pay first: a renewal of this subscription is unpaid, so the
    switch onto PayPal is refused before PayPal is called; pay it on the billing page, then switch).

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BillingRailRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BillingRailChange | Error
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
    body: BillingRailRequest,
) -> Response[BillingRailChange | Error]:
    """Choose which clock charges this subscription.

     Move a subscription between the **engine** rail (we invoice and charge on the renewal date) and the
    **PayPal** rail (PayPal charges on its own schedule under an agreement the customer approved). ADR
    0029 records the boundary: PayPal owns only *when* the money is taken — the engine still owns what
    is owed, tax, entitlements, dunning and suspension.

    ⛔⛔ **Switching to PayPal returns an `approval_url` and grants nothing.** Until the buyer approves in
    PayPal's own interface and PayPal sends us a **signed** `BILLING.SUBSCRIPTION.ACTIVATED` webhook,
    the agreement cannot charge and the subscription's clock has not started. `active` is `false` for
    exactly that reason. The browser's return from the approval URL is an attacker-supplied claim and is
    never treated as approval.

    Switching **away** cancels the agreement at PayPal first and unbinds second. The reverse order would
    hand the subscription back to the engine's renewal sweep while PayPal was still entitled to charge
    it — a double charge for the window between the two calls. A 404 from PayPal on that cancel is
    success when a re-read shows the agreement cannot charge (never approved, cancelled, expired or
    gone); otherwise the subscription stays on PayPal and the answer is `422 PAYPAL_REFUSED`. A PayPal
    timeout or 5xx is `503` with `PAYPAL_REFUSED` (billing unchanged, safe to retry). No PayPal answer
    is ever a `500`.

    Requires `billing.payment.manage`. A plan renewing by crypto auto-renew keeps it unless the switch
    is accepted: it is stopped only after `rail=paypal` succeeds, never on a refusal. `422` carries a
    `code`: `ALREADY_ON_RAIL`, `PAYPAL_NOT_OFFERED` (the account's market row withholds PayPal renewals;
    refusal `refusal.billing.paypalNotOffered`, refused before PayPal is called), `NO_CATALOGUE_PRICE`,
    `PRICE_WOULD_CHANGE` (the subscription is on a price that differs from the published one, so
    switching would change what the customer pays — refused rather than done quietly), `NOT_SWITCHABLE`,
    `PAYPAL_REFUSED`, or `RENEWAL_UNPAID` (pay first: a renewal of this subscription is unpaid, so the
    switch onto PayPal is refused before PayPal is called; pay it on the billing page, then switch).

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BillingRailRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BillingRailChange | Error]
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
    body: BillingRailRequest,
) -> BillingRailChange | Error | None:
    """Choose which clock charges this subscription.

     Move a subscription between the **engine** rail (we invoice and charge on the renewal date) and the
    **PayPal** rail (PayPal charges on its own schedule under an agreement the customer approved). ADR
    0029 records the boundary: PayPal owns only *when* the money is taken — the engine still owns what
    is owed, tax, entitlements, dunning and suspension.

    ⛔⛔ **Switching to PayPal returns an `approval_url` and grants nothing.** Until the buyer approves in
    PayPal's own interface and PayPal sends us a **signed** `BILLING.SUBSCRIPTION.ACTIVATED` webhook,
    the agreement cannot charge and the subscription's clock has not started. `active` is `false` for
    exactly that reason. The browser's return from the approval URL is an attacker-supplied claim and is
    never treated as approval.

    Switching **away** cancels the agreement at PayPal first and unbinds second. The reverse order would
    hand the subscription back to the engine's renewal sweep while PayPal was still entitled to charge
    it — a double charge for the window between the two calls. A 404 from PayPal on that cancel is
    success when a re-read shows the agreement cannot charge (never approved, cancelled, expired or
    gone); otherwise the subscription stays on PayPal and the answer is `422 PAYPAL_REFUSED`. A PayPal
    timeout or 5xx is `503` with `PAYPAL_REFUSED` (billing unchanged, safe to retry). No PayPal answer
    is ever a `500`.

    Requires `billing.payment.manage`. A plan renewing by crypto auto-renew keeps it unless the switch
    is accepted: it is stopped only after `rail=paypal` succeeds, never on a refusal. `422` carries a
    `code`: `ALREADY_ON_RAIL`, `PAYPAL_NOT_OFFERED` (the account's market row withholds PayPal renewals;
    refusal `refusal.billing.paypalNotOffered`, refused before PayPal is called), `NO_CATALOGUE_PRICE`,
    `PRICE_WOULD_CHANGE` (the subscription is on a price that differs from the published one, so
    switching would change what the customer pays — refused rather than done quietly), `NOT_SWITCHABLE`,
    `PAYPAL_REFUSED`, or `RENEWAL_UNPAID` (pay first: a renewal of this subscription is unpaid, so the
    switch onto PayPal is refused before PayPal is called; pay it on the billing page, then switch).

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BillingRailRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BillingRailChange | Error
    """

    return (
        await asyncio_detailed(
            subscription_id=subscription_id,
            client=client,
            body=body,
        )
    ).parsed
