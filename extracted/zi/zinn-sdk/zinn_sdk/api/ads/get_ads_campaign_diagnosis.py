from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_ads_campaign_diagnosis_response_200 import GetAdsCampaignDiagnosisResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/diagnosis".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetAdsCampaignDiagnosisResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAdsCampaignDiagnosisResponse200.from_dict(response.json())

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
) -> Response[Error | GetAdsCampaignDiagnosisResponse200]:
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
) -> Response[Error | GetAdsCampaignDiagnosisResponse200]:
    """Every campaign's "not showing — why" and budget pacing (za-76).

     Gated on `ads.view`. One row per enabled campaign of the connection — the house account and every
    customer connection alike — refreshed by the connection's daily job (docs/1006 §78), never a network
    call in the request. `reasons` are most decisive first: `held` (the whole ad account is on hold),
    `policy` (ads disapproved, limited by policy or under review), `not_eligible` (nothing in it can
    serve), `new` (live under 3 days, too early to judge), `budget` / `rank` (the share of impressions
    lost to the budget or to ad rank, at least 20%, bigger first), `learning` (the bid strategy is
    learning — the network's status, or our bid-ladder freeze until `frozen_until`), `no_auctions` (no
    impression share: nobody searched), `low_volume` (eligible, few searches). `state` is `held`,
    `not_showing`, `limited`, `new` or `showing`, worst first. Pacing: `today_micros` against
    `budget_micros` (`today_pct`), the month's spend so far (`month_micros`) and its projection
    (`projection_micros` = month so far + the campaign's own 7-day daily rate × `days_left`) against
    what the daily budget plans for the month (`plan_micros`); `pace` is `over` (above 105%), `under`
    (below 50%, from the 3rd of the month), `on_track`, `shared` (a shared budget: no per-campaign
    verdict) or `no_budget`. `why` is the plain English sentence the daily e-mail carries; the dashboard
    words each reason in the reader's language. An account with no reading yet answers `state: none`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsCampaignDiagnosisResponse200]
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
) -> Error | GetAdsCampaignDiagnosisResponse200 | None:
    """Every campaign's "not showing — why" and budget pacing (za-76).

     Gated on `ads.view`. One row per enabled campaign of the connection — the house account and every
    customer connection alike — refreshed by the connection's daily job (docs/1006 §78), never a network
    call in the request. `reasons` are most decisive first: `held` (the whole ad account is on hold),
    `policy` (ads disapproved, limited by policy or under review), `not_eligible` (nothing in it can
    serve), `new` (live under 3 days, too early to judge), `budget` / `rank` (the share of impressions
    lost to the budget or to ad rank, at least 20%, bigger first), `learning` (the bid strategy is
    learning — the network's status, or our bid-ladder freeze until `frozen_until`), `no_auctions` (no
    impression share: nobody searched), `low_volume` (eligible, few searches). `state` is `held`,
    `not_showing`, `limited`, `new` or `showing`, worst first. Pacing: `today_micros` against
    `budget_micros` (`today_pct`), the month's spend so far (`month_micros`) and its projection
    (`projection_micros` = month so far + the campaign's own 7-day daily rate × `days_left`) against
    what the daily budget plans for the month (`plan_micros`); `pace` is `over` (above 105%), `under`
    (below 50%, from the 3rd of the month), `on_track`, `shared` (a shared budget: no per-campaign
    verdict) or `no_budget`. `why` is the plain English sentence the daily e-mail carries; the dashboard
    words each reason in the reader's language. An account with no reading yet answers `state: none`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsCampaignDiagnosisResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetAdsCampaignDiagnosisResponse200]:
    """Every campaign's "not showing — why" and budget pacing (za-76).

     Gated on `ads.view`. One row per enabled campaign of the connection — the house account and every
    customer connection alike — refreshed by the connection's daily job (docs/1006 §78), never a network
    call in the request. `reasons` are most decisive first: `held` (the whole ad account is on hold),
    `policy` (ads disapproved, limited by policy or under review), `not_eligible` (nothing in it can
    serve), `new` (live under 3 days, too early to judge), `budget` / `rank` (the share of impressions
    lost to the budget or to ad rank, at least 20%, bigger first), `learning` (the bid strategy is
    learning — the network's status, or our bid-ladder freeze until `frozen_until`), `no_auctions` (no
    impression share: nobody searched), `low_volume` (eligible, few searches). `state` is `held`,
    `not_showing`, `limited`, `new` or `showing`, worst first. Pacing: `today_micros` against
    `budget_micros` (`today_pct`), the month's spend so far (`month_micros`) and its projection
    (`projection_micros` = month so far + the campaign's own 7-day daily rate × `days_left`) against
    what the daily budget plans for the month (`plan_micros`); `pace` is `over` (above 105%), `under`
    (below 50%, from the 3rd of the month), `on_track`, `shared` (a shared budget: no per-campaign
    verdict) or `no_budget`. `why` is the plain English sentence the daily e-mail carries; the dashboard
    words each reason in the reader's language. An account with no reading yet answers `state: none`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsCampaignDiagnosisResponse200]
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
) -> Error | GetAdsCampaignDiagnosisResponse200 | None:
    """Every campaign's "not showing — why" and budget pacing (za-76).

     Gated on `ads.view`. One row per enabled campaign of the connection — the house account and every
    customer connection alike — refreshed by the connection's daily job (docs/1006 §78), never a network
    call in the request. `reasons` are most decisive first: `held` (the whole ad account is on hold),
    `policy` (ads disapproved, limited by policy or under review), `not_eligible` (nothing in it can
    serve), `new` (live under 3 days, too early to judge), `budget` / `rank` (the share of impressions
    lost to the budget or to ad rank, at least 20%, bigger first), `learning` (the bid strategy is
    learning — the network's status, or our bid-ladder freeze until `frozen_until`), `no_auctions` (no
    impression share: nobody searched), `low_volume` (eligible, few searches). `state` is `held`,
    `not_showing`, `limited`, `new` or `showing`, worst first. Pacing: `today_micros` against
    `budget_micros` (`today_pct`), the month's spend so far (`month_micros`) and its projection
    (`projection_micros` = month so far + the campaign's own 7-day daily rate × `days_left`) against
    what the daily budget plans for the month (`plan_micros`); `pace` is `over` (above 105%), `under`
    (below 50%, from the 3rd of the month), `on_track`, `shared` (a shared budget: no per-campaign
    verdict) or `no_budget`. `why` is the plain English sentence the daily e-mail carries; the dashboard
    words each reason in the reader's language. An account with no reading yet answers `state: none`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsCampaignDiagnosisResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
