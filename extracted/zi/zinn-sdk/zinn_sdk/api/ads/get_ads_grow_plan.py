from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_grow_plan import AdsGrowPlan
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/grow".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsGrowPlan | Error | None:
    if response.status_code == 200:
        response_200 = AdsGrowPlan.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdsGrowPlan | Error]:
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
) -> Response[AdsGrowPlan | Error]:
    """The account's operating plan — this week's "Suggestions to grow" and the calendar (za-85).

     Gated on `ads.view`. The week's 3 to 5 ideas for the account, best evidence first — `scale_test` (a
    campaign earning at least the account's ROAS target over 14 days and losing at least 20% of its
    impressions to budget: +50% budget for 14 days, money in integer micros with its ISO currency),
    `country` (converts without its own campaign), `competitor` (a new brand on searches naming it) and
    `experiment` (a 50/50 landing-page test) — and the next 21 days' calendar (seasonal peaks, the
    monthly ad-copy refresh, the quarterly structure review and the account's scheduled reviews due in
    the next 7 days). Read from our own rows — never a network call; the suggestions are written once a
    week by the `zinn-ads-grow` Temporal schedule (docs/1006 §60). Nothing here changes the ad account.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsGrowPlan | Error]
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
) -> AdsGrowPlan | Error | None:
    """The account's operating plan — this week's "Suggestions to grow" and the calendar (za-85).

     Gated on `ads.view`. The week's 3 to 5 ideas for the account, best evidence first — `scale_test` (a
    campaign earning at least the account's ROAS target over 14 days and losing at least 20% of its
    impressions to budget: +50% budget for 14 days, money in integer micros with its ISO currency),
    `country` (converts without its own campaign), `competitor` (a new brand on searches naming it) and
    `experiment` (a 50/50 landing-page test) — and the next 21 days' calendar (seasonal peaks, the
    monthly ad-copy refresh, the quarterly structure review and the account's scheduled reviews due in
    the next 7 days). Read from our own rows — never a network call; the suggestions are written once a
    week by the `zinn-ads-grow` Temporal schedule (docs/1006 §60). Nothing here changes the ad account.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsGrowPlan | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsGrowPlan | Error]:
    """The account's operating plan — this week's "Suggestions to grow" and the calendar (za-85).

     Gated on `ads.view`. The week's 3 to 5 ideas for the account, best evidence first — `scale_test` (a
    campaign earning at least the account's ROAS target over 14 days and losing at least 20% of its
    impressions to budget: +50% budget for 14 days, money in integer micros with its ISO currency),
    `country` (converts without its own campaign), `competitor` (a new brand on searches naming it) and
    `experiment` (a 50/50 landing-page test) — and the next 21 days' calendar (seasonal peaks, the
    monthly ad-copy refresh, the quarterly structure review and the account's scheduled reviews due in
    the next 7 days). Read from our own rows — never a network call; the suggestions are written once a
    week by the `zinn-ads-grow` Temporal schedule (docs/1006 §60). Nothing here changes the ad account.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsGrowPlan | Error]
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
) -> AdsGrowPlan | Error | None:
    """The account's operating plan — this week's "Suggestions to grow" and the calendar (za-85).

     Gated on `ads.view`. The week's 3 to 5 ideas for the account, best evidence first — `scale_test` (a
    campaign earning at least the account's ROAS target over 14 days and losing at least 20% of its
    impressions to budget: +50% budget for 14 days, money in integer micros with its ISO currency),
    `country` (converts without its own campaign), `competitor` (a new brand on searches naming it) and
    `experiment` (a 50/50 landing-page test) — and the next 21 days' calendar (seasonal peaks, the
    monthly ad-copy refresh, the quarterly structure review and the account's scheduled reviews due in
    the next 7 days). Read from our own rows — never a network call; the suggestions are written once a
    week by the `zinn-ads-grow` Temporal schedule (docs/1006 §60). Nothing here changes the ad account.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsGrowPlan | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
