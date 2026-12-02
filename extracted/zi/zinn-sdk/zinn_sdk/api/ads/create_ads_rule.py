from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_ads_rule_body import CreateAdsRuleBody
from ...models.create_ads_rule_response_201 import CreateAdsRuleResponse201
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: CreateAdsRuleBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/rules".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CreateAdsRuleResponse201 | Error | None:
    if response.status_code == 201:
        response_201 = CreateAdsRuleResponse201.from_dict(response.json())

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
) -> Response[CreateAdsRuleResponse201 | Error]:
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
    body: CreateAdsRuleBody,
) -> Response[CreateAdsRuleResponse201 | Error]:
    """Create a rule; it runs on its own daily Temporal schedule (za-196).

     Gated on `ads.manage`; audit action `ads.rule_create`. Only the closed sets of the catalogue are
    accepted — no expression, formula or code (`422 badRule`, `details[0].field` names the field). Money
    thresholds are integer minor units of the account's currency (§2.8). A rule's write goes through the
    approve-first change queue and every guard a write passes (kill switches, good standing, the spend
    ceilings, owner-locked campaigns, the 14-day bid-strategy freeze, the ad-quality gate) and keeps its
    30-day Undo. `mode: approve` (the default) queues each change for a person; `auto` sends it (a plan
    without autopilot still queues it). A rule that acted on a campaign does not act on it again inside
    `cooldown_days`. Google accounts only (`422 rulesGoogleOnly`).

    Args:
        connection_id (UUID):
        body (CreateAdsRuleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateAdsRuleResponse201 | Error]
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
    body: CreateAdsRuleBody,
) -> CreateAdsRuleResponse201 | Error | None:
    """Create a rule; it runs on its own daily Temporal schedule (za-196).

     Gated on `ads.manage`; audit action `ads.rule_create`. Only the closed sets of the catalogue are
    accepted — no expression, formula or code (`422 badRule`, `details[0].field` names the field). Money
    thresholds are integer minor units of the account's currency (§2.8). A rule's write goes through the
    approve-first change queue and every guard a write passes (kill switches, good standing, the spend
    ceilings, owner-locked campaigns, the 14-day bid-strategy freeze, the ad-quality gate) and keeps its
    30-day Undo. `mode: approve` (the default) queues each change for a person; `auto` sends it (a plan
    without autopilot still queues it). A rule that acted on a campaign does not act on it again inside
    `cooldown_days`. Google accounts only (`422 rulesGoogleOnly`).

    Args:
        connection_id (UUID):
        body (CreateAdsRuleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateAdsRuleResponse201 | Error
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
    body: CreateAdsRuleBody,
) -> Response[CreateAdsRuleResponse201 | Error]:
    """Create a rule; it runs on its own daily Temporal schedule (za-196).

     Gated on `ads.manage`; audit action `ads.rule_create`. Only the closed sets of the catalogue are
    accepted — no expression, formula or code (`422 badRule`, `details[0].field` names the field). Money
    thresholds are integer minor units of the account's currency (§2.8). A rule's write goes through the
    approve-first change queue and every guard a write passes (kill switches, good standing, the spend
    ceilings, owner-locked campaigns, the 14-day bid-strategy freeze, the ad-quality gate) and keeps its
    30-day Undo. `mode: approve` (the default) queues each change for a person; `auto` sends it (a plan
    without autopilot still queues it). A rule that acted on a campaign does not act on it again inside
    `cooldown_days`. Google accounts only (`422 rulesGoogleOnly`).

    Args:
        connection_id (UUID):
        body (CreateAdsRuleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateAdsRuleResponse201 | Error]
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
    body: CreateAdsRuleBody,
) -> CreateAdsRuleResponse201 | Error | None:
    """Create a rule; it runs on its own daily Temporal schedule (za-196).

     Gated on `ads.manage`; audit action `ads.rule_create`. Only the closed sets of the catalogue are
    accepted — no expression, formula or code (`422 badRule`, `details[0].field` names the field). Money
    thresholds are integer minor units of the account's currency (§2.8). A rule's write goes through the
    approve-first change queue and every guard a write passes (kill switches, good standing, the spend
    ceilings, owner-locked campaigns, the 14-day bid-strategy freeze, the ad-quality gate) and keeps its
    30-day Undo. `mode: approve` (the default) queues each change for a person; `auto` sends it (a plan
    without autopilot still queues it). A rule that acted on a campaign does not act on it again inside
    `cooldown_days`. Google accounts only (`422 rulesGoogleOnly`).

    Args:
        connection_id (UUID):
        body (CreateAdsRuleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateAdsRuleResponse201 | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
