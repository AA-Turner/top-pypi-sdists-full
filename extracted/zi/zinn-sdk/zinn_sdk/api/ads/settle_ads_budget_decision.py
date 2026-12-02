from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.settle_ads_budget_decision_body import SettleAdsBudgetDecisionBody
from ...models.settle_ads_budget_decision_response_200 import SettleAdsBudgetDecisionResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    key: str,
    *,
    body: SettleAdsBudgetDecisionBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/budget-decisions/{key}/settle".format(
            connection_id=quote(str(connection_id), safe=""),
            key=quote(str(key), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SettleAdsBudgetDecisionResponse200 | None:
    if response.status_code == 200:
        response_200 = SettleAdsBudgetDecisionResponse200.from_dict(response.json())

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
) -> Response[Error | SettleAdsBudgetDecisionResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    key: str,
    *,
    client: AuthenticatedClient | Client,
    body: SettleAdsBudgetDecisionBody,
) -> Response[Error | SettleAdsBudgetDecisionResponse200]:
    """Answer or end one of the customer's budget decisions (za-84).

     Gated on `ads.manage`; audit action `ads.own_budget_settle`. `answer` `keep` — the amount stays;
    `revert` — back to the amount before the decision (proposed and approved together, sent by the apply
    workflow; `change` is it). Either way the decision ends, its question closes, and the autopilot may
    look after the budget again. Refusals (`422`): `ownBudgetBadAnswer`, `ownBudgetNotOpen`.

    Args:
        connection_id (UUID):
        key (str):
        body (SettleAdsBudgetDecisionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SettleAdsBudgetDecisionResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        key=key,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    key: str,
    *,
    client: AuthenticatedClient | Client,
    body: SettleAdsBudgetDecisionBody,
) -> Error | SettleAdsBudgetDecisionResponse200 | None:
    """Answer or end one of the customer's budget decisions (za-84).

     Gated on `ads.manage`; audit action `ads.own_budget_settle`. `answer` `keep` — the amount stays;
    `revert` — back to the amount before the decision (proposed and approved together, sent by the apply
    workflow; `change` is it). Either way the decision ends, its question closes, and the autopilot may
    look after the budget again. Refusals (`422`): `ownBudgetBadAnswer`, `ownBudgetNotOpen`.

    Args:
        connection_id (UUID):
        key (str):
        body (SettleAdsBudgetDecisionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SettleAdsBudgetDecisionResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        key=key,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    key: str,
    *,
    client: AuthenticatedClient | Client,
    body: SettleAdsBudgetDecisionBody,
) -> Response[Error | SettleAdsBudgetDecisionResponse200]:
    """Answer or end one of the customer's budget decisions (za-84).

     Gated on `ads.manage`; audit action `ads.own_budget_settle`. `answer` `keep` — the amount stays;
    `revert` — back to the amount before the decision (proposed and approved together, sent by the apply
    workflow; `change` is it). Either way the decision ends, its question closes, and the autopilot may
    look after the budget again. Refusals (`422`): `ownBudgetBadAnswer`, `ownBudgetNotOpen`.

    Args:
        connection_id (UUID):
        key (str):
        body (SettleAdsBudgetDecisionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SettleAdsBudgetDecisionResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        key=key,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    key: str,
    *,
    client: AuthenticatedClient | Client,
    body: SettleAdsBudgetDecisionBody,
) -> Error | SettleAdsBudgetDecisionResponse200 | None:
    """Answer or end one of the customer's budget decisions (za-84).

     Gated on `ads.manage`; audit action `ads.own_budget_settle`. `answer` `keep` — the amount stays;
    `revert` — back to the amount before the decision (proposed and approved together, sent by the apply
    workflow; `change` is it). Either way the decision ends, its question closes, and the autopilot may
    look after the budget again. Refusals (`422`): `ownBudgetBadAnswer`, `ownBudgetNotOpen`.

    Args:
        connection_id (UUID):
        key (str):
        body (SettleAdsBudgetDecisionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SettleAdsBudgetDecisionResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            key=key,
            client=client,
            body=body,
        )
    ).parsed
