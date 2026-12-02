from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.act_on_ads_finding_action import ActOnAdsFindingAction
from ...models.act_on_ads_finding_response_200 import ActOnAdsFindingResponse200
from ...models.act_on_ads_finding_response_202 import ActOnAdsFindingResponse202
from ...models.ads_finding_apply_option import AdsFindingApplyOption
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    connection_id: UUID,
    finding_id: UUID,
    action: ActOnAdsFindingAction,
    *,
    body: AdsFindingApplyOption | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/findings/{finding_id}/{action}".format(
            connection_id=quote(str(connection_id), safe=""),
            finding_id=quote(str(finding_id), safe=""),
            action=quote(str(action), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ActOnAdsFindingResponse200 | ActOnAdsFindingResponse202 | Error | None:
    if response.status_code == 200:
        response_200 = ActOnAdsFindingResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = ActOnAdsFindingResponse202.from_dict(response.json())

        return response_202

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
) -> Response[ActOnAdsFindingResponse200 | ActOnAdsFindingResponse202 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    finding_id: UUID,
    action: ActOnAdsFindingAction,
    *,
    client: AuthenticatedClient | Client,
    body: AdsFindingApplyOption | Unset = UNSET,
) -> Response[ActOnAdsFindingResponse200 | ActOnAdsFindingResponse202 | Error]:
    """The one click on a finding — apply it, or dismiss it (FINDALL1, za-211).

     Gated on `ads.manage`; audit action `ads.finding_apply` / `ads.finding_dismiss`. `apply` on a
    suggestion (`suggested: true`) approves it and starts the account's audit, which makes exactly that
    change through the account's own guards (kill switches, good standing, the spend ceilings, the
    tracking hold) with its Undo; on a budget-limited campaign with a campaign that can give
    (`can_apply`), it proposes the move — the giving campaign's budget down and this one's up by the
    same amount, in ONE request — and approves it in one step (the apply workflow sends it; 30-day
    Undo); on the off-intent negative rule's approval item (`why: rule_approval`, za-219) it approves
    the rule, and from the audit it starts every search sharing no word with the account's keywords that
    spent without converting is blocked as an exact negative (the first list waits for this click). A
    dead campaign (`why: suggest_dead_campaign`, za-218) is a suggestion: apply pauses it with its Undo.
    Off-intent searches past the 24 h SLA (`why: off_intent_sla`, za-325; `figures.terms_count`,
    `cost_micros`, `days`, `examples`): apply blocks every search it lists as an exact negative on the
    audit it starts, each through its own guards with its Undo. Paused-ad clutter (`why:
    suggest_paused_clutter`, za-170): an ad group's paused ads its live ads replaced, paused 7+ days;
    apply deletes them through the approve-first gate, each with its snapshot and 30-day Rebuild.
    BUDGETMV1 (za-186): a budget move's body may name the option from `figures.options` — `move` (the
    default: total unchanged) or `increase` (this campaign alone raised, only when the ceiling has room;
    the spend ceilings are checked again when it is sent). `dismiss` closes it; a dismissed finding
    stays dismissed. `422 notPending` when it is no longer open, `422 badAction` when there is nothing
    to apply (or no such option).

    Args:
        connection_id (UUID):
        finding_id (UUID):
        action (ActOnAdsFindingAction):
        body (AdsFindingApplyOption | Unset): BUDGETMV1 (za-186) — which option of a budget-move
            proposal to apply.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ActOnAdsFindingResponse200 | ActOnAdsFindingResponse202 | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        finding_id=finding_id,
        action=action,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    finding_id: UUID,
    action: ActOnAdsFindingAction,
    *,
    client: AuthenticatedClient | Client,
    body: AdsFindingApplyOption | Unset = UNSET,
) -> ActOnAdsFindingResponse200 | ActOnAdsFindingResponse202 | Error | None:
    """The one click on a finding — apply it, or dismiss it (FINDALL1, za-211).

     Gated on `ads.manage`; audit action `ads.finding_apply` / `ads.finding_dismiss`. `apply` on a
    suggestion (`suggested: true`) approves it and starts the account's audit, which makes exactly that
    change through the account's own guards (kill switches, good standing, the spend ceilings, the
    tracking hold) with its Undo; on a budget-limited campaign with a campaign that can give
    (`can_apply`), it proposes the move — the giving campaign's budget down and this one's up by the
    same amount, in ONE request — and approves it in one step (the apply workflow sends it; 30-day
    Undo); on the off-intent negative rule's approval item (`why: rule_approval`, za-219) it approves
    the rule, and from the audit it starts every search sharing no word with the account's keywords that
    spent without converting is blocked as an exact negative (the first list waits for this click). A
    dead campaign (`why: suggest_dead_campaign`, za-218) is a suggestion: apply pauses it with its Undo.
    Off-intent searches past the 24 h SLA (`why: off_intent_sla`, za-325; `figures.terms_count`,
    `cost_micros`, `days`, `examples`): apply blocks every search it lists as an exact negative on the
    audit it starts, each through its own guards with its Undo. Paused-ad clutter (`why:
    suggest_paused_clutter`, za-170): an ad group's paused ads its live ads replaced, paused 7+ days;
    apply deletes them through the approve-first gate, each with its snapshot and 30-day Rebuild.
    BUDGETMV1 (za-186): a budget move's body may name the option from `figures.options` — `move` (the
    default: total unchanged) or `increase` (this campaign alone raised, only when the ceiling has room;
    the spend ceilings are checked again when it is sent). `dismiss` closes it; a dismissed finding
    stays dismissed. `422 notPending` when it is no longer open, `422 badAction` when there is nothing
    to apply (or no such option).

    Args:
        connection_id (UUID):
        finding_id (UUID):
        action (ActOnAdsFindingAction):
        body (AdsFindingApplyOption | Unset): BUDGETMV1 (za-186) — which option of a budget-move
            proposal to apply.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ActOnAdsFindingResponse200 | ActOnAdsFindingResponse202 | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        finding_id=finding_id,
        action=action,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    finding_id: UUID,
    action: ActOnAdsFindingAction,
    *,
    client: AuthenticatedClient | Client,
    body: AdsFindingApplyOption | Unset = UNSET,
) -> Response[ActOnAdsFindingResponse200 | ActOnAdsFindingResponse202 | Error]:
    """The one click on a finding — apply it, or dismiss it (FINDALL1, za-211).

     Gated on `ads.manage`; audit action `ads.finding_apply` / `ads.finding_dismiss`. `apply` on a
    suggestion (`suggested: true`) approves it and starts the account's audit, which makes exactly that
    change through the account's own guards (kill switches, good standing, the spend ceilings, the
    tracking hold) with its Undo; on a budget-limited campaign with a campaign that can give
    (`can_apply`), it proposes the move — the giving campaign's budget down and this one's up by the
    same amount, in ONE request — and approves it in one step (the apply workflow sends it; 30-day
    Undo); on the off-intent negative rule's approval item (`why: rule_approval`, za-219) it approves
    the rule, and from the audit it starts every search sharing no word with the account's keywords that
    spent without converting is blocked as an exact negative (the first list waits for this click). A
    dead campaign (`why: suggest_dead_campaign`, za-218) is a suggestion: apply pauses it with its Undo.
    Off-intent searches past the 24 h SLA (`why: off_intent_sla`, za-325; `figures.terms_count`,
    `cost_micros`, `days`, `examples`): apply blocks every search it lists as an exact negative on the
    audit it starts, each through its own guards with its Undo. Paused-ad clutter (`why:
    suggest_paused_clutter`, za-170): an ad group's paused ads its live ads replaced, paused 7+ days;
    apply deletes them through the approve-first gate, each with its snapshot and 30-day Rebuild.
    BUDGETMV1 (za-186): a budget move's body may name the option from `figures.options` — `move` (the
    default: total unchanged) or `increase` (this campaign alone raised, only when the ceiling has room;
    the spend ceilings are checked again when it is sent). `dismiss` closes it; a dismissed finding
    stays dismissed. `422 notPending` when it is no longer open, `422 badAction` when there is nothing
    to apply (or no such option).

    Args:
        connection_id (UUID):
        finding_id (UUID):
        action (ActOnAdsFindingAction):
        body (AdsFindingApplyOption | Unset): BUDGETMV1 (za-186) — which option of a budget-move
            proposal to apply.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ActOnAdsFindingResponse200 | ActOnAdsFindingResponse202 | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        finding_id=finding_id,
        action=action,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    finding_id: UUID,
    action: ActOnAdsFindingAction,
    *,
    client: AuthenticatedClient | Client,
    body: AdsFindingApplyOption | Unset = UNSET,
) -> ActOnAdsFindingResponse200 | ActOnAdsFindingResponse202 | Error | None:
    """The one click on a finding — apply it, or dismiss it (FINDALL1, za-211).

     Gated on `ads.manage`; audit action `ads.finding_apply` / `ads.finding_dismiss`. `apply` on a
    suggestion (`suggested: true`) approves it and starts the account's audit, which makes exactly that
    change through the account's own guards (kill switches, good standing, the spend ceilings, the
    tracking hold) with its Undo; on a budget-limited campaign with a campaign that can give
    (`can_apply`), it proposes the move — the giving campaign's budget down and this one's up by the
    same amount, in ONE request — and approves it in one step (the apply workflow sends it; 30-day
    Undo); on the off-intent negative rule's approval item (`why: rule_approval`, za-219) it approves
    the rule, and from the audit it starts every search sharing no word with the account's keywords that
    spent without converting is blocked as an exact negative (the first list waits for this click). A
    dead campaign (`why: suggest_dead_campaign`, za-218) is a suggestion: apply pauses it with its Undo.
    Off-intent searches past the 24 h SLA (`why: off_intent_sla`, za-325; `figures.terms_count`,
    `cost_micros`, `days`, `examples`): apply blocks every search it lists as an exact negative on the
    audit it starts, each through its own guards with its Undo. Paused-ad clutter (`why:
    suggest_paused_clutter`, za-170): an ad group's paused ads its live ads replaced, paused 7+ days;
    apply deletes them through the approve-first gate, each with its snapshot and 30-day Rebuild.
    BUDGETMV1 (za-186): a budget move's body may name the option from `figures.options` — `move` (the
    default: total unchanged) or `increase` (this campaign alone raised, only when the ceiling has room;
    the spend ceilings are checked again when it is sent). `dismiss` closes it; a dismissed finding
    stays dismissed. `422 notPending` when it is no longer open, `422 badAction` when there is nothing
    to apply (or no such option).

    Args:
        connection_id (UUID):
        finding_id (UUID):
        action (ActOnAdsFindingAction):
        body (AdsFindingApplyOption | Unset): BUDGETMV1 (za-186) — which option of a budget-move
            proposal to apply.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ActOnAdsFindingResponse200 | ActOnAdsFindingResponse202 | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            finding_id=finding_id,
            action=action,
            client=client,
            body=body,
        )
    ).parsed
