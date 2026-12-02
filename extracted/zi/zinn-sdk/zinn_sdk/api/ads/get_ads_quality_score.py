from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_ads_quality_score_response_200 import GetAdsQualityScoreResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/quality-score".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetAdsQualityScoreResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAdsQualityScoreResponse200.from_dict(response.json())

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
) -> Response[Error | GetAdsQualityScoreResponse200]:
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
) -> Response[Error | GetAdsQualityScoreResponse200]:
    """The Quality Score fixer — weak keywords, their weakest part and its fix (QSFIX, za-N11).

     Gated on `ads.view`. Each day the connection's audit reads Google's Quality Score and its three
    parts for every enabled keyword (`ad_group_criterion.quality_info`: `creative_quality_score` =
    `ad_relevance`, `search_predicted_ctr` = `expected_ctr`, `post_click_quality_score` =
    `landing_page`; each `BELOW_AVERAGE` / `AVERAGE` / `ABOVE_AVERAGE`, empty while Google has too
    little data). A keyword at or below the account's own `max_score` with at least `min_impressions` in
    30 days is diagnosed: its WEAKEST part (`weakest`) and the fix for it (`fix.kind`): `move_keyword`
    (to the ad group whose name carries it) or `ad_with_keyword` (a new ad whose headline says it,
    passed through the ad-quality gate first; `fix.status` `gateRefused` with `reasons` when the gate
    would refuse it) or `split_group` (advice) for ad relevance; `rsa_assets` (a new ad with more
    distinct lines from the AI writer) for expected CTR; `page_speed` (the page's mobile LCP/CLS and
    biggest opportunities, `report`; on a site this organisation hosts with us, `report.hosting.fixes` —
    page cache, object cache, CDN — each with the dashboard page that switches it) for the landing page.
    Every Google Ads write is a change waiting for approval (`change`), never sent by itself; nothing
    changes a site. Read from what the audit stored — never a network call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsQualityScoreResponse200]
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
) -> Error | GetAdsQualityScoreResponse200 | None:
    """The Quality Score fixer — weak keywords, their weakest part and its fix (QSFIX, za-N11).

     Gated on `ads.view`. Each day the connection's audit reads Google's Quality Score and its three
    parts for every enabled keyword (`ad_group_criterion.quality_info`: `creative_quality_score` =
    `ad_relevance`, `search_predicted_ctr` = `expected_ctr`, `post_click_quality_score` =
    `landing_page`; each `BELOW_AVERAGE` / `AVERAGE` / `ABOVE_AVERAGE`, empty while Google has too
    little data). A keyword at or below the account's own `max_score` with at least `min_impressions` in
    30 days is diagnosed: its WEAKEST part (`weakest`) and the fix for it (`fix.kind`): `move_keyword`
    (to the ad group whose name carries it) or `ad_with_keyword` (a new ad whose headline says it,
    passed through the ad-quality gate first; `fix.status` `gateRefused` with `reasons` when the gate
    would refuse it) or `split_group` (advice) for ad relevance; `rsa_assets` (a new ad with more
    distinct lines from the AI writer) for expected CTR; `page_speed` (the page's mobile LCP/CLS and
    biggest opportunities, `report`; on a site this organisation hosts with us, `report.hosting.fixes` —
    page cache, object cache, CDN — each with the dashboard page that switches it) for the landing page.
    Every Google Ads write is a change waiting for approval (`change`), never sent by itself; nothing
    changes a site. Read from what the audit stored — never a network call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsQualityScoreResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetAdsQualityScoreResponse200]:
    """The Quality Score fixer — weak keywords, their weakest part and its fix (QSFIX, za-N11).

     Gated on `ads.view`. Each day the connection's audit reads Google's Quality Score and its three
    parts for every enabled keyword (`ad_group_criterion.quality_info`: `creative_quality_score` =
    `ad_relevance`, `search_predicted_ctr` = `expected_ctr`, `post_click_quality_score` =
    `landing_page`; each `BELOW_AVERAGE` / `AVERAGE` / `ABOVE_AVERAGE`, empty while Google has too
    little data). A keyword at or below the account's own `max_score` with at least `min_impressions` in
    30 days is diagnosed: its WEAKEST part (`weakest`) and the fix for it (`fix.kind`): `move_keyword`
    (to the ad group whose name carries it) or `ad_with_keyword` (a new ad whose headline says it,
    passed through the ad-quality gate first; `fix.status` `gateRefused` with `reasons` when the gate
    would refuse it) or `split_group` (advice) for ad relevance; `rsa_assets` (a new ad with more
    distinct lines from the AI writer) for expected CTR; `page_speed` (the page's mobile LCP/CLS and
    biggest opportunities, `report`; on a site this organisation hosts with us, `report.hosting.fixes` —
    page cache, object cache, CDN — each with the dashboard page that switches it) for the landing page.
    Every Google Ads write is a change waiting for approval (`change`), never sent by itself; nothing
    changes a site. Read from what the audit stored — never a network call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsQualityScoreResponse200]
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
) -> Error | GetAdsQualityScoreResponse200 | None:
    """The Quality Score fixer — weak keywords, their weakest part and its fix (QSFIX, za-N11).

     Gated on `ads.view`. Each day the connection's audit reads Google's Quality Score and its three
    parts for every enabled keyword (`ad_group_criterion.quality_info`: `creative_quality_score` =
    `ad_relevance`, `search_predicted_ctr` = `expected_ctr`, `post_click_quality_score` =
    `landing_page`; each `BELOW_AVERAGE` / `AVERAGE` / `ABOVE_AVERAGE`, empty while Google has too
    little data). A keyword at or below the account's own `max_score` with at least `min_impressions` in
    30 days is diagnosed: its WEAKEST part (`weakest`) and the fix for it (`fix.kind`): `move_keyword`
    (to the ad group whose name carries it) or `ad_with_keyword` (a new ad whose headline says it,
    passed through the ad-quality gate first; `fix.status` `gateRefused` with `reasons` when the gate
    would refuse it) or `split_group` (advice) for ad relevance; `rsa_assets` (a new ad with more
    distinct lines from the AI writer) for expected CTR; `page_speed` (the page's mobile LCP/CLS and
    biggest opportunities, `report`; on a site this organisation hosts with us, `report.hosting.fixes` —
    page cache, object cache, CDN — each with the dashboard page that switches it) for the landing page.
    Every Google Ads write is a change waiting for approval (`change`), never sent by itself; nothing
    changes a site. Read from what the audit stored — never a network call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsQualityScoreResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
