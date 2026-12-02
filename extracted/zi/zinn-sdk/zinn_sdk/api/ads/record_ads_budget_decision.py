from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.record_ads_budget_decision_body import RecordAdsBudgetDecisionBody
from ...models.record_ads_budget_decision_response_201 import RecordAdsBudgetDecisionResponse201
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: RecordAdsBudgetDecisionBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/budget-decisions".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RecordAdsBudgetDecisionResponse201 | None:
    if response.status_code == 201:
        response_201 = RecordAdsBudgetDecisionResponse201.from_dict(response.json())

        return response_201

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
) -> Response[Error | RecordAdsBudgetDecisionResponse201]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RecordAdsBudgetDecisionBody,
) -> Response[Error | RecordAdsBudgetDecisionResponse201]:
    """Record the customer's own budget for one campaign (za-84).

     Gated on `ads.manage`; audit action `ads.own_budget_record`. The campaign is read from Google Ads
    now: it must exist and have a budget of its own. `kind` `budget` stays until the customer changes it
    (no `ends_on`); `test` runs 7 to 90 days and on `ends_on` becomes ONE question (keep, or go back) —
    the amount stays until answered. Starting today (default), an earlier decision on the campaign ends
    and, when Google does not already hold the amount, the budget change is proposed and approved
    together (recording it is the approval) and sent by the apply workflow through the account's gate
    (kill switches, good standing, spend ceilings); `change` is that change. Dated up to 90 days ahead
    (`starts_on`), nothing is written until its day. While in force no automatic budget change moves the
    campaign. Refusals (`422`): `ownBudgetGoogleOnly`, `ownBudgetBadRequest`, `ownBudgetNoSuchCampaign`,
    `ownBudgetShared`, `ownBudgetReadFailed`; `decisionPinned` / `decisionHeld` when the campaign is
    pinned or held and the caller is not a person (an API key or an MCP connection): only a signed-in
    person's decision moves such a campaign, and nothing is recorded (GATE-PERSON).

    Args:
        connection_id (UUID):
        body (RecordAdsBudgetDecisionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RecordAdsBudgetDecisionResponse201]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RecordAdsBudgetDecisionBody,
) -> Error | RecordAdsBudgetDecisionResponse201 | None:
    """Record the customer's own budget for one campaign (za-84).

     Gated on `ads.manage`; audit action `ads.own_budget_record`. The campaign is read from Google Ads
    now: it must exist and have a budget of its own. `kind` `budget` stays until the customer changes it
    (no `ends_on`); `test` runs 7 to 90 days and on `ends_on` becomes ONE question (keep, or go back) —
    the amount stays until answered. Starting today (default), an earlier decision on the campaign ends
    and, when Google does not already hold the amount, the budget change is proposed and approved
    together (recording it is the approval) and sent by the apply workflow through the account's gate
    (kill switches, good standing, spend ceilings); `change` is that change. Dated up to 90 days ahead
    (`starts_on`), nothing is written until its day. While in force no automatic budget change moves the
    campaign. Refusals (`422`): `ownBudgetGoogleOnly`, `ownBudgetBadRequest`, `ownBudgetNoSuchCampaign`,
    `ownBudgetShared`, `ownBudgetReadFailed`; `decisionPinned` / `decisionHeld` when the campaign is
    pinned or held and the caller is not a person (an API key or an MCP connection): only a signed-in
    person's decision moves such a campaign, and nothing is recorded (GATE-PERSON).

    Args:
        connection_id (UUID):
        body (RecordAdsBudgetDecisionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RecordAdsBudgetDecisionResponse201
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RecordAdsBudgetDecisionBody,
) -> Response[Error | RecordAdsBudgetDecisionResponse201]:
    """Record the customer's own budget for one campaign (za-84).

     Gated on `ads.manage`; audit action `ads.own_budget_record`. The campaign is read from Google Ads
    now: it must exist and have a budget of its own. `kind` `budget` stays until the customer changes it
    (no `ends_on`); `test` runs 7 to 90 days and on `ends_on` becomes ONE question (keep, or go back) —
    the amount stays until answered. Starting today (default), an earlier decision on the campaign ends
    and, when Google does not already hold the amount, the budget change is proposed and approved
    together (recording it is the approval) and sent by the apply workflow through the account's gate
    (kill switches, good standing, spend ceilings); `change` is that change. Dated up to 90 days ahead
    (`starts_on`), nothing is written until its day. While in force no automatic budget change moves the
    campaign. Refusals (`422`): `ownBudgetGoogleOnly`, `ownBudgetBadRequest`, `ownBudgetNoSuchCampaign`,
    `ownBudgetShared`, `ownBudgetReadFailed`; `decisionPinned` / `decisionHeld` when the campaign is
    pinned or held and the caller is not a person (an API key or an MCP connection): only a signed-in
    person's decision moves such a campaign, and nothing is recorded (GATE-PERSON).

    Args:
        connection_id (UUID):
        body (RecordAdsBudgetDecisionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RecordAdsBudgetDecisionResponse201]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RecordAdsBudgetDecisionBody,
) -> Error | RecordAdsBudgetDecisionResponse201 | None:
    """Record the customer's own budget for one campaign (za-84).

     Gated on `ads.manage`; audit action `ads.own_budget_record`. The campaign is read from Google Ads
    now: it must exist and have a budget of its own. `kind` `budget` stays until the customer changes it
    (no `ends_on`); `test` runs 7 to 90 days and on `ends_on` becomes ONE question (keep, or go back) —
    the amount stays until answered. Starting today (default), an earlier decision on the campaign ends
    and, when Google does not already hold the amount, the budget change is proposed and approved
    together (recording it is the approval) and sent by the apply workflow through the account's gate
    (kill switches, good standing, spend ceilings); `change` is that change. Dated up to 90 days ahead
    (`starts_on`), nothing is written until its day. While in force no automatic budget change moves the
    campaign. Refusals (`422`): `ownBudgetGoogleOnly`, `ownBudgetBadRequest`, `ownBudgetNoSuchCampaign`,
    `ownBudgetShared`, `ownBudgetReadFailed`; `decisionPinned` / `decisionHeld` when the campaign is
    pinned or held and the caller is not a person (an API key or an MCP connection): only a signed-in
    person's decision moves such a campaign, and nothing is recorded (GATE-PERSON).

    Args:
        connection_id (UUID):
        body (RecordAdsBudgetDecisionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RecordAdsBudgetDecisionResponse201
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
