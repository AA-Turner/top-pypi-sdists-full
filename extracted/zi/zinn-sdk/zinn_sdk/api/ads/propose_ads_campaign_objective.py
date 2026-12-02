from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_objective_targets import AdsObjectiveTargets
from ...models.error import Error
from ...models.propose_ads_campaign_objective_response_202 import ProposeAdsCampaignObjectiveResponse202
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    campaign_id: str,
    *,
    body: AdsObjectiveTargets,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/ads/connections/{connection_id}/objectives/{campaign_id}".format(
            connection_id=quote(str(connection_id), safe=""),
            campaign_id=quote(str(campaign_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ProposeAdsCampaignObjectiveResponse202 | None:
    if response.status_code == 202:
        response_202 = ProposeAdsCampaignObjectiveResponse202.from_dict(response.json())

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
) -> Response[Error | ProposeAdsCampaignObjectiveResponse202]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    campaign_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdsObjectiveTargets,
) -> Response[Error | ProposeAdsCampaignObjectiveResponse202]:
    """Propose a campaign's objective — approve-first, it changes nothing yet (za-184).

     Gated on `ads.manage`; audit action `ads.objective_propose`. Stores the proposal as `pending`; a
    person approves it (`approveAdsCampaignObjective`) before it is in force. `objective: none` proposes
    clearing it. Each objective needs its own fields: `leads` a `target_cpa_micros`; `revenue` a
    `target_roas_pct` (400 = 4.00x); `profit` a `margin_pct` (the target return is break-even, 100 /
    margin); `top_of_page` a `share_pct`, a `placement` and a `max_cpc_micros`; `brand_defence` a
    `max_cpc_micros` (90% at `absolute_top` unless given); `traffic` an optional `max_cpc_micros`;
    `reach` (za-201) an optional `max_cpm_micros`, and only on a `VIDEO` / `DEMAND_GEN` campaign of a
    connection whose YouTube channel is saved (`putAdsVideo`; otherwise `422 badPick` on `objective`).
    Money is integer micros of the account's currency. `422 badPick` names the field that is missing or
    wrong; `404` for a campaign the daily audit has not read.

    Args:
        connection_id (UUID):
        campaign_id (str):
        body (AdsObjectiveTargets): A campaign objective and its targets (za-184, docs/1006 §43).
            Only the fields the objective uses are kept. Money is integer micros of the account's
            currency (§2.8).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProposeAdsCampaignObjectiveResponse202]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        campaign_id=campaign_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    campaign_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdsObjectiveTargets,
) -> Error | ProposeAdsCampaignObjectiveResponse202 | None:
    """Propose a campaign's objective — approve-first, it changes nothing yet (za-184).

     Gated on `ads.manage`; audit action `ads.objective_propose`. Stores the proposal as `pending`; a
    person approves it (`approveAdsCampaignObjective`) before it is in force. `objective: none` proposes
    clearing it. Each objective needs its own fields: `leads` a `target_cpa_micros`; `revenue` a
    `target_roas_pct` (400 = 4.00x); `profit` a `margin_pct` (the target return is break-even, 100 /
    margin); `top_of_page` a `share_pct`, a `placement` and a `max_cpc_micros`; `brand_defence` a
    `max_cpc_micros` (90% at `absolute_top` unless given); `traffic` an optional `max_cpc_micros`;
    `reach` (za-201) an optional `max_cpm_micros`, and only on a `VIDEO` / `DEMAND_GEN` campaign of a
    connection whose YouTube channel is saved (`putAdsVideo`; otherwise `422 badPick` on `objective`).
    Money is integer micros of the account's currency. `422 badPick` names the field that is missing or
    wrong; `404` for a campaign the daily audit has not read.

    Args:
        connection_id (UUID):
        campaign_id (str):
        body (AdsObjectiveTargets): A campaign objective and its targets (za-184, docs/1006 §43).
            Only the fields the objective uses are kept. Money is integer micros of the account's
            currency (§2.8).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProposeAdsCampaignObjectiveResponse202
    """

    return sync_detailed(
        connection_id=connection_id,
        campaign_id=campaign_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    campaign_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdsObjectiveTargets,
) -> Response[Error | ProposeAdsCampaignObjectiveResponse202]:
    """Propose a campaign's objective — approve-first, it changes nothing yet (za-184).

     Gated on `ads.manage`; audit action `ads.objective_propose`. Stores the proposal as `pending`; a
    person approves it (`approveAdsCampaignObjective`) before it is in force. `objective: none` proposes
    clearing it. Each objective needs its own fields: `leads` a `target_cpa_micros`; `revenue` a
    `target_roas_pct` (400 = 4.00x); `profit` a `margin_pct` (the target return is break-even, 100 /
    margin); `top_of_page` a `share_pct`, a `placement` and a `max_cpc_micros`; `brand_defence` a
    `max_cpc_micros` (90% at `absolute_top` unless given); `traffic` an optional `max_cpc_micros`;
    `reach` (za-201) an optional `max_cpm_micros`, and only on a `VIDEO` / `DEMAND_GEN` campaign of a
    connection whose YouTube channel is saved (`putAdsVideo`; otherwise `422 badPick` on `objective`).
    Money is integer micros of the account's currency. `422 badPick` names the field that is missing or
    wrong; `404` for a campaign the daily audit has not read.

    Args:
        connection_id (UUID):
        campaign_id (str):
        body (AdsObjectiveTargets): A campaign objective and its targets (za-184, docs/1006 §43).
            Only the fields the objective uses are kept. Money is integer micros of the account's
            currency (§2.8).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProposeAdsCampaignObjectiveResponse202]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        campaign_id=campaign_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    campaign_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdsObjectiveTargets,
) -> Error | ProposeAdsCampaignObjectiveResponse202 | None:
    """Propose a campaign's objective — approve-first, it changes nothing yet (za-184).

     Gated on `ads.manage`; audit action `ads.objective_propose`. Stores the proposal as `pending`; a
    person approves it (`approveAdsCampaignObjective`) before it is in force. `objective: none` proposes
    clearing it. Each objective needs its own fields: `leads` a `target_cpa_micros`; `revenue` a
    `target_roas_pct` (400 = 4.00x); `profit` a `margin_pct` (the target return is break-even, 100 /
    margin); `top_of_page` a `share_pct`, a `placement` and a `max_cpc_micros`; `brand_defence` a
    `max_cpc_micros` (90% at `absolute_top` unless given); `traffic` an optional `max_cpc_micros`;
    `reach` (za-201) an optional `max_cpm_micros`, and only on a `VIDEO` / `DEMAND_GEN` campaign of a
    connection whose YouTube channel is saved (`putAdsVideo`; otherwise `422 badPick` on `objective`).
    Money is integer micros of the account's currency. `422 badPick` names the field that is missing or
    wrong; `404` for a campaign the daily audit has not read.

    Args:
        connection_id (UUID):
        campaign_id (str):
        body (AdsObjectiveTargets): A campaign objective and its targets (za-184, docs/1006 §43).
            Only the fields the objective uses are kept. Money is integer micros of the account's
            currency (§2.8).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProposeAdsCampaignObjectiveResponse202
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            campaign_id=campaign_id,
            client=client,
            body=body,
        )
    ).parsed
