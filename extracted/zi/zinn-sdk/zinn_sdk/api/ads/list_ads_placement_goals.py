from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_ads_placement_goals_response_200 import ListAdsPlacementGoalsResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/placement-goals".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdsPlacementGoalsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdsPlacementGoalsResponse200.from_dict(response.json())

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
) -> Response[Error | ListAdsPlacementGoalsResponse200]:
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
) -> Response[Error | ListAdsPlacementGoalsResponse200]:
    """Every top-of-page goal, measured, diagnosed and priced (za-187).

     Gated on `ads.view`. One row per campaign with a top-of-page goal (docs/1006 §47) — its main
    keywords, the target share of the top (`top`) or absolute top (`absolute_top`) of the page, the max
    CPC and daily budget (0: priced for you) — and `report`, the daily audit's latest reading: the
    measured share and verdict (`on_target` / `off_target` / `no_data`) and, below target, the `causes`
    in order (`missing_keywords`, `ad_relevance`, `landing_page`, `expected_ctr`, then `bid` and
    `budget`) with each fix, and the priced `proposals` (Target impression share with a max CPC from the
    network's own top-of-page bid estimates; the budget that buys about `min_top_clicks` top-of-page
    clicks a day; or `concentrate` when the monthly ceiling cannot fund it as well). `campaigns`: the
    Search campaigns a goal can be set on. Never a network call in the request; at most 500.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsPlacementGoalsResponse200]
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
) -> Error | ListAdsPlacementGoalsResponse200 | None:
    """Every top-of-page goal, measured, diagnosed and priced (za-187).

     Gated on `ads.view`. One row per campaign with a top-of-page goal (docs/1006 §47) — its main
    keywords, the target share of the top (`top`) or absolute top (`absolute_top`) of the page, the max
    CPC and daily budget (0: priced for you) — and `report`, the daily audit's latest reading: the
    measured share and verdict (`on_target` / `off_target` / `no_data`) and, below target, the `causes`
    in order (`missing_keywords`, `ad_relevance`, `landing_page`, `expected_ctr`, then `bid` and
    `budget`) with each fix, and the priced `proposals` (Target impression share with a max CPC from the
    network's own top-of-page bid estimates; the budget that buys about `min_top_clicks` top-of-page
    clicks a day; or `concentrate` when the monthly ceiling cannot fund it as well). `campaigns`: the
    Search campaigns a goal can be set on. Never a network call in the request; at most 500.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsPlacementGoalsResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAdsPlacementGoalsResponse200]:
    """Every top-of-page goal, measured, diagnosed and priced (za-187).

     Gated on `ads.view`. One row per campaign with a top-of-page goal (docs/1006 §47) — its main
    keywords, the target share of the top (`top`) or absolute top (`absolute_top`) of the page, the max
    CPC and daily budget (0: priced for you) — and `report`, the daily audit's latest reading: the
    measured share and verdict (`on_target` / `off_target` / `no_data`) and, below target, the `causes`
    in order (`missing_keywords`, `ad_relevance`, `landing_page`, `expected_ctr`, then `bid` and
    `budget`) with each fix, and the priced `proposals` (Target impression share with a max CPC from the
    network's own top-of-page bid estimates; the budget that buys about `min_top_clicks` top-of-page
    clicks a day; or `concentrate` when the monthly ceiling cannot fund it as well). `campaigns`: the
    Search campaigns a goal can be set on. Never a network call in the request; at most 500.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsPlacementGoalsResponse200]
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
) -> Error | ListAdsPlacementGoalsResponse200 | None:
    """Every top-of-page goal, measured, diagnosed and priced (za-187).

     Gated on `ads.view`. One row per campaign with a top-of-page goal (docs/1006 §47) — its main
    keywords, the target share of the top (`top`) or absolute top (`absolute_top`) of the page, the max
    CPC and daily budget (0: priced for you) — and `report`, the daily audit's latest reading: the
    measured share and verdict (`on_target` / `off_target` / `no_data`) and, below target, the `causes`
    in order (`missing_keywords`, `ad_relevance`, `landing_page`, `expected_ctr`, then `bid` and
    `budget`) with each fix, and the priced `proposals` (Target impression share with a max CPC from the
    network's own top-of-page bid estimates; the budget that buys about `min_top_clicks` top-of-page
    clicks a day; or `concentrate` when the monthly ceiling cannot fund it as well). `campaigns`: the
    Search campaigns a goal can be set on. Never a network call in the request; at most 500.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsPlacementGoalsResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
