from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.change_site_plan_request import ChangeSitePlanRequest
from ...models.error import Error
from ...models.subscription_plan_change_result import SubscriptionPlanChangeResult
from ...types import Response


def _get_kwargs(
    subscription_id: UUID,
    *,
    body: ChangeSitePlanRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/subscriptions/{subscription_id}/plan".format(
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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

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
    body: ChangeSitePlanRequest,
) -> Response[Error | SubscriptionPlanChangeResult]:
    """Move a subscription onto a bigger or smaller plan.

     Charges the prorated difference for the remainder of the current period, moves every site the
    subscription entitles, and supersedes the subscription onto the new plan version — keeping the
    existing period window, so the customer's renewal date does not move and they are not handed a free
    extra period.

    ⛔ **A plan change SUPERSEDES rather than mutates**, because a subscription pins the exact version it
    was sold so that a later catalogue edit cannot rewrite what a live subscriber pays.
    `subscription_id` in the response is therefore a **new** id and a client holding the old one must
    replace it.

    ⭐⭐ **`slots_before` and `slots_after` are read back from the subscription rows**, not derived from
    the plan that was asked for. A plan change that answers `200` and silently does not take effect is
    the worst outcome on this path, and a status code cannot tell that apart from one that worked.

    **Mid-period money.** A larger plan is charged the difference **now** — the customer asked for more
    room today, and applying it at the next renewal is the buy-flow dead end in another costume. A
    smaller plan returns the unused difference as **account credit**, not a card refund: it is instant,
    it cannot be unavailable, it is idempotent, and it is spendable on their next order. ⛔ Account
    credit carries no VAT credit note; a proration credit spans the current period's invoice rather than
    reversing it.

    ⛔ **`expected_total_minor` is a money guard, not a convenience.** It is the figure the customer was
    actually shown, and the change is refused `422` when the freshly-computed quote differs. Every other
    refusal is `422` as well, with nothing charged and nothing changed: a plan on another product line,
    the plan they are already on, a plan that has been re-priced since the page loaded, account usage
    above what a smaller plan allows, a card decline.

    ⛔ **The downgrade guard is account-wide and there is no override.** The same `check_downgrade` the
    site endpoint and the staff tariff endpoint call: sites, mailboxes, mailbox storage and disk across
    the org's subtree. Staff have an audited override because they sometimes genuinely need to move an
    over-limit account; a customer overriding their own quota check is not an override, it is no check.

    **Repeating an identical request is the recovery and it is safe.** Every step is idempotent on a key
    anchored to the subscription being left, so an attempt that died part-way is finished rather than
    duplicated: one order, one charge, one credit, one supersede.

    `404` for a subscription in another tenant as well as for one that does not exist. `503` when the
    driver behind an entitled site cannot move a package between types at all — our gap, not theirs.
    Requires `billing.payment.manage` — it charges a card, so the key that gates paying is the key that
    gates committing to a payment.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ChangeSitePlanRequest): The plan to move to, and the figure the customer was shown.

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
    body: ChangeSitePlanRequest,
) -> Error | SubscriptionPlanChangeResult | None:
    """Move a subscription onto a bigger or smaller plan.

     Charges the prorated difference for the remainder of the current period, moves every site the
    subscription entitles, and supersedes the subscription onto the new plan version — keeping the
    existing period window, so the customer's renewal date does not move and they are not handed a free
    extra period.

    ⛔ **A plan change SUPERSEDES rather than mutates**, because a subscription pins the exact version it
    was sold so that a later catalogue edit cannot rewrite what a live subscriber pays.
    `subscription_id` in the response is therefore a **new** id and a client holding the old one must
    replace it.

    ⭐⭐ **`slots_before` and `slots_after` are read back from the subscription rows**, not derived from
    the plan that was asked for. A plan change that answers `200` and silently does not take effect is
    the worst outcome on this path, and a status code cannot tell that apart from one that worked.

    **Mid-period money.** A larger plan is charged the difference **now** — the customer asked for more
    room today, and applying it at the next renewal is the buy-flow dead end in another costume. A
    smaller plan returns the unused difference as **account credit**, not a card refund: it is instant,
    it cannot be unavailable, it is idempotent, and it is spendable on their next order. ⛔ Account
    credit carries no VAT credit note; a proration credit spans the current period's invoice rather than
    reversing it.

    ⛔ **`expected_total_minor` is a money guard, not a convenience.** It is the figure the customer was
    actually shown, and the change is refused `422` when the freshly-computed quote differs. Every other
    refusal is `422` as well, with nothing charged and nothing changed: a plan on another product line,
    the plan they are already on, a plan that has been re-priced since the page loaded, account usage
    above what a smaller plan allows, a card decline.

    ⛔ **The downgrade guard is account-wide and there is no override.** The same `check_downgrade` the
    site endpoint and the staff tariff endpoint call: sites, mailboxes, mailbox storage and disk across
    the org's subtree. Staff have an audited override because they sometimes genuinely need to move an
    over-limit account; a customer overriding their own quota check is not an override, it is no check.

    **Repeating an identical request is the recovery and it is safe.** Every step is idempotent on a key
    anchored to the subscription being left, so an attempt that died part-way is finished rather than
    duplicated: one order, one charge, one credit, one supersede.

    `404` for a subscription in another tenant as well as for one that does not exist. `503` when the
    driver behind an entitled site cannot move a package between types at all — our gap, not theirs.
    Requires `billing.payment.manage` — it charges a card, so the key that gates paying is the key that
    gates committing to a payment.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ChangeSitePlanRequest): The plan to move to, and the figure the customer was shown.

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
    body: ChangeSitePlanRequest,
) -> Response[Error | SubscriptionPlanChangeResult]:
    """Move a subscription onto a bigger or smaller plan.

     Charges the prorated difference for the remainder of the current period, moves every site the
    subscription entitles, and supersedes the subscription onto the new plan version — keeping the
    existing period window, so the customer's renewal date does not move and they are not handed a free
    extra period.

    ⛔ **A plan change SUPERSEDES rather than mutates**, because a subscription pins the exact version it
    was sold so that a later catalogue edit cannot rewrite what a live subscriber pays.
    `subscription_id` in the response is therefore a **new** id and a client holding the old one must
    replace it.

    ⭐⭐ **`slots_before` and `slots_after` are read back from the subscription rows**, not derived from
    the plan that was asked for. A plan change that answers `200` and silently does not take effect is
    the worst outcome on this path, and a status code cannot tell that apart from one that worked.

    **Mid-period money.** A larger plan is charged the difference **now** — the customer asked for more
    room today, and applying it at the next renewal is the buy-flow dead end in another costume. A
    smaller plan returns the unused difference as **account credit**, not a card refund: it is instant,
    it cannot be unavailable, it is idempotent, and it is spendable on their next order. ⛔ Account
    credit carries no VAT credit note; a proration credit spans the current period's invoice rather than
    reversing it.

    ⛔ **`expected_total_minor` is a money guard, not a convenience.** It is the figure the customer was
    actually shown, and the change is refused `422` when the freshly-computed quote differs. Every other
    refusal is `422` as well, with nothing charged and nothing changed: a plan on another product line,
    the plan they are already on, a plan that has been re-priced since the page loaded, account usage
    above what a smaller plan allows, a card decline.

    ⛔ **The downgrade guard is account-wide and there is no override.** The same `check_downgrade` the
    site endpoint and the staff tariff endpoint call: sites, mailboxes, mailbox storage and disk across
    the org's subtree. Staff have an audited override because they sometimes genuinely need to move an
    over-limit account; a customer overriding their own quota check is not an override, it is no check.

    **Repeating an identical request is the recovery and it is safe.** Every step is idempotent on a key
    anchored to the subscription being left, so an attempt that died part-way is finished rather than
    duplicated: one order, one charge, one credit, one supersede.

    `404` for a subscription in another tenant as well as for one that does not exist. `503` when the
    driver behind an entitled site cannot move a package between types at all — our gap, not theirs.
    Requires `billing.payment.manage` — it charges a card, so the key that gates paying is the key that
    gates committing to a payment.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ChangeSitePlanRequest): The plan to move to, and the figure the customer was shown.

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
    body: ChangeSitePlanRequest,
) -> Error | SubscriptionPlanChangeResult | None:
    """Move a subscription onto a bigger or smaller plan.

     Charges the prorated difference for the remainder of the current period, moves every site the
    subscription entitles, and supersedes the subscription onto the new plan version — keeping the
    existing period window, so the customer's renewal date does not move and they are not handed a free
    extra period.

    ⛔ **A plan change SUPERSEDES rather than mutates**, because a subscription pins the exact version it
    was sold so that a later catalogue edit cannot rewrite what a live subscriber pays.
    `subscription_id` in the response is therefore a **new** id and a client holding the old one must
    replace it.

    ⭐⭐ **`slots_before` and `slots_after` are read back from the subscription rows**, not derived from
    the plan that was asked for. A plan change that answers `200` and silently does not take effect is
    the worst outcome on this path, and a status code cannot tell that apart from one that worked.

    **Mid-period money.** A larger plan is charged the difference **now** — the customer asked for more
    room today, and applying it at the next renewal is the buy-flow dead end in another costume. A
    smaller plan returns the unused difference as **account credit**, not a card refund: it is instant,
    it cannot be unavailable, it is idempotent, and it is spendable on their next order. ⛔ Account
    credit carries no VAT credit note; a proration credit spans the current period's invoice rather than
    reversing it.

    ⛔ **`expected_total_minor` is a money guard, not a convenience.** It is the figure the customer was
    actually shown, and the change is refused `422` when the freshly-computed quote differs. Every other
    refusal is `422` as well, with nothing charged and nothing changed: a plan on another product line,
    the plan they are already on, a plan that has been re-priced since the page loaded, account usage
    above what a smaller plan allows, a card decline.

    ⛔ **The downgrade guard is account-wide and there is no override.** The same `check_downgrade` the
    site endpoint and the staff tariff endpoint call: sites, mailboxes, mailbox storage and disk across
    the org's subtree. Staff have an audited override because they sometimes genuinely need to move an
    over-limit account; a customer overriding their own quota check is not an override, it is no check.

    **Repeating an identical request is the recovery and it is safe.** Every step is idempotent on a key
    anchored to the subscription being left, so an attempt that died part-way is finished rather than
    duplicated: one order, one charge, one credit, one supersede.

    `404` for a subscription in another tenant as well as for one that does not exist. `503` when the
    driver behind an entitled site cannot move a package between types at all — our gap, not theirs.
    Requires `billing.payment.manage` — it charges a card, so the key that gates paying is the key that
    gates committing to a payment.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ChangeSitePlanRequest): The plan to move to, and the figure the customer was shown.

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
