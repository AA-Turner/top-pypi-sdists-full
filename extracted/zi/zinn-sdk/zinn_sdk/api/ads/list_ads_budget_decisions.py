from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_budget_decision_list import AdsBudgetDecisionList
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/budget-decisions".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsBudgetDecisionList | Error | None:
    if response.status_code == 200:
        response_200 = AdsBudgetDecisionList.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdsBudgetDecisionList | Error]:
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
) -> Response[AdsBudgetDecisionList | Error]:
    """The customer's own budget decisions on this Google Ads account (za-84).

     Gated on `ads.view`. Every decision in force (`active`, or `awaiting` — a dated test past its end
    date waiting for the customer's answer), dated ahead (`pending`), or ended in the last 30 days. Each
    carries the amount a day and the amount before (integer micros of the account's currency,
    `currency`), the customer's reason verbatim, who decided and when, the figures since it started
    against the same number of days before it, `live_micros` (the budget the latest audit saw) with
    `drifted` when it no longer matches (changed outside — reported, never changed back), and
    `held_back` (how many automatic budget changes the decision refused). Our own rows only — never a
    network call (docs/1006 §84).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsBudgetDecisionList | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdsBudgetDecisionList | Error | None:
    """The customer's own budget decisions on this Google Ads account (za-84).

     Gated on `ads.view`. Every decision in force (`active`, or `awaiting` — a dated test past its end
    date waiting for the customer's answer), dated ahead (`pending`), or ended in the last 30 days. Each
    carries the amount a day and the amount before (integer micros of the account's currency,
    `currency`), the customer's reason verbatim, who decided and when, the figures since it started
    against the same number of days before it, `live_micros` (the budget the latest audit saw) with
    `drifted` when it no longer matches (changed outside — reported, never changed back), and
    `held_back` (how many automatic budget changes the decision refused). Our own rows only — never a
    network call (docs/1006 §84).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsBudgetDecisionList | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsBudgetDecisionList | Error]:
    """The customer's own budget decisions on this Google Ads account (za-84).

     Gated on `ads.view`. Every decision in force (`active`, or `awaiting` — a dated test past its end
    date waiting for the customer's answer), dated ahead (`pending`), or ended in the last 30 days. Each
    carries the amount a day and the amount before (integer micros of the account's currency,
    `currency`), the customer's reason verbatim, who decided and when, the figures since it started
    against the same number of days before it, `live_micros` (the budget the latest audit saw) with
    `drifted` when it no longer matches (changed outside — reported, never changed back), and
    `held_back` (how many automatic budget changes the decision refused). Our own rows only — never a
    network call (docs/1006 §84).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsBudgetDecisionList | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdsBudgetDecisionList | Error | None:
    """The customer's own budget decisions on this Google Ads account (za-84).

     Gated on `ads.view`. Every decision in force (`active`, or `awaiting` — a dated test past its end
    date waiting for the customer's answer), dated ahead (`pending`), or ended in the last 30 days. Each
    carries the amount a day and the amount before (integer micros of the account's currency,
    `currency`), the customer's reason verbatim, who decided and when, the figures since it started
    against the same number of days before it, `live_micros` (the budget the latest audit saw) with
    `drifted` when it no longer matches (changed outside — reported, never changed back), and
    `held_back` (how many automatic budget changes the decision refused). Our own rows only — never a
    network call (docs/1006 §84).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsBudgetDecisionList | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
