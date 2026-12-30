# Python internals
import datetime
from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

# Other libraries
import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_response import ErrorResponse
from ...models.list_dataset_stats_order_type_0_item import (
    ListDatasetStatsOrderType0Item,
)
from ...models.list_dataset_stats_sort_type_0_item import ListDatasetStatsSortType0Item
from ...models.list_page_dataset_stats_response import ListPageDatasetStatsResponse
from ...models.pipeline_run_status import PipelineRunStatus
from ...types import UNSET, Response, Unset


def _get_kwargs(
    workspace_id: UUID,
    *,
    limit: int | Unset = 100,
    offset: int | Unset = 0,
    start: datetime.datetime | None | Unset = UNSET,
    end: datetime.datetime | None | Unset = UNSET,
    timezone: str | Unset = "UTC",
    q: None | str | Unset = UNSET,
    dataset_name: list[str] | None | Unset = UNSET,
    latest_status: list[PipelineRunStatus] | None | Unset = UNSET,
    latest_destination_name: list[str] | None | Unset = UNSET,
    sort: list[ListDatasetStatsSortType0Item] | None | Unset = UNSET,
    order: list[ListDatasetStatsOrderType0Item] | None | Unset = UNSET,
    cursor: None | str | Unset = UNSET,
    recent_pipeline_runs_limit: int | None | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["limit"] = limit

    params["offset"] = offset

    json_start: None | str | Unset
    if isinstance(start, Unset):
        json_start = UNSET
    elif isinstance(start, datetime.datetime):
        json_start = start.isoformat()
    else:
        json_start = start
    params["start"] = json_start

    json_end: None | str | Unset
    if isinstance(end, Unset):
        json_end = UNSET
    elif isinstance(end, datetime.datetime):
        json_end = end.isoformat()
    else:
        json_end = end
    params["end"] = json_end

    params["timezone"] = timezone

    json_q: None | str | Unset
    if isinstance(q, Unset):
        json_q = UNSET
    else:
        json_q = q
    params["q"] = json_q

    json_dataset_name: list[str] | None | Unset
    if isinstance(dataset_name, Unset):
        json_dataset_name = UNSET
    elif isinstance(dataset_name, list):
        json_dataset_name = dataset_name

    else:
        json_dataset_name = dataset_name
    params["dataset_name"] = json_dataset_name

    json_latest_status: list[str] | None | Unset
    if isinstance(latest_status, Unset):
        json_latest_status = UNSET
    elif isinstance(latest_status, list):
        json_latest_status = []
        for latest_status_type_0_item_data in latest_status:
            latest_status_type_0_item = latest_status_type_0_item_data.value
            json_latest_status.append(latest_status_type_0_item)

    else:
        json_latest_status = latest_status
    params["latest_status"] = json_latest_status

    json_latest_destination_name: list[str] | None | Unset
    if isinstance(latest_destination_name, Unset):
        json_latest_destination_name = UNSET
    elif isinstance(latest_destination_name, list):
        json_latest_destination_name = latest_destination_name

    else:
        json_latest_destination_name = latest_destination_name
    params["latest_destination_name"] = json_latest_destination_name

    json_sort: list[str] | None | Unset
    if isinstance(sort, Unset):
        json_sort = UNSET
    elif isinstance(sort, list):
        json_sort = []
        for sort_type_0_item_data in sort:
            sort_type_0_item = sort_type_0_item_data.value
            json_sort.append(sort_type_0_item)

    else:
        json_sort = sort
    params["sort"] = json_sort

    json_order: list[str] | None | Unset
    if isinstance(order, Unset):
        json_order = UNSET
    elif isinstance(order, list):
        json_order = []
        for order_type_0_item_data in order:
            order_type_0_item = order_type_0_item_data.value
            json_order.append(order_type_0_item)

    else:
        json_order = order
    params["order"] = json_order

    json_cursor: None | str | Unset
    if isinstance(cursor, Unset):
        json_cursor = UNSET
    else:
        json_cursor = cursor
    params["cursor"] = json_cursor

    json_recent_pipeline_runs_limit: int | None | Unset
    if isinstance(recent_pipeline_runs_limit, Unset):
        json_recent_pipeline_runs_limit = UNSET
    else:
        json_recent_pipeline_runs_limit = recent_pipeline_runs_limit
    params["recent_pipeline_runs_limit"] = json_recent_pipeline_runs_limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/telemetry/v1/workspaces/{workspace_id}/datasets/-/stats".format(
            workspace_id=quote(str(workspace_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ErrorResponse | ListPageDatasetStatsResponse | None:
    if response.status_code == 200:
        response_200 = ListPageDatasetStatsResponse.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = ErrorResponse.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = ErrorResponse.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = ErrorResponse.from_dict(response.json())

        return response_403

    if response.status_code == 500:
        response_500 = ErrorResponse.from_dict(response.json())

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ErrorResponse | ListPageDatasetStatsResponse]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    workspace_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 100,
    offset: int | Unset = 0,
    start: datetime.datetime | None | Unset = UNSET,
    end: datetime.datetime | None | Unset = UNSET,
    timezone: str | Unset = "UTC",
    q: None | str | Unset = UNSET,
    dataset_name: list[str] | None | Unset = UNSET,
    latest_status: list[PipelineRunStatus] | None | Unset = UNSET,
    latest_destination_name: list[str] | None | Unset = UNSET,
    sort: list[ListDatasetStatsSortType0Item] | None | Unset = UNSET,
    order: list[ListDatasetStatsOrderType0Item] | None | Unset = UNSET,
    cursor: None | str | Unset = UNSET,
    recent_pipeline_runs_limit: int | None | Unset = UNSET,
) -> Response[ErrorResponse | ListPageDatasetStatsResponse]:
    """ListDatasetOverview

    One row per dataset, aggregated over the pipeline runs whose `started_at` falls in the
    time range `[start, end)`. Most recently run first by default.

    Datasets are grouped by name across destinations. Runs without a dataset, for example
    ones that failed before loading, are not counted.

    Search with `q` over the dataset name, filter on what a row displays, and sort
    with paired `sort` and `order` lists. `recent_pipeline_runs_limit` attaches that many of
    each dataset's newest runs in the time range.

    Args:
        workspace_id (UUID):
        limit (int | Unset): Maximum number of items to return. At most 1000. Default: 100.
        offset (int | Unset): Number of items to skip. At most 10000; a list reports its total up
            to 10001, so narrow with filters instead of paging deeper. Default: 0.
        start (datetime.datetime | None | Unset): Lower bound (inclusive) on `started_at`, as a
            naive local time read in `timezone`, e.g. `2026-03-01T00:00:00`. Defaults to 7 days before
            `end`.
        end (datetime.datetime | None | Unset): Upper bound (exclusive) on `started_at`, as a
            naive local time read in `timezone`, e.g. `2026-03-11T00:00:00`. Defaults to now.
        timezone (str | Unset): IANA timezone in which naive datetime bounds are read, e.g.
            `Europe/Berlin`. Default UTC. Default: 'UTC'.
        q (None | str | Unset): Case-insensitive substring match on `dataset_name`.
        dataset_name (list[str] | None | Unset): Exact match on `dataset_name`. Repeat the
            parameter to match any of several values.
        latest_status (list[PipelineRunStatus] | None | Unset): Exact match on `latest_status`.
            Repeat the parameter to match any of several values.
        latest_destination_name (list[str] | None | Unset): Exact match on
            `latest_destination_name`. Repeat the parameter to match any of several values.
        sort (list[ListDatasetStatsSortType0Item] | None | Unset): Keys to sort by, applied in the
            order given. Pairs positionally with `order`, which must have the same number of entries.
        order (list[ListDatasetStatsOrderType0Item] | None | Unset): Sort directions, one per
            `sort` key and in the same order. Required whenever `sort` is supplied.
        cursor (None | str | Unset): Opaque cursor from a previous response's `next_cursor`;
            returns the rows after it under the same `sort` and `order`. Mutually exclusive with
            `offset`.
        recent_pipeline_runs_limit (int | None | Unset): Attach this many of each row's newest
            pipeline runs in the time range.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | ListPageDatasetStatsResponse]
    """
    kwargs = _get_kwargs(
        workspace_id=workspace_id,
        limit=limit,
        offset=offset,
        start=start,
        end=end,
        timezone=timezone,
        q=q,
        dataset_name=dataset_name,
        latest_status=latest_status,
        latest_destination_name=latest_destination_name,
        sort=sort,
        order=order,
        cursor=cursor,
        recent_pipeline_runs_limit=recent_pipeline_runs_limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    workspace_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 100,
    offset: int | Unset = 0,
    start: datetime.datetime | None | Unset = UNSET,
    end: datetime.datetime | None | Unset = UNSET,
    timezone: str | Unset = "UTC",
    q: None | str | Unset = UNSET,
    dataset_name: list[str] | None | Unset = UNSET,
    latest_status: list[PipelineRunStatus] | None | Unset = UNSET,
    latest_destination_name: list[str] | None | Unset = UNSET,
    sort: list[ListDatasetStatsSortType0Item] | None | Unset = UNSET,
    order: list[ListDatasetStatsOrderType0Item] | None | Unset = UNSET,
    cursor: None | str | Unset = UNSET,
    recent_pipeline_runs_limit: int | None | Unset = UNSET,
) -> ErrorResponse | ListPageDatasetStatsResponse | None:
    """ListDatasetOverview

    One row per dataset, aggregated over the pipeline runs whose `started_at` falls in the
    time range `[start, end)`. Most recently run first by default.

    Datasets are grouped by name across destinations. Runs without a dataset, for example
    ones that failed before loading, are not counted.

    Search with `q` over the dataset name, filter on what a row displays, and sort
    with paired `sort` and `order` lists. `recent_pipeline_runs_limit` attaches that many of
    each dataset's newest runs in the time range.

    Args:
        workspace_id (UUID):
        limit (int | Unset): Maximum number of items to return. At most 1000. Default: 100.
        offset (int | Unset): Number of items to skip. At most 10000; a list reports its total up
            to 10001, so narrow with filters instead of paging deeper. Default: 0.
        start (datetime.datetime | None | Unset): Lower bound (inclusive) on `started_at`, as a
            naive local time read in `timezone`, e.g. `2026-03-01T00:00:00`. Defaults to 7 days before
            `end`.
        end (datetime.datetime | None | Unset): Upper bound (exclusive) on `started_at`, as a
            naive local time read in `timezone`, e.g. `2026-03-11T00:00:00`. Defaults to now.
        timezone (str | Unset): IANA timezone in which naive datetime bounds are read, e.g.
            `Europe/Berlin`. Default UTC. Default: 'UTC'.
        q (None | str | Unset): Case-insensitive substring match on `dataset_name`.
        dataset_name (list[str] | None | Unset): Exact match on `dataset_name`. Repeat the
            parameter to match any of several values.
        latest_status (list[PipelineRunStatus] | None | Unset): Exact match on `latest_status`.
            Repeat the parameter to match any of several values.
        latest_destination_name (list[str] | None | Unset): Exact match on
            `latest_destination_name`. Repeat the parameter to match any of several values.
        sort (list[ListDatasetStatsSortType0Item] | None | Unset): Keys to sort by, applied in the
            order given. Pairs positionally with `order`, which must have the same number of entries.
        order (list[ListDatasetStatsOrderType0Item] | None | Unset): Sort directions, one per
            `sort` key and in the same order. Required whenever `sort` is supplied.
        cursor (None | str | Unset): Opaque cursor from a previous response's `next_cursor`;
            returns the rows after it under the same `sort` and `order`. Mutually exclusive with
            `offset`.
        recent_pipeline_runs_limit (int | None | Unset): Attach this many of each row's newest
            pipeline runs in the time range.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | ListPageDatasetStatsResponse
    """
    return sync_detailed(
        workspace_id=workspace_id,
        client=client,
        limit=limit,
        offset=offset,
        start=start,
        end=end,
        timezone=timezone,
        q=q,
        dataset_name=dataset_name,
        latest_status=latest_status,
        latest_destination_name=latest_destination_name,
        sort=sort,
        order=order,
        cursor=cursor,
        recent_pipeline_runs_limit=recent_pipeline_runs_limit,
    ).parsed


async def asyncio_detailed(
    workspace_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 100,
    offset: int | Unset = 0,
    start: datetime.datetime | None | Unset = UNSET,
    end: datetime.datetime | None | Unset = UNSET,
    timezone: str | Unset = "UTC",
    q: None | str | Unset = UNSET,
    dataset_name: list[str] | None | Unset = UNSET,
    latest_status: list[PipelineRunStatus] | None | Unset = UNSET,
    latest_destination_name: list[str] | None | Unset = UNSET,
    sort: list[ListDatasetStatsSortType0Item] | None | Unset = UNSET,
    order: list[ListDatasetStatsOrderType0Item] | None | Unset = UNSET,
    cursor: None | str | Unset = UNSET,
    recent_pipeline_runs_limit: int | None | Unset = UNSET,
) -> Response[ErrorResponse | ListPageDatasetStatsResponse]:
    """ListDatasetOverview

    One row per dataset, aggregated over the pipeline runs whose `started_at` falls in the
    time range `[start, end)`. Most recently run first by default.

    Datasets are grouped by name across destinations. Runs without a dataset, for example
    ones that failed before loading, are not counted.

    Search with `q` over the dataset name, filter on what a row displays, and sort
    with paired `sort` and `order` lists. `recent_pipeline_runs_limit` attaches that many of
    each dataset's newest runs in the time range.

    Args:
        workspace_id (UUID):
        limit (int | Unset): Maximum number of items to return. At most 1000. Default: 100.
        offset (int | Unset): Number of items to skip. At most 10000; a list reports its total up
            to 10001, so narrow with filters instead of paging deeper. Default: 0.
        start (datetime.datetime | None | Unset): Lower bound (inclusive) on `started_at`, as a
            naive local time read in `timezone`, e.g. `2026-03-01T00:00:00`. Defaults to 7 days before
            `end`.
        end (datetime.datetime | None | Unset): Upper bound (exclusive) on `started_at`, as a
            naive local time read in `timezone`, e.g. `2026-03-11T00:00:00`. Defaults to now.
        timezone (str | Unset): IANA timezone in which naive datetime bounds are read, e.g.
            `Europe/Berlin`. Default UTC. Default: 'UTC'.
        q (None | str | Unset): Case-insensitive substring match on `dataset_name`.
        dataset_name (list[str] | None | Unset): Exact match on `dataset_name`. Repeat the
            parameter to match any of several values.
        latest_status (list[PipelineRunStatus] | None | Unset): Exact match on `latest_status`.
            Repeat the parameter to match any of several values.
        latest_destination_name (list[str] | None | Unset): Exact match on
            `latest_destination_name`. Repeat the parameter to match any of several values.
        sort (list[ListDatasetStatsSortType0Item] | None | Unset): Keys to sort by, applied in the
            order given. Pairs positionally with `order`, which must have the same number of entries.
        order (list[ListDatasetStatsOrderType0Item] | None | Unset): Sort directions, one per
            `sort` key and in the same order. Required whenever `sort` is supplied.
        cursor (None | str | Unset): Opaque cursor from a previous response's `next_cursor`;
            returns the rows after it under the same `sort` and `order`. Mutually exclusive with
            `offset`.
        recent_pipeline_runs_limit (int | None | Unset): Attach this many of each row's newest
            pipeline runs in the time range.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | ListPageDatasetStatsResponse]
    """
    kwargs = _get_kwargs(
        workspace_id=workspace_id,
        limit=limit,
        offset=offset,
        start=start,
        end=end,
        timezone=timezone,
        q=q,
        dataset_name=dataset_name,
        latest_status=latest_status,
        latest_destination_name=latest_destination_name,
        sort=sort,
        order=order,
        cursor=cursor,
        recent_pipeline_runs_limit=recent_pipeline_runs_limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    workspace_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 100,
    offset: int | Unset = 0,
    start: datetime.datetime | None | Unset = UNSET,
    end: datetime.datetime | None | Unset = UNSET,
    timezone: str | Unset = "UTC",
    q: None | str | Unset = UNSET,
    dataset_name: list[str] | None | Unset = UNSET,
    latest_status: list[PipelineRunStatus] | None | Unset = UNSET,
    latest_destination_name: list[str] | None | Unset = UNSET,
    sort: list[ListDatasetStatsSortType0Item] | None | Unset = UNSET,
    order: list[ListDatasetStatsOrderType0Item] | None | Unset = UNSET,
    cursor: None | str | Unset = UNSET,
    recent_pipeline_runs_limit: int | None | Unset = UNSET,
) -> ErrorResponse | ListPageDatasetStatsResponse | None:
    """ListDatasetOverview

    One row per dataset, aggregated over the pipeline runs whose `started_at` falls in the
    time range `[start, end)`. Most recently run first by default.

    Datasets are grouped by name across destinations. Runs without a dataset, for example
    ones that failed before loading, are not counted.

    Search with `q` over the dataset name, filter on what a row displays, and sort
    with paired `sort` and `order` lists. `recent_pipeline_runs_limit` attaches that many of
    each dataset's newest runs in the time range.

    Args:
        workspace_id (UUID):
        limit (int | Unset): Maximum number of items to return. At most 1000. Default: 100.
        offset (int | Unset): Number of items to skip. At most 10000; a list reports its total up
            to 10001, so narrow with filters instead of paging deeper. Default: 0.
        start (datetime.datetime | None | Unset): Lower bound (inclusive) on `started_at`, as a
            naive local time read in `timezone`, e.g. `2026-03-01T00:00:00`. Defaults to 7 days before
            `end`.
        end (datetime.datetime | None | Unset): Upper bound (exclusive) on `started_at`, as a
            naive local time read in `timezone`, e.g. `2026-03-11T00:00:00`. Defaults to now.
        timezone (str | Unset): IANA timezone in which naive datetime bounds are read, e.g.
            `Europe/Berlin`. Default UTC. Default: 'UTC'.
        q (None | str | Unset): Case-insensitive substring match on `dataset_name`.
        dataset_name (list[str] | None | Unset): Exact match on `dataset_name`. Repeat the
            parameter to match any of several values.
        latest_status (list[PipelineRunStatus] | None | Unset): Exact match on `latest_status`.
            Repeat the parameter to match any of several values.
        latest_destination_name (list[str] | None | Unset): Exact match on
            `latest_destination_name`. Repeat the parameter to match any of several values.
        sort (list[ListDatasetStatsSortType0Item] | None | Unset): Keys to sort by, applied in the
            order given. Pairs positionally with `order`, which must have the same number of entries.
        order (list[ListDatasetStatsOrderType0Item] | None | Unset): Sort directions, one per
            `sort` key and in the same order. Required whenever `sort` is supplied.
        cursor (None | str | Unset): Opaque cursor from a previous response's `next_cursor`;
            returns the rows after it under the same `sort` and `order`. Mutually exclusive with
            `offset`.
        recent_pipeline_runs_limit (int | None | Unset): Attach this many of each row's newest
            pipeline runs in the time range.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | ListPageDatasetStatsResponse
    """
    return (
        await asyncio_detailed(
            workspace_id=workspace_id,
            client=client,
            limit=limit,
            offset=offset,
            start=start,
            end=end,
            timezone=timezone,
            q=q,
            dataset_name=dataset_name,
            latest_status=latest_status,
            latest_destination_name=latest_destination_name,
            sort=sort,
            order=order,
            cursor=cursor,
            recent_pipeline_runs_limit=recent_pipeline_runs_limit,
        )
    ).parsed
