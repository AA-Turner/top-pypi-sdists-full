from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.change_site_plan_request import ChangeSitePlanRequest
from ...models.error import Error
from ...models.site_plan_change_result import SitePlanChangeResult
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: ChangeSitePlanRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/plan".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SitePlanChangeResult | None:
    if response.status_code == 200:
        response_200 = SitePlanChangeResult.from_dict(response.json())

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
) -> Response[Error | SitePlanChangeResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ChangeSitePlanRequest,
) -> Response[Error | SitePlanChangeResult]:
    """Move a site onto another plan.

     Charges the prorated difference, moves the vendor package to the new type, and moves the
    subscription — in that order, for the reasons the engine's plan-change module records. The response
    states what actually happened rather than what was asked for: `package_type` is read back from the
    vendor after the move, and `charged_minor` is what the gateway captured.

    ⛔ **`expected_total_minor` is a money guard, not a convenience.** It is the figure the customer was
    actually shown, and the change is refused `422` when the freshly-computed quote differs — a price
    that moved between the page rendering and the button being pressed (an FX recompute, a catalogue
    edit, the period rolling) must never be charged silently. It is optional only so a script may omit
    it deliberately. Every other refusal is `422` as well, with nothing charged and nothing changed: an
    incompatible package type, usage above what the smaller plan allows, a card decline.

    ⛔⛔ **Two usage refusals, checked in this order** (#2089). First, **this site's** vendor-live counts
    against the target package type — databases, FTP accounts, subdomains — so a customer is told about
    the thing they can fix on the screen in front of them. Then **the whole account** against the plan
    being applied: sites, mailboxes, mailbox storage and disk, anywhere in the org's subtree, from the
    same `check_downgrade` the staff tariff endpoint uses. Until #2089 this endpoint ran only the first
    of those and the staff endpoint only the second, so the owner's ruling held on the path he does not
    use and failed on the one his customers do.

    ⛔ **There is no override here.** The staff tariff endpoint has an audited `override_over_limit`
    because staff sometimes genuinely need to move an over-limit account; a customer overriding their
    own quota check is not an override, it is no check. A customer who cannot proceed must reduce usage
    or contact support.

    ⭐ `getSitePlanChoices` marks an unaffordable plan `blocked_reason: "account_over_limit"` **before**
    the button is pressed, so this refusal should be unreachable from the UI. It is still enforced here:
    the picker is an affordance, not the control.

    Serves **our own fleet as well as the managed shared range** (#2271). The money path is identical on
    both — prorate, order, charge, credit, supersede — and only the middle step differs: on managed
    hosting the vendor package moves to another template, on the fleet the box is told the plan's new
    disk and file allowances. ⛔ On the fleet that happens **after** the subscription is superseded,
    because the numbers to apply are read from the governing subscription; a failure there leaves the
    customer out of sync (their site's Storage card says the new allowance is still being applied) and
    never out of pocket.

    `404` for a site whose platform has no plan to change — a **VPS** or **cloud server** (the billed
    unit is the machine) or an **edge host** (no account at all) — or for a site that is not the
    caller's. Requires `sites.view` **and** `billing.payment.manage` — it charges a card, so the key
    that gates paying is the key that gates committing to a payment.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ChangeSitePlanRequest): The plan to move to, and the figure the customer was shown.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePlanChangeResult]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ChangeSitePlanRequest,
) -> Error | SitePlanChangeResult | None:
    """Move a site onto another plan.

     Charges the prorated difference, moves the vendor package to the new type, and moves the
    subscription — in that order, for the reasons the engine's plan-change module records. The response
    states what actually happened rather than what was asked for: `package_type` is read back from the
    vendor after the move, and `charged_minor` is what the gateway captured.

    ⛔ **`expected_total_minor` is a money guard, not a convenience.** It is the figure the customer was
    actually shown, and the change is refused `422` when the freshly-computed quote differs — a price
    that moved between the page rendering and the button being pressed (an FX recompute, a catalogue
    edit, the period rolling) must never be charged silently. It is optional only so a script may omit
    it deliberately. Every other refusal is `422` as well, with nothing charged and nothing changed: an
    incompatible package type, usage above what the smaller plan allows, a card decline.

    ⛔⛔ **Two usage refusals, checked in this order** (#2089). First, **this site's** vendor-live counts
    against the target package type — databases, FTP accounts, subdomains — so a customer is told about
    the thing they can fix on the screen in front of them. Then **the whole account** against the plan
    being applied: sites, mailboxes, mailbox storage and disk, anywhere in the org's subtree, from the
    same `check_downgrade` the staff tariff endpoint uses. Until #2089 this endpoint ran only the first
    of those and the staff endpoint only the second, so the owner's ruling held on the path he does not
    use and failed on the one his customers do.

    ⛔ **There is no override here.** The staff tariff endpoint has an audited `override_over_limit`
    because staff sometimes genuinely need to move an over-limit account; a customer overriding their
    own quota check is not an override, it is no check. A customer who cannot proceed must reduce usage
    or contact support.

    ⭐ `getSitePlanChoices` marks an unaffordable plan `blocked_reason: "account_over_limit"` **before**
    the button is pressed, so this refusal should be unreachable from the UI. It is still enforced here:
    the picker is an affordance, not the control.

    Serves **our own fleet as well as the managed shared range** (#2271). The money path is identical on
    both — prorate, order, charge, credit, supersede — and only the middle step differs: on managed
    hosting the vendor package moves to another template, on the fleet the box is told the plan's new
    disk and file allowances. ⛔ On the fleet that happens **after** the subscription is superseded,
    because the numbers to apply are read from the governing subscription; a failure there leaves the
    customer out of sync (their site's Storage card says the new allowance is still being applied) and
    never out of pocket.

    `404` for a site whose platform has no plan to change — a **VPS** or **cloud server** (the billed
    unit is the machine) or an **edge host** (no account at all) — or for a site that is not the
    caller's. Requires `sites.view` **and** `billing.payment.manage` — it charges a card, so the key
    that gates paying is the key that gates committing to a payment.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ChangeSitePlanRequest): The plan to move to, and the figure the customer was shown.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePlanChangeResult
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ChangeSitePlanRequest,
) -> Response[Error | SitePlanChangeResult]:
    """Move a site onto another plan.

     Charges the prorated difference, moves the vendor package to the new type, and moves the
    subscription — in that order, for the reasons the engine's plan-change module records. The response
    states what actually happened rather than what was asked for: `package_type` is read back from the
    vendor after the move, and `charged_minor` is what the gateway captured.

    ⛔ **`expected_total_minor` is a money guard, not a convenience.** It is the figure the customer was
    actually shown, and the change is refused `422` when the freshly-computed quote differs — a price
    that moved between the page rendering and the button being pressed (an FX recompute, a catalogue
    edit, the period rolling) must never be charged silently. It is optional only so a script may omit
    it deliberately. Every other refusal is `422` as well, with nothing charged and nothing changed: an
    incompatible package type, usage above what the smaller plan allows, a card decline.

    ⛔⛔ **Two usage refusals, checked in this order** (#2089). First, **this site's** vendor-live counts
    against the target package type — databases, FTP accounts, subdomains — so a customer is told about
    the thing they can fix on the screen in front of them. Then **the whole account** against the plan
    being applied: sites, mailboxes, mailbox storage and disk, anywhere in the org's subtree, from the
    same `check_downgrade` the staff tariff endpoint uses. Until #2089 this endpoint ran only the first
    of those and the staff endpoint only the second, so the owner's ruling held on the path he does not
    use and failed on the one his customers do.

    ⛔ **There is no override here.** The staff tariff endpoint has an audited `override_over_limit`
    because staff sometimes genuinely need to move an over-limit account; a customer overriding their
    own quota check is not an override, it is no check. A customer who cannot proceed must reduce usage
    or contact support.

    ⭐ `getSitePlanChoices` marks an unaffordable plan `blocked_reason: "account_over_limit"` **before**
    the button is pressed, so this refusal should be unreachable from the UI. It is still enforced here:
    the picker is an affordance, not the control.

    Serves **our own fleet as well as the managed shared range** (#2271). The money path is identical on
    both — prorate, order, charge, credit, supersede — and only the middle step differs: on managed
    hosting the vendor package moves to another template, on the fleet the box is told the plan's new
    disk and file allowances. ⛔ On the fleet that happens **after** the subscription is superseded,
    because the numbers to apply are read from the governing subscription; a failure there leaves the
    customer out of sync (their site's Storage card says the new allowance is still being applied) and
    never out of pocket.

    `404` for a site whose platform has no plan to change — a **VPS** or **cloud server** (the billed
    unit is the machine) or an **edge host** (no account at all) — or for a site that is not the
    caller's. Requires `sites.view` **and** `billing.payment.manage` — it charges a card, so the key
    that gates paying is the key that gates committing to a payment.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ChangeSitePlanRequest): The plan to move to, and the figure the customer was shown.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePlanChangeResult]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ChangeSitePlanRequest,
) -> Error | SitePlanChangeResult | None:
    """Move a site onto another plan.

     Charges the prorated difference, moves the vendor package to the new type, and moves the
    subscription — in that order, for the reasons the engine's plan-change module records. The response
    states what actually happened rather than what was asked for: `package_type` is read back from the
    vendor after the move, and `charged_minor` is what the gateway captured.

    ⛔ **`expected_total_minor` is a money guard, not a convenience.** It is the figure the customer was
    actually shown, and the change is refused `422` when the freshly-computed quote differs — a price
    that moved between the page rendering and the button being pressed (an FX recompute, a catalogue
    edit, the period rolling) must never be charged silently. It is optional only so a script may omit
    it deliberately. Every other refusal is `422` as well, with nothing charged and nothing changed: an
    incompatible package type, usage above what the smaller plan allows, a card decline.

    ⛔⛔ **Two usage refusals, checked in this order** (#2089). First, **this site's** vendor-live counts
    against the target package type — databases, FTP accounts, subdomains — so a customer is told about
    the thing they can fix on the screen in front of them. Then **the whole account** against the plan
    being applied: sites, mailboxes, mailbox storage and disk, anywhere in the org's subtree, from the
    same `check_downgrade` the staff tariff endpoint uses. Until #2089 this endpoint ran only the first
    of those and the staff endpoint only the second, so the owner's ruling held on the path he does not
    use and failed on the one his customers do.

    ⛔ **There is no override here.** The staff tariff endpoint has an audited `override_over_limit`
    because staff sometimes genuinely need to move an over-limit account; a customer overriding their
    own quota check is not an override, it is no check. A customer who cannot proceed must reduce usage
    or contact support.

    ⭐ `getSitePlanChoices` marks an unaffordable plan `blocked_reason: "account_over_limit"` **before**
    the button is pressed, so this refusal should be unreachable from the UI. It is still enforced here:
    the picker is an affordance, not the control.

    Serves **our own fleet as well as the managed shared range** (#2271). The money path is identical on
    both — prorate, order, charge, credit, supersede — and only the middle step differs: on managed
    hosting the vendor package moves to another template, on the fleet the box is told the plan's new
    disk and file allowances. ⛔ On the fleet that happens **after** the subscription is superseded,
    because the numbers to apply are read from the governing subscription; a failure there leaves the
    customer out of sync (their site's Storage card says the new allowance is still being applied) and
    never out of pocket.

    `404` for a site whose platform has no plan to change — a **VPS** or **cloud server** (the billed
    unit is the machine) or an **edge host** (no account at all) — or for a site that is not the
    caller's. Requires `sites.view` **and** `billing.payment.manage` — it charges a card, so the key
    that gates paying is the key that gates committing to a payment.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ChangeSitePlanRequest): The plan to move to, and the figure the customer was shown.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePlanChangeResult
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
