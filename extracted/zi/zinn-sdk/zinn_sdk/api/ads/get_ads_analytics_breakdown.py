import datetime
from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_ads_analytics_breakdown_by import GetAdsAnalyticsBreakdownBy
from ...models.get_ads_analytics_breakdown_compare import GetAdsAnalyticsBreakdownCompare
from ...models.get_ads_analytics_breakdown_grain import GetAdsAnalyticsBreakdownGrain
from ...models.get_ads_analytics_breakdown_range import GetAdsAnalyticsBreakdownRange
from ...models.get_ads_analytics_breakdown_response_200 import GetAdsAnalyticsBreakdownResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    range_: GetAdsAnalyticsBreakdownRange | Unset = GetAdsAnalyticsBreakdownRange.VALUE_1,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    compare: GetAdsAnalyticsBreakdownCompare | Unset = GetAdsAnalyticsBreakdownCompare.PREVIOUS,
    grain: GetAdsAnalyticsBreakdownGrain | Unset = UNSET,
    network: str | Unset = UNSET,
    connection: str | Unset = UNSET,
    campaign: str | Unset = UNSET,
    country: str | Unset = UNSET,
    device: str | Unset = UNSET,
    offering: str | Unset = UNSET,
    client_query: str | Unset = UNSET,
    currency: str | Unset = UNSET,
    by: GetAdsAnalyticsBreakdownBy | Unset = GetAdsAnalyticsBreakdownBy.CAMPAIGN,
    offset: int | Unset = 0,
    limit: int | Unset = 25,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_range_: str | Unset = UNSET
    if not isinstance(range_, Unset):
        json_range_ = range_.value

    params["range"] = json_range_

    json_from_: str | Unset = UNSET
    if not isinstance(from_, Unset):
        json_from_ = from_.isoformat()
    params["from"] = json_from_

    json_to: str | Unset = UNSET
    if not isinstance(to, Unset):
        json_to = to.isoformat()
    params["to"] = json_to

    json_compare: str | Unset = UNSET
    if not isinstance(compare, Unset):
        json_compare = compare.value

    params["compare"] = json_compare

    json_grain: str | Unset = UNSET
    if not isinstance(grain, Unset):
        json_grain = grain.value

    params["grain"] = json_grain

    params["network"] = network

    params["connection"] = connection

    params["campaign"] = campaign

    params["country"] = country

    params["device"] = device

    params["offering"] = offering

    params["client"] = client_query

    params["currency"] = currency

    json_by: str | Unset = UNSET
    if not isinstance(by, Unset):
        json_by = by.value

    params["by"] = json_by

    params["offset"] = offset

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/analytics/breakdown",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetAdsAnalyticsBreakdownResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAdsAnalyticsBreakdownResponse200.from_dict(response.json())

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
) -> Response[Error | GetAdsAnalyticsBreakdownResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    range_: GetAdsAnalyticsBreakdownRange | Unset = GetAdsAnalyticsBreakdownRange.VALUE_1,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    compare: GetAdsAnalyticsBreakdownCompare | Unset = GetAdsAnalyticsBreakdownCompare.PREVIOUS,
    grain: GetAdsAnalyticsBreakdownGrain | Unset = UNSET,
    network: str | Unset = UNSET,
    connection: str | Unset = UNSET,
    campaign: str | Unset = UNSET,
    country: str | Unset = UNSET,
    device: str | Unset = UNSET,
    offering: str | Unset = UNSET,
    client_query: str | Unset = UNSET,
    currency: str | Unset = UNSET,
    by: GetAdsAnalyticsBreakdownBy | Unset = GetAdsAnalyticsBreakdownBy.CAMPAIGN,
    offset: int | Unset = 0,
    limit: int | Unset = 25,
) -> Response[Error | GetAdsAnalyticsBreakdownResponse200]:
    """Zinn® Ads analytics leaderboard by network, account, campaign, country, device or product/site
    (za-280, za-282).

     Rows sorted by spend, paged with `offset` and `limit` (`total` counts every row), each with its
    comparison figures and a spend sparkline. Gated on `ads.view` over the organisations the person can
    view; `org_id` narrows to that organisation and its client organisations. Stored rows only (the
    daily audit's figures), never a network call. Money is integer micros of the reporting `currency`:
    each account's currency is converted at the CURRENT stored rate, named in `fx`; a currency with no
    rate is left out of the blended figures and listed in `unconverted`. Conversions are thousandths;
    ROAS, CTR and conversion rate are basis points; CPA and CPC are micros; a ratio with no denominator
    is null (za-280).

    Args:
        org_id (UUID | Unset):
        range_ (GetAdsAnalyticsBreakdownRange | Unset):  Default:
            GetAdsAnalyticsBreakdownRange.VALUE_1.
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        compare (GetAdsAnalyticsBreakdownCompare | Unset):  Default:
            GetAdsAnalyticsBreakdownCompare.PREVIOUS.
        grain (GetAdsAnalyticsBreakdownGrain | Unset):
        network (str | Unset):
        connection (str | Unset):
        campaign (str | Unset):
        country (str | Unset):
        device (str | Unset):
        offering (str | Unset):
        client_query (str | Unset):
        currency (str | Unset):
        by (GetAdsAnalyticsBreakdownBy | Unset):  Default: GetAdsAnalyticsBreakdownBy.CAMPAIGN.
        offset (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 25.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsAnalyticsBreakdownResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        range_=range_,
        from_=from_,
        to=to,
        compare=compare,
        grain=grain,
        network=network,
        connection=connection,
        campaign=campaign,
        country=country,
        device=device,
        offering=offering,
        client_query=client_query,
        currency=currency,
        by=by,
        offset=offset,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    range_: GetAdsAnalyticsBreakdownRange | Unset = GetAdsAnalyticsBreakdownRange.VALUE_1,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    compare: GetAdsAnalyticsBreakdownCompare | Unset = GetAdsAnalyticsBreakdownCompare.PREVIOUS,
    grain: GetAdsAnalyticsBreakdownGrain | Unset = UNSET,
    network: str | Unset = UNSET,
    connection: str | Unset = UNSET,
    campaign: str | Unset = UNSET,
    country: str | Unset = UNSET,
    device: str | Unset = UNSET,
    offering: str | Unset = UNSET,
    client_query: str | Unset = UNSET,
    currency: str | Unset = UNSET,
    by: GetAdsAnalyticsBreakdownBy | Unset = GetAdsAnalyticsBreakdownBy.CAMPAIGN,
    offset: int | Unset = 0,
    limit: int | Unset = 25,
) -> Error | GetAdsAnalyticsBreakdownResponse200 | None:
    """Zinn® Ads analytics leaderboard by network, account, campaign, country, device or product/site
    (za-280, za-282).

     Rows sorted by spend, paged with `offset` and `limit` (`total` counts every row), each with its
    comparison figures and a spend sparkline. Gated on `ads.view` over the organisations the person can
    view; `org_id` narrows to that organisation and its client organisations. Stored rows only (the
    daily audit's figures), never a network call. Money is integer micros of the reporting `currency`:
    each account's currency is converted at the CURRENT stored rate, named in `fx`; a currency with no
    rate is left out of the blended figures and listed in `unconverted`. Conversions are thousandths;
    ROAS, CTR and conversion rate are basis points; CPA and CPC are micros; a ratio with no denominator
    is null (za-280).

    Args:
        org_id (UUID | Unset):
        range_ (GetAdsAnalyticsBreakdownRange | Unset):  Default:
            GetAdsAnalyticsBreakdownRange.VALUE_1.
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        compare (GetAdsAnalyticsBreakdownCompare | Unset):  Default:
            GetAdsAnalyticsBreakdownCompare.PREVIOUS.
        grain (GetAdsAnalyticsBreakdownGrain | Unset):
        network (str | Unset):
        connection (str | Unset):
        campaign (str | Unset):
        country (str | Unset):
        device (str | Unset):
        offering (str | Unset):
        client_query (str | Unset):
        currency (str | Unset):
        by (GetAdsAnalyticsBreakdownBy | Unset):  Default: GetAdsAnalyticsBreakdownBy.CAMPAIGN.
        offset (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 25.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsAnalyticsBreakdownResponse200
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        range_=range_,
        from_=from_,
        to=to,
        compare=compare,
        grain=grain,
        network=network,
        connection=connection,
        campaign=campaign,
        country=country,
        device=device,
        offering=offering,
        client_query=client_query,
        currency=currency,
        by=by,
        offset=offset,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    range_: GetAdsAnalyticsBreakdownRange | Unset = GetAdsAnalyticsBreakdownRange.VALUE_1,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    compare: GetAdsAnalyticsBreakdownCompare | Unset = GetAdsAnalyticsBreakdownCompare.PREVIOUS,
    grain: GetAdsAnalyticsBreakdownGrain | Unset = UNSET,
    network: str | Unset = UNSET,
    connection: str | Unset = UNSET,
    campaign: str | Unset = UNSET,
    country: str | Unset = UNSET,
    device: str | Unset = UNSET,
    offering: str | Unset = UNSET,
    client_query: str | Unset = UNSET,
    currency: str | Unset = UNSET,
    by: GetAdsAnalyticsBreakdownBy | Unset = GetAdsAnalyticsBreakdownBy.CAMPAIGN,
    offset: int | Unset = 0,
    limit: int | Unset = 25,
) -> Response[Error | GetAdsAnalyticsBreakdownResponse200]:
    """Zinn® Ads analytics leaderboard by network, account, campaign, country, device or product/site
    (za-280, za-282).

     Rows sorted by spend, paged with `offset` and `limit` (`total` counts every row), each with its
    comparison figures and a spend sparkline. Gated on `ads.view` over the organisations the person can
    view; `org_id` narrows to that organisation and its client organisations. Stored rows only (the
    daily audit's figures), never a network call. Money is integer micros of the reporting `currency`:
    each account's currency is converted at the CURRENT stored rate, named in `fx`; a currency with no
    rate is left out of the blended figures and listed in `unconverted`. Conversions are thousandths;
    ROAS, CTR and conversion rate are basis points; CPA and CPC are micros; a ratio with no denominator
    is null (za-280).

    Args:
        org_id (UUID | Unset):
        range_ (GetAdsAnalyticsBreakdownRange | Unset):  Default:
            GetAdsAnalyticsBreakdownRange.VALUE_1.
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        compare (GetAdsAnalyticsBreakdownCompare | Unset):  Default:
            GetAdsAnalyticsBreakdownCompare.PREVIOUS.
        grain (GetAdsAnalyticsBreakdownGrain | Unset):
        network (str | Unset):
        connection (str | Unset):
        campaign (str | Unset):
        country (str | Unset):
        device (str | Unset):
        offering (str | Unset):
        client_query (str | Unset):
        currency (str | Unset):
        by (GetAdsAnalyticsBreakdownBy | Unset):  Default: GetAdsAnalyticsBreakdownBy.CAMPAIGN.
        offset (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 25.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsAnalyticsBreakdownResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        range_=range_,
        from_=from_,
        to=to,
        compare=compare,
        grain=grain,
        network=network,
        connection=connection,
        campaign=campaign,
        country=country,
        device=device,
        offering=offering,
        client_query=client_query,
        currency=currency,
        by=by,
        offset=offset,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    range_: GetAdsAnalyticsBreakdownRange | Unset = GetAdsAnalyticsBreakdownRange.VALUE_1,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    compare: GetAdsAnalyticsBreakdownCompare | Unset = GetAdsAnalyticsBreakdownCompare.PREVIOUS,
    grain: GetAdsAnalyticsBreakdownGrain | Unset = UNSET,
    network: str | Unset = UNSET,
    connection: str | Unset = UNSET,
    campaign: str | Unset = UNSET,
    country: str | Unset = UNSET,
    device: str | Unset = UNSET,
    offering: str | Unset = UNSET,
    client_query: str | Unset = UNSET,
    currency: str | Unset = UNSET,
    by: GetAdsAnalyticsBreakdownBy | Unset = GetAdsAnalyticsBreakdownBy.CAMPAIGN,
    offset: int | Unset = 0,
    limit: int | Unset = 25,
) -> Error | GetAdsAnalyticsBreakdownResponse200 | None:
    """Zinn® Ads analytics leaderboard by network, account, campaign, country, device or product/site
    (za-280, za-282).

     Rows sorted by spend, paged with `offset` and `limit` (`total` counts every row), each with its
    comparison figures and a spend sparkline. Gated on `ads.view` over the organisations the person can
    view; `org_id` narrows to that organisation and its client organisations. Stored rows only (the
    daily audit's figures), never a network call. Money is integer micros of the reporting `currency`:
    each account's currency is converted at the CURRENT stored rate, named in `fx`; a currency with no
    rate is left out of the blended figures and listed in `unconverted`. Conversions are thousandths;
    ROAS, CTR and conversion rate are basis points; CPA and CPC are micros; a ratio with no denominator
    is null (za-280).

    Args:
        org_id (UUID | Unset):
        range_ (GetAdsAnalyticsBreakdownRange | Unset):  Default:
            GetAdsAnalyticsBreakdownRange.VALUE_1.
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        compare (GetAdsAnalyticsBreakdownCompare | Unset):  Default:
            GetAdsAnalyticsBreakdownCompare.PREVIOUS.
        grain (GetAdsAnalyticsBreakdownGrain | Unset):
        network (str | Unset):
        connection (str | Unset):
        campaign (str | Unset):
        country (str | Unset):
        device (str | Unset):
        offering (str | Unset):
        client_query (str | Unset):
        currency (str | Unset):
        by (GetAdsAnalyticsBreakdownBy | Unset):  Default: GetAdsAnalyticsBreakdownBy.CAMPAIGN.
        offset (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 25.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsAnalyticsBreakdownResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            range_=range_,
            from_=from_,
            to=to,
            compare=compare,
            grain=grain,
            network=network,
            connection=connection,
            campaign=campaign,
            country=country,
            device=device,
            offering=offering,
            client_query=client_query,
            currency=currency,
            by=by,
            offset=offset,
            limit=limit,
        )
    ).parsed
