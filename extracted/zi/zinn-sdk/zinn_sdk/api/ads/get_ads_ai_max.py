from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_ai_max import AdsAiMax
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/ai-max".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsAiMax | Error | None:
    if response.status_code == 200:
        response_200 = AdsAiMax.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdsAiMax | Error]:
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
) -> Response[AdsAiMax | Error]:
    """The AI Max for Search guard — expanded searches against keyword-matched ones, their return, and the
    customer's own rules (za-204).

     Gated on `ads.view`. Refreshed by the connection's daily audit (docs/1006 §97) — never a network
    call in the request. Google reports which door each search came through
    (`segments.search_term_match_source`): `expanded` sums `AI_MAX_BROAD_MATCH` and
    `AI_MAX_KEYWORDLESS`, `keyword` is `ADVERTISER_PROVIDED_KEYWORD`. An expanded search's waste is
    judged by the za-99 negatives path with the customer's own `rules` (`waste_min_clicks`,
    `waste_min_cost_minor` in minor units of the account currency) and the collision replay;
    `waste_terms` lists those findings (Apply / Dismiss are the ordinary `POST
    …/findings/{id}/{action}`). `return_pct` is the expanded searches' conversion value per unit of cost
    (`basis: value`) — or conversions per unit of cost (`basis: conversions`) when no value is recorded
    — as a percent of the keyword searches'. `verdict`: `none` (no AI Max traffic), `learning` (fewer
    than `rules.compare_min_clicks` clicks in either group), `no_keyword_return`, `ok`, `below` (under
    `rules.min_return_pct`). `skipped`: `notInGoodStanding` or `readRefused`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsAiMax | Error]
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
) -> AdsAiMax | Error | None:
    """The AI Max for Search guard — expanded searches against keyword-matched ones, their return, and the
    customer's own rules (za-204).

     Gated on `ads.view`. Refreshed by the connection's daily audit (docs/1006 §97) — never a network
    call in the request. Google reports which door each search came through
    (`segments.search_term_match_source`): `expanded` sums `AI_MAX_BROAD_MATCH` and
    `AI_MAX_KEYWORDLESS`, `keyword` is `ADVERTISER_PROVIDED_KEYWORD`. An expanded search's waste is
    judged by the za-99 negatives path with the customer's own `rules` (`waste_min_clicks`,
    `waste_min_cost_minor` in minor units of the account currency) and the collision replay;
    `waste_terms` lists those findings (Apply / Dismiss are the ordinary `POST
    …/findings/{id}/{action}`). `return_pct` is the expanded searches' conversion value per unit of cost
    (`basis: value`) — or conversions per unit of cost (`basis: conversions`) when no value is recorded
    — as a percent of the keyword searches'. `verdict`: `none` (no AI Max traffic), `learning` (fewer
    than `rules.compare_min_clicks` clicks in either group), `no_keyword_return`, `ok`, `below` (under
    `rules.min_return_pct`). `skipped`: `notInGoodStanding` or `readRefused`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsAiMax | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsAiMax | Error]:
    """The AI Max for Search guard — expanded searches against keyword-matched ones, their return, and the
    customer's own rules (za-204).

     Gated on `ads.view`. Refreshed by the connection's daily audit (docs/1006 §97) — never a network
    call in the request. Google reports which door each search came through
    (`segments.search_term_match_source`): `expanded` sums `AI_MAX_BROAD_MATCH` and
    `AI_MAX_KEYWORDLESS`, `keyword` is `ADVERTISER_PROVIDED_KEYWORD`. An expanded search's waste is
    judged by the za-99 negatives path with the customer's own `rules` (`waste_min_clicks`,
    `waste_min_cost_minor` in minor units of the account currency) and the collision replay;
    `waste_terms` lists those findings (Apply / Dismiss are the ordinary `POST
    …/findings/{id}/{action}`). `return_pct` is the expanded searches' conversion value per unit of cost
    (`basis: value`) — or conversions per unit of cost (`basis: conversions`) when no value is recorded
    — as a percent of the keyword searches'. `verdict`: `none` (no AI Max traffic), `learning` (fewer
    than `rules.compare_min_clicks` clicks in either group), `no_keyword_return`, `ok`, `below` (under
    `rules.min_return_pct`). `skipped`: `notInGoodStanding` or `readRefused`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsAiMax | Error]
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
) -> AdsAiMax | Error | None:
    """The AI Max for Search guard — expanded searches against keyword-matched ones, their return, and the
    customer's own rules (za-204).

     Gated on `ads.view`. Refreshed by the connection's daily audit (docs/1006 §97) — never a network
    call in the request. Google reports which door each search came through
    (`segments.search_term_match_source`): `expanded` sums `AI_MAX_BROAD_MATCH` and
    `AI_MAX_KEYWORDLESS`, `keyword` is `ADVERTISER_PROVIDED_KEYWORD`. An expanded search's waste is
    judged by the za-99 negatives path with the customer's own `rules` (`waste_min_clicks`,
    `waste_min_cost_minor` in minor units of the account currency) and the collision replay;
    `waste_terms` lists those findings (Apply / Dismiss are the ordinary `POST
    …/findings/{id}/{action}`). `return_pct` is the expanded searches' conversion value per unit of cost
    (`basis: value`) — or conversions per unit of cost (`basis: conversions`) when no value is recorded
    — as a percent of the keyword searches'. `verdict`: `none` (no AI Max traffic), `learning` (fewer
    than `rules.compare_min_clicks` clicks in either group), `no_keyword_return`, `ok`, `below` (under
    `rules.min_return_pct`). `skipped`: `notInGoodStanding` or `readRefused`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsAiMax | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
