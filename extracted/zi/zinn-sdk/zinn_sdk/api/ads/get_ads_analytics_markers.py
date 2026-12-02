import datetime
from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_ads_analytics_markers_compare import GetAdsAnalyticsMarkersCompare
from ...models.get_ads_analytics_markers_grain import GetAdsAnalyticsMarkersGrain
from ...models.get_ads_analytics_markers_range import GetAdsAnalyticsMarkersRange
from ...models.get_ads_analytics_markers_response_200 import GetAdsAnalyticsMarkersResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    range_: GetAdsAnalyticsMarkersRange | Unset = GetAdsAnalyticsMarkersRange.VALUE_1,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    compare: GetAdsAnalyticsMarkersCompare | Unset = GetAdsAnalyticsMarkersCompare.PREVIOUS,
    grain: GetAdsAnalyticsMarkersGrain | Unset = UNSET,
    network: str | Unset = UNSET,
    connection: str | Unset = UNSET,
    campaign: str | Unset = UNSET,
    country: str | Unset = UNSET,
    device: str | Unset = UNSET,
    offering: str | Unset = UNSET,
    client_query: str | Unset = UNSET,
    currency: str | Unset = UNSET,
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

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/analytics/markers",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetAdsAnalyticsMarkersResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAdsAnalyticsMarkersResponse200.from_dict(response.json())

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
) -> Response[Error | GetAdsAnalyticsMarkersResponse200]:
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
    range_: GetAdsAnalyticsMarkersRange | Unset = GetAdsAnalyticsMarkersRange.VALUE_1,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    compare: GetAdsAnalyticsMarkersCompare | Unset = GetAdsAnalyticsMarkersCompare.PREVIOUS,
    grain: GetAdsAnalyticsMarkersGrain | Unset = UNSET,
    network: str | Unset = UNSET,
    connection: str | Unset = UNSET,
    campaign: str | Unset = UNSET,
    country: str | Unset = UNSET,
    device: str | Unset = UNSET,
    offering: str | Unset = UNSET,
    client_query: str | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> Response[Error | GetAdsAnalyticsMarkersResponse200]:
    """What happened on each day of the chart - the changes made and the anomalies, each anomaly linked to
    the changes before it (za-284).

     Over the same filters as the other analytics reads. Per bucket of the chart's grain: the changes
    APPLIED to an ad account in scope (an undone change too - it happened, then it was taken back),
    split by who made them (`zinn`: the daily audit, the autopilot, Simple mode, the assistant; `you`: a
    person in the dashboard or the customer's own API key), and the changes Google made in the account
    by itself (`google`; `google_breaks` of them broke one of the customer's own rules). `anomalies` are
    the days whose spend or conversions left the account's own pattern of the 14 days before (at least 7
    of them with data): beyond three standard deviations, half the mean and a floor of one unit of the
    currency or two conversions. Today is never judged. Each anomaly counts the changes in the
    `link_days` days up to it (`linked`), and `linked_first_day`..`linked_last_day` is the window `GET
    /v1/ads/analytics/markers/items` lists them in. Changes are account-level: with a campaign, country,
    device or product/site filter they are still the whole account's, and `narrowed` says so. Gated on
    `ads.view` over the organisations the person can view; `org_id` narrows to that organisation and its
    client organisations; no organisation is a 404. Stored rows only, counted in the database. Anomaly
    values are integer micros of the reporting `currency` (conversions in thousandths).

    Args:
        org_id (UUID | Unset):
        range_ (GetAdsAnalyticsMarkersRange | Unset):  Default:
            GetAdsAnalyticsMarkersRange.VALUE_1.
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        compare (GetAdsAnalyticsMarkersCompare | Unset):  Default:
            GetAdsAnalyticsMarkersCompare.PREVIOUS.
        grain (GetAdsAnalyticsMarkersGrain | Unset):
        network (str | Unset):
        connection (str | Unset):
        campaign (str | Unset):
        country (str | Unset):
        device (str | Unset):
        offering (str | Unset):
        client_query (str | Unset):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsAnalyticsMarkersResponse200]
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
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    range_: GetAdsAnalyticsMarkersRange | Unset = GetAdsAnalyticsMarkersRange.VALUE_1,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    compare: GetAdsAnalyticsMarkersCompare | Unset = GetAdsAnalyticsMarkersCompare.PREVIOUS,
    grain: GetAdsAnalyticsMarkersGrain | Unset = UNSET,
    network: str | Unset = UNSET,
    connection: str | Unset = UNSET,
    campaign: str | Unset = UNSET,
    country: str | Unset = UNSET,
    device: str | Unset = UNSET,
    offering: str | Unset = UNSET,
    client_query: str | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> Error | GetAdsAnalyticsMarkersResponse200 | None:
    """What happened on each day of the chart - the changes made and the anomalies, each anomaly linked to
    the changes before it (za-284).

     Over the same filters as the other analytics reads. Per bucket of the chart's grain: the changes
    APPLIED to an ad account in scope (an undone change too - it happened, then it was taken back),
    split by who made them (`zinn`: the daily audit, the autopilot, Simple mode, the assistant; `you`: a
    person in the dashboard or the customer's own API key), and the changes Google made in the account
    by itself (`google`; `google_breaks` of them broke one of the customer's own rules). `anomalies` are
    the days whose spend or conversions left the account's own pattern of the 14 days before (at least 7
    of them with data): beyond three standard deviations, half the mean and a floor of one unit of the
    currency or two conversions. Today is never judged. Each anomaly counts the changes in the
    `link_days` days up to it (`linked`), and `linked_first_day`..`linked_last_day` is the window `GET
    /v1/ads/analytics/markers/items` lists them in. Changes are account-level: with a campaign, country,
    device or product/site filter they are still the whole account's, and `narrowed` says so. Gated on
    `ads.view` over the organisations the person can view; `org_id` narrows to that organisation and its
    client organisations; no organisation is a 404. Stored rows only, counted in the database. Anomaly
    values are integer micros of the reporting `currency` (conversions in thousandths).

    Args:
        org_id (UUID | Unset):
        range_ (GetAdsAnalyticsMarkersRange | Unset):  Default:
            GetAdsAnalyticsMarkersRange.VALUE_1.
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        compare (GetAdsAnalyticsMarkersCompare | Unset):  Default:
            GetAdsAnalyticsMarkersCompare.PREVIOUS.
        grain (GetAdsAnalyticsMarkersGrain | Unset):
        network (str | Unset):
        connection (str | Unset):
        campaign (str | Unset):
        country (str | Unset):
        device (str | Unset):
        offering (str | Unset):
        client_query (str | Unset):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsAnalyticsMarkersResponse200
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
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    range_: GetAdsAnalyticsMarkersRange | Unset = GetAdsAnalyticsMarkersRange.VALUE_1,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    compare: GetAdsAnalyticsMarkersCompare | Unset = GetAdsAnalyticsMarkersCompare.PREVIOUS,
    grain: GetAdsAnalyticsMarkersGrain | Unset = UNSET,
    network: str | Unset = UNSET,
    connection: str | Unset = UNSET,
    campaign: str | Unset = UNSET,
    country: str | Unset = UNSET,
    device: str | Unset = UNSET,
    offering: str | Unset = UNSET,
    client_query: str | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> Response[Error | GetAdsAnalyticsMarkersResponse200]:
    """What happened on each day of the chart - the changes made and the anomalies, each anomaly linked to
    the changes before it (za-284).

     Over the same filters as the other analytics reads. Per bucket of the chart's grain: the changes
    APPLIED to an ad account in scope (an undone change too - it happened, then it was taken back),
    split by who made them (`zinn`: the daily audit, the autopilot, Simple mode, the assistant; `you`: a
    person in the dashboard or the customer's own API key), and the changes Google made in the account
    by itself (`google`; `google_breaks` of them broke one of the customer's own rules). `anomalies` are
    the days whose spend or conversions left the account's own pattern of the 14 days before (at least 7
    of them with data): beyond three standard deviations, half the mean and a floor of one unit of the
    currency or two conversions. Today is never judged. Each anomaly counts the changes in the
    `link_days` days up to it (`linked`), and `linked_first_day`..`linked_last_day` is the window `GET
    /v1/ads/analytics/markers/items` lists them in. Changes are account-level: with a campaign, country,
    device or product/site filter they are still the whole account's, and `narrowed` says so. Gated on
    `ads.view` over the organisations the person can view; `org_id` narrows to that organisation and its
    client organisations; no organisation is a 404. Stored rows only, counted in the database. Anomaly
    values are integer micros of the reporting `currency` (conversions in thousandths).

    Args:
        org_id (UUID | Unset):
        range_ (GetAdsAnalyticsMarkersRange | Unset):  Default:
            GetAdsAnalyticsMarkersRange.VALUE_1.
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        compare (GetAdsAnalyticsMarkersCompare | Unset):  Default:
            GetAdsAnalyticsMarkersCompare.PREVIOUS.
        grain (GetAdsAnalyticsMarkersGrain | Unset):
        network (str | Unset):
        connection (str | Unset):
        campaign (str | Unset):
        country (str | Unset):
        device (str | Unset):
        offering (str | Unset):
        client_query (str | Unset):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsAnalyticsMarkersResponse200]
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
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    range_: GetAdsAnalyticsMarkersRange | Unset = GetAdsAnalyticsMarkersRange.VALUE_1,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    compare: GetAdsAnalyticsMarkersCompare | Unset = GetAdsAnalyticsMarkersCompare.PREVIOUS,
    grain: GetAdsAnalyticsMarkersGrain | Unset = UNSET,
    network: str | Unset = UNSET,
    connection: str | Unset = UNSET,
    campaign: str | Unset = UNSET,
    country: str | Unset = UNSET,
    device: str | Unset = UNSET,
    offering: str | Unset = UNSET,
    client_query: str | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> Error | GetAdsAnalyticsMarkersResponse200 | None:
    """What happened on each day of the chart - the changes made and the anomalies, each anomaly linked to
    the changes before it (za-284).

     Over the same filters as the other analytics reads. Per bucket of the chart's grain: the changes
    APPLIED to an ad account in scope (an undone change too - it happened, then it was taken back),
    split by who made them (`zinn`: the daily audit, the autopilot, Simple mode, the assistant; `you`: a
    person in the dashboard or the customer's own API key), and the changes Google made in the account
    by itself (`google`; `google_breaks` of them broke one of the customer's own rules). `anomalies` are
    the days whose spend or conversions left the account's own pattern of the 14 days before (at least 7
    of them with data): beyond three standard deviations, half the mean and a floor of one unit of the
    currency or two conversions. Today is never judged. Each anomaly counts the changes in the
    `link_days` days up to it (`linked`), and `linked_first_day`..`linked_last_day` is the window `GET
    /v1/ads/analytics/markers/items` lists them in. Changes are account-level: with a campaign, country,
    device or product/site filter they are still the whole account's, and `narrowed` says so. Gated on
    `ads.view` over the organisations the person can view; `org_id` narrows to that organisation and its
    client organisations; no organisation is a 404. Stored rows only, counted in the database. Anomaly
    values are integer micros of the reporting `currency` (conversions in thousandths).

    Args:
        org_id (UUID | Unset):
        range_ (GetAdsAnalyticsMarkersRange | Unset):  Default:
            GetAdsAnalyticsMarkersRange.VALUE_1.
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        compare (GetAdsAnalyticsMarkersCompare | Unset):  Default:
            GetAdsAnalyticsMarkersCompare.PREVIOUS.
        grain (GetAdsAnalyticsMarkersGrain | Unset):
        network (str | Unset):
        connection (str | Unset):
        campaign (str | Unset):
        country (str | Unset):
        device (str | Unset):
        offering (str | Unset):
        client_query (str | Unset):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsAnalyticsMarkersResponse200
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
        )
    ).parsed
