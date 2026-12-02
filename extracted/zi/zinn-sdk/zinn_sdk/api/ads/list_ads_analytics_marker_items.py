import datetime
from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_ads_analytics_marker_items_compare import ListAdsAnalyticsMarkerItemsCompare
from ...models.list_ads_analytics_marker_items_grain import ListAdsAnalyticsMarkerItemsGrain
from ...models.list_ads_analytics_marker_items_range import ListAdsAnalyticsMarkerItemsRange
from ...models.list_ads_analytics_marker_items_response_200 import ListAdsAnalyticsMarkerItemsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    range_: ListAdsAnalyticsMarkerItemsRange | Unset = ListAdsAnalyticsMarkerItemsRange.VALUE_1,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    compare: ListAdsAnalyticsMarkerItemsCompare | Unset = ListAdsAnalyticsMarkerItemsCompare.PREVIOUS,
    grain: ListAdsAnalyticsMarkerItemsGrain | Unset = UNSET,
    network: str | Unset = UNSET,
    connection: str | Unset = UNSET,
    campaign: str | Unset = UNSET,
    country: str | Unset = UNSET,
    device: str | Unset = UNSET,
    offering: str | Unset = UNSET,
    client_query: str | Unset = UNSET,
    currency: str | Unset = UNSET,
    marker_first: datetime.date | Unset = UNSET,
    marker_last: datetime.date | Unset = UNSET,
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

    json_marker_first: str | Unset = UNSET
    if not isinstance(marker_first, Unset):
        json_marker_first = marker_first.isoformat()
    params["marker_first"] = json_marker_first

    json_marker_last: str | Unset = UNSET
    if not isinstance(marker_last, Unset):
        json_marker_last = marker_last.isoformat()
    params["marker_last"] = json_marker_last

    params["offset"] = offset

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/analytics/markers/items",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdsAnalyticsMarkerItemsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdsAnalyticsMarkerItemsResponse200.from_dict(response.json())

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
) -> Response[Error | ListAdsAnalyticsMarkerItemsResponse200]:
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
    range_: ListAdsAnalyticsMarkerItemsRange | Unset = ListAdsAnalyticsMarkerItemsRange.VALUE_1,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    compare: ListAdsAnalyticsMarkerItemsCompare | Unset = ListAdsAnalyticsMarkerItemsCompare.PREVIOUS,
    grain: ListAdsAnalyticsMarkerItemsGrain | Unset = UNSET,
    network: str | Unset = UNSET,
    connection: str | Unset = UNSET,
    campaign: str | Unset = UNSET,
    country: str | Unset = UNSET,
    device: str | Unset = UNSET,
    offering: str | Unset = UNSET,
    client_query: str | Unset = UNSET,
    currency: str | Unset = UNSET,
    marker_first: datetime.date | Unset = UNSET,
    marker_last: datetime.date | Unset = UNSET,
    offset: int | Unset = 0,
    limit: int | Unset = 25,
) -> Response[Error | ListAdsAnalyticsMarkerItemsResponse200]:
    """The changes behind a chart marker, newest first, paged, each with its Undo state (za-284).

     The changes applied (`changes`) and the changes Google made by itself (`google`) in
    `marker_first`..`marker_last` (UTC days; default the screen's window), each list paged by the same
    `offset` and `limit` with its own full `count`. The window must lie inside the screen's window or
    the `link_days` before it (an anomaly's link window), else 422. A change carries `can_undo` while
    its 30-day Undo is open (`POST /v1/ads/changes/{change_id}/undo`); a Google change carries
    `undoable` while its Undo can still be asked for (`POST /v1/ads/connections/{connection_id}/google-
    changes/{change_id}/undo`). Same gate and filters as `GET /v1/ads/analytics/markers`.

    Args:
        org_id (UUID | Unset):
        range_ (ListAdsAnalyticsMarkerItemsRange | Unset):  Default:
            ListAdsAnalyticsMarkerItemsRange.VALUE_1.
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        compare (ListAdsAnalyticsMarkerItemsCompare | Unset):  Default:
            ListAdsAnalyticsMarkerItemsCompare.PREVIOUS.
        grain (ListAdsAnalyticsMarkerItemsGrain | Unset):
        network (str | Unset):
        connection (str | Unset):
        campaign (str | Unset):
        country (str | Unset):
        device (str | Unset):
        offering (str | Unset):
        client_query (str | Unset):
        currency (str | Unset):
        marker_first (datetime.date | Unset):
        marker_last (datetime.date | Unset):
        offset (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 25.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsAnalyticsMarkerItemsResponse200]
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
        marker_first=marker_first,
        marker_last=marker_last,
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
    range_: ListAdsAnalyticsMarkerItemsRange | Unset = ListAdsAnalyticsMarkerItemsRange.VALUE_1,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    compare: ListAdsAnalyticsMarkerItemsCompare | Unset = ListAdsAnalyticsMarkerItemsCompare.PREVIOUS,
    grain: ListAdsAnalyticsMarkerItemsGrain | Unset = UNSET,
    network: str | Unset = UNSET,
    connection: str | Unset = UNSET,
    campaign: str | Unset = UNSET,
    country: str | Unset = UNSET,
    device: str | Unset = UNSET,
    offering: str | Unset = UNSET,
    client_query: str | Unset = UNSET,
    currency: str | Unset = UNSET,
    marker_first: datetime.date | Unset = UNSET,
    marker_last: datetime.date | Unset = UNSET,
    offset: int | Unset = 0,
    limit: int | Unset = 25,
) -> Error | ListAdsAnalyticsMarkerItemsResponse200 | None:
    """The changes behind a chart marker, newest first, paged, each with its Undo state (za-284).

     The changes applied (`changes`) and the changes Google made by itself (`google`) in
    `marker_first`..`marker_last` (UTC days; default the screen's window), each list paged by the same
    `offset` and `limit` with its own full `count`. The window must lie inside the screen's window or
    the `link_days` before it (an anomaly's link window), else 422. A change carries `can_undo` while
    its 30-day Undo is open (`POST /v1/ads/changes/{change_id}/undo`); a Google change carries
    `undoable` while its Undo can still be asked for (`POST /v1/ads/connections/{connection_id}/google-
    changes/{change_id}/undo`). Same gate and filters as `GET /v1/ads/analytics/markers`.

    Args:
        org_id (UUID | Unset):
        range_ (ListAdsAnalyticsMarkerItemsRange | Unset):  Default:
            ListAdsAnalyticsMarkerItemsRange.VALUE_1.
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        compare (ListAdsAnalyticsMarkerItemsCompare | Unset):  Default:
            ListAdsAnalyticsMarkerItemsCompare.PREVIOUS.
        grain (ListAdsAnalyticsMarkerItemsGrain | Unset):
        network (str | Unset):
        connection (str | Unset):
        campaign (str | Unset):
        country (str | Unset):
        device (str | Unset):
        offering (str | Unset):
        client_query (str | Unset):
        currency (str | Unset):
        marker_first (datetime.date | Unset):
        marker_last (datetime.date | Unset):
        offset (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 25.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsAnalyticsMarkerItemsResponse200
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
        marker_first=marker_first,
        marker_last=marker_last,
        offset=offset,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    range_: ListAdsAnalyticsMarkerItemsRange | Unset = ListAdsAnalyticsMarkerItemsRange.VALUE_1,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    compare: ListAdsAnalyticsMarkerItemsCompare | Unset = ListAdsAnalyticsMarkerItemsCompare.PREVIOUS,
    grain: ListAdsAnalyticsMarkerItemsGrain | Unset = UNSET,
    network: str | Unset = UNSET,
    connection: str | Unset = UNSET,
    campaign: str | Unset = UNSET,
    country: str | Unset = UNSET,
    device: str | Unset = UNSET,
    offering: str | Unset = UNSET,
    client_query: str | Unset = UNSET,
    currency: str | Unset = UNSET,
    marker_first: datetime.date | Unset = UNSET,
    marker_last: datetime.date | Unset = UNSET,
    offset: int | Unset = 0,
    limit: int | Unset = 25,
) -> Response[Error | ListAdsAnalyticsMarkerItemsResponse200]:
    """The changes behind a chart marker, newest first, paged, each with its Undo state (za-284).

     The changes applied (`changes`) and the changes Google made by itself (`google`) in
    `marker_first`..`marker_last` (UTC days; default the screen's window), each list paged by the same
    `offset` and `limit` with its own full `count`. The window must lie inside the screen's window or
    the `link_days` before it (an anomaly's link window), else 422. A change carries `can_undo` while
    its 30-day Undo is open (`POST /v1/ads/changes/{change_id}/undo`); a Google change carries
    `undoable` while its Undo can still be asked for (`POST /v1/ads/connections/{connection_id}/google-
    changes/{change_id}/undo`). Same gate and filters as `GET /v1/ads/analytics/markers`.

    Args:
        org_id (UUID | Unset):
        range_ (ListAdsAnalyticsMarkerItemsRange | Unset):  Default:
            ListAdsAnalyticsMarkerItemsRange.VALUE_1.
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        compare (ListAdsAnalyticsMarkerItemsCompare | Unset):  Default:
            ListAdsAnalyticsMarkerItemsCompare.PREVIOUS.
        grain (ListAdsAnalyticsMarkerItemsGrain | Unset):
        network (str | Unset):
        connection (str | Unset):
        campaign (str | Unset):
        country (str | Unset):
        device (str | Unset):
        offering (str | Unset):
        client_query (str | Unset):
        currency (str | Unset):
        marker_first (datetime.date | Unset):
        marker_last (datetime.date | Unset):
        offset (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 25.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsAnalyticsMarkerItemsResponse200]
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
        marker_first=marker_first,
        marker_last=marker_last,
        offset=offset,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    range_: ListAdsAnalyticsMarkerItemsRange | Unset = ListAdsAnalyticsMarkerItemsRange.VALUE_1,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    compare: ListAdsAnalyticsMarkerItemsCompare | Unset = ListAdsAnalyticsMarkerItemsCompare.PREVIOUS,
    grain: ListAdsAnalyticsMarkerItemsGrain | Unset = UNSET,
    network: str | Unset = UNSET,
    connection: str | Unset = UNSET,
    campaign: str | Unset = UNSET,
    country: str | Unset = UNSET,
    device: str | Unset = UNSET,
    offering: str | Unset = UNSET,
    client_query: str | Unset = UNSET,
    currency: str | Unset = UNSET,
    marker_first: datetime.date | Unset = UNSET,
    marker_last: datetime.date | Unset = UNSET,
    offset: int | Unset = 0,
    limit: int | Unset = 25,
) -> Error | ListAdsAnalyticsMarkerItemsResponse200 | None:
    """The changes behind a chart marker, newest first, paged, each with its Undo state (za-284).

     The changes applied (`changes`) and the changes Google made by itself (`google`) in
    `marker_first`..`marker_last` (UTC days; default the screen's window), each list paged by the same
    `offset` and `limit` with its own full `count`. The window must lie inside the screen's window or
    the `link_days` before it (an anomaly's link window), else 422. A change carries `can_undo` while
    its 30-day Undo is open (`POST /v1/ads/changes/{change_id}/undo`); a Google change carries
    `undoable` while its Undo can still be asked for (`POST /v1/ads/connections/{connection_id}/google-
    changes/{change_id}/undo`). Same gate and filters as `GET /v1/ads/analytics/markers`.

    Args:
        org_id (UUID | Unset):
        range_ (ListAdsAnalyticsMarkerItemsRange | Unset):  Default:
            ListAdsAnalyticsMarkerItemsRange.VALUE_1.
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        compare (ListAdsAnalyticsMarkerItemsCompare | Unset):  Default:
            ListAdsAnalyticsMarkerItemsCompare.PREVIOUS.
        grain (ListAdsAnalyticsMarkerItemsGrain | Unset):
        network (str | Unset):
        connection (str | Unset):
        campaign (str | Unset):
        country (str | Unset):
        device (str | Unset):
        offering (str | Unset):
        client_query (str | Unset):
        currency (str | Unset):
        marker_first (datetime.date | Unset):
        marker_last (datetime.date | Unset):
        offset (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 25.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsAnalyticsMarkerItemsResponse200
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
            marker_first=marker_first,
            marker_last=marker_last,
            offset=offset,
            limit=limit,
        )
    ).parsed
