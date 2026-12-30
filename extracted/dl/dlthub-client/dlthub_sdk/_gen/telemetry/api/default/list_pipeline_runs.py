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
from ...models.list_page_pipeline_run_response import ListPagePipelineRunResponse
from ...models.list_pipeline_runs_order_type_0_item import (
    ListPipelineRunsOrderType0Item,
)
from ...models.list_pipeline_runs_sort_type_0_item import ListPipelineRunsSortType0Item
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
    status: list[PipelineRunStatus] | None | Unset = UNSET,
    pipeline_name: list[str] | None | Unset = UNSET,
    dataset_name: list[str] | None | Unset = UNSET,
    destination_name: list[str] | None | Unset = UNSET,
    job_run_id: list[UUID] | None | Unset = UNSET,
    error_step: list[str] | None | Unset = UNSET,
    min_duration_ms: int | None | Unset = UNSET,
    max_duration_ms: int | None | Unset = UNSET,
    is_empty_run: bool | None | Unset = UNSET,
    sort: list[ListPipelineRunsSortType0Item] | None | Unset = UNSET,
    order: list[ListPipelineRunsOrderType0Item] | None | Unset = UNSET,
    cursor: None | str | Unset = UNSET,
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

    json_status: list[str] | None | Unset
    if isinstance(status, Unset):
        json_status = UNSET
    elif isinstance(status, list):
        json_status = []
        for status_type_0_item_data in status:
            status_type_0_item = status_type_0_item_data.value
            json_status.append(status_type_0_item)

    else:
        json_status = status
    params["status"] = json_status

    json_pipeline_name: list[str] | None | Unset
    if isinstance(pipeline_name, Unset):
        json_pipeline_name = UNSET
    elif isinstance(pipeline_name, list):
        json_pipeline_name = pipeline_name

    else:
        json_pipeline_name = pipeline_name
    params["pipeline_name"] = json_pipeline_name

    json_dataset_name: list[str] | None | Unset
    if isinstance(dataset_name, Unset):
        json_dataset_name = UNSET
    elif isinstance(dataset_name, list):
        json_dataset_name = dataset_name

    else:
        json_dataset_name = dataset_name
    params["dataset_name"] = json_dataset_name

    json_destination_name: list[str] | None | Unset
    if isinstance(destination_name, Unset):
        json_destination_name = UNSET
    elif isinstance(destination_name, list):
        json_destination_name = destination_name

    else:
        json_destination_name = destination_name
    params["destination_name"] = json_destination_name

    json_job_run_id: list[str] | None | Unset
    if isinstance(job_run_id, Unset):
        json_job_run_id = UNSET
    elif isinstance(job_run_id, list):
        json_job_run_id = []
        for job_run_id_type_0_item_data in job_run_id:
            job_run_id_type_0_item = str(job_run_id_type_0_item_data)
            json_job_run_id.append(job_run_id_type_0_item)

    else:
        json_job_run_id = job_run_id
    params["job_run_id"] = json_job_run_id

    json_error_step: list[str] | None | Unset
    if isinstance(error_step, Unset):
        json_error_step = UNSET
    elif isinstance(error_step, list):
        json_error_step = error_step

    else:
        json_error_step = error_step
    params["error_step"] = json_error_step

    json_min_duration_ms: int | None | Unset
    if isinstance(min_duration_ms, Unset):
        json_min_duration_ms = UNSET
    else:
        json_min_duration_ms = min_duration_ms
    params["min_duration_ms"] = json_min_duration_ms

    json_max_duration_ms: int | None | Unset
    if isinstance(max_duration_ms, Unset):
        json_max_duration_ms = UNSET
    else:
        json_max_duration_ms = max_duration_ms
    params["max_duration_ms"] = json_max_duration_ms

    json_is_empty_run: bool | None | Unset
    if isinstance(is_empty_run, Unset):
        json_is_empty_run = UNSET
    else:
        json_is_empty_run = is_empty_run
    params["is_empty_run"] = json_is_empty_run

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

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/telemetry/v1/workspaces/{workspace_id}/pipeline-runs".format(
            workspace_id=quote(str(workspace_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ErrorResponse | ListPagePipelineRunResponse | None:
    if response.status_code == 200:
        response_200 = ListPagePipelineRunResponse.from_dict(response.json())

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
) -> Response[ErrorResponse | ListPagePipelineRunResponse]:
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
    status: list[PipelineRunStatus] | None | Unset = UNSET,
    pipeline_name: list[str] | None | Unset = UNSET,
    dataset_name: list[str] | None | Unset = UNSET,
    destination_name: list[str] | None | Unset = UNSET,
    job_run_id: list[UUID] | None | Unset = UNSET,
    error_step: list[str] | None | Unset = UNSET,
    min_duration_ms: int | None | Unset = UNSET,
    max_duration_ms: int | None | Unset = UNSET,
    is_empty_run: bool | None | Unset = UNSET,
    sort: list[ListPipelineRunsSortType0Item] | None | Unset = UNSET,
    order: list[ListPipelineRunsOrderType0Item] | None | Unset = UNSET,
    cursor: None | str | Unset = UNSET,
) -> Response[ErrorResponse | ListPagePipelineRunResponse]:
    """ListPipelineRuns

    Lists the pipeline runs of a workspace whose `started_at` falls in the time range
    `[start, end)`, newest first by default.

    Search with `q` over the pipeline name, or by exact run id; filter by status,
    pipeline, dataset, destination, job run, error step, duration, or empty run; sort
    with paired `sort` and `order` lists.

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
        q (None | str | Unset): Case-insensitive substring match on `pipeline_name`. A value that
            is a UUID also matches the exact `id`.
        status (list[PipelineRunStatus] | None | Unset): Exact match on `status`. Repeat the
            parameter to match any of several values.
        pipeline_name (list[str] | None | Unset): Exact match on `pipeline_name`. Repeat the
            parameter to match any of several values.
        dataset_name (list[str] | None | Unset): Exact match on `dataset_name`. Repeat the
            parameter to match any of several values.
        destination_name (list[str] | None | Unset): Exact match on `destination_name`. Repeat the
            parameter to match any of several values.
        job_run_id (list[UUID] | None | Unset): Exact match on `job_run_id`. Repeat the parameter
            to match any of several values.
        error_step (list[str] | None | Unset): Exact match on `error_step`. Repeat the parameter
            to match any of several values.
        min_duration_ms (int | None | Unset): Inclusive range over `duration_ms`, given as
            `min_duration_ms` and `max_duration_ms`. Either bound may stand alone.
        max_duration_ms (int | None | Unset): Inclusive range over `duration_ms`, given as
            `min_duration_ms` and `max_duration_ms`. Either bound may stand alone.
        is_empty_run (bool | None | Unset): Match `is_empty_run`. Omit to list both.
        sort (list[ListPipelineRunsSortType0Item] | None | Unset): Keys to sort by, applied in the
            order given. Pairs positionally with `order`, which must have the same number of entries.
        order (list[ListPipelineRunsOrderType0Item] | None | Unset): Sort directions, one per
            `sort` key and in the same order. Required whenever `sort` is supplied.
        cursor (None | str | Unset): Opaque cursor from a previous response's `next_cursor`;
            returns the rows after it under the same `sort` and `order`. Mutually exclusive with
            `offset`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | ListPagePipelineRunResponse]
    """
    kwargs = _get_kwargs(
        workspace_id=workspace_id,
        limit=limit,
        offset=offset,
        start=start,
        end=end,
        timezone=timezone,
        q=q,
        status=status,
        pipeline_name=pipeline_name,
        dataset_name=dataset_name,
        destination_name=destination_name,
        job_run_id=job_run_id,
        error_step=error_step,
        min_duration_ms=min_duration_ms,
        max_duration_ms=max_duration_ms,
        is_empty_run=is_empty_run,
        sort=sort,
        order=order,
        cursor=cursor,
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
    status: list[PipelineRunStatus] | None | Unset = UNSET,
    pipeline_name: list[str] | None | Unset = UNSET,
    dataset_name: list[str] | None | Unset = UNSET,
    destination_name: list[str] | None | Unset = UNSET,
    job_run_id: list[UUID] | None | Unset = UNSET,
    error_step: list[str] | None | Unset = UNSET,
    min_duration_ms: int | None | Unset = UNSET,
    max_duration_ms: int | None | Unset = UNSET,
    is_empty_run: bool | None | Unset = UNSET,
    sort: list[ListPipelineRunsSortType0Item] | None | Unset = UNSET,
    order: list[ListPipelineRunsOrderType0Item] | None | Unset = UNSET,
    cursor: None | str | Unset = UNSET,
) -> ErrorResponse | ListPagePipelineRunResponse | None:
    """ListPipelineRuns

    Lists the pipeline runs of a workspace whose `started_at` falls in the time range
    `[start, end)`, newest first by default.

    Search with `q` over the pipeline name, or by exact run id; filter by status,
    pipeline, dataset, destination, job run, error step, duration, or empty run; sort
    with paired `sort` and `order` lists.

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
        q (None | str | Unset): Case-insensitive substring match on `pipeline_name`. A value that
            is a UUID also matches the exact `id`.
        status (list[PipelineRunStatus] | None | Unset): Exact match on `status`. Repeat the
            parameter to match any of several values.
        pipeline_name (list[str] | None | Unset): Exact match on `pipeline_name`. Repeat the
            parameter to match any of several values.
        dataset_name (list[str] | None | Unset): Exact match on `dataset_name`. Repeat the
            parameter to match any of several values.
        destination_name (list[str] | None | Unset): Exact match on `destination_name`. Repeat the
            parameter to match any of several values.
        job_run_id (list[UUID] | None | Unset): Exact match on `job_run_id`. Repeat the parameter
            to match any of several values.
        error_step (list[str] | None | Unset): Exact match on `error_step`. Repeat the parameter
            to match any of several values.
        min_duration_ms (int | None | Unset): Inclusive range over `duration_ms`, given as
            `min_duration_ms` and `max_duration_ms`. Either bound may stand alone.
        max_duration_ms (int | None | Unset): Inclusive range over `duration_ms`, given as
            `min_duration_ms` and `max_duration_ms`. Either bound may stand alone.
        is_empty_run (bool | None | Unset): Match `is_empty_run`. Omit to list both.
        sort (list[ListPipelineRunsSortType0Item] | None | Unset): Keys to sort by, applied in the
            order given. Pairs positionally with `order`, which must have the same number of entries.
        order (list[ListPipelineRunsOrderType0Item] | None | Unset): Sort directions, one per
            `sort` key and in the same order. Required whenever `sort` is supplied.
        cursor (None | str | Unset): Opaque cursor from a previous response's `next_cursor`;
            returns the rows after it under the same `sort` and `order`. Mutually exclusive with
            `offset`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | ListPagePipelineRunResponse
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
        status=status,
        pipeline_name=pipeline_name,
        dataset_name=dataset_name,
        destination_name=destination_name,
        job_run_id=job_run_id,
        error_step=error_step,
        min_duration_ms=min_duration_ms,
        max_duration_ms=max_duration_ms,
        is_empty_run=is_empty_run,
        sort=sort,
        order=order,
        cursor=cursor,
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
    status: list[PipelineRunStatus] | None | Unset = UNSET,
    pipeline_name: list[str] | None | Unset = UNSET,
    dataset_name: list[str] | None | Unset = UNSET,
    destination_name: list[str] | None | Unset = UNSET,
    job_run_id: list[UUID] | None | Unset = UNSET,
    error_step: list[str] | None | Unset = UNSET,
    min_duration_ms: int | None | Unset = UNSET,
    max_duration_ms: int | None | Unset = UNSET,
    is_empty_run: bool | None | Unset = UNSET,
    sort: list[ListPipelineRunsSortType0Item] | None | Unset = UNSET,
    order: list[ListPipelineRunsOrderType0Item] | None | Unset = UNSET,
    cursor: None | str | Unset = UNSET,
) -> Response[ErrorResponse | ListPagePipelineRunResponse]:
    """ListPipelineRuns

    Lists the pipeline runs of a workspace whose `started_at` falls in the time range
    `[start, end)`, newest first by default.

    Search with `q` over the pipeline name, or by exact run id; filter by status,
    pipeline, dataset, destination, job run, error step, duration, or empty run; sort
    with paired `sort` and `order` lists.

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
        q (None | str | Unset): Case-insensitive substring match on `pipeline_name`. A value that
            is a UUID also matches the exact `id`.
        status (list[PipelineRunStatus] | None | Unset): Exact match on `status`. Repeat the
            parameter to match any of several values.
        pipeline_name (list[str] | None | Unset): Exact match on `pipeline_name`. Repeat the
            parameter to match any of several values.
        dataset_name (list[str] | None | Unset): Exact match on `dataset_name`. Repeat the
            parameter to match any of several values.
        destination_name (list[str] | None | Unset): Exact match on `destination_name`. Repeat the
            parameter to match any of several values.
        job_run_id (list[UUID] | None | Unset): Exact match on `job_run_id`. Repeat the parameter
            to match any of several values.
        error_step (list[str] | None | Unset): Exact match on `error_step`. Repeat the parameter
            to match any of several values.
        min_duration_ms (int | None | Unset): Inclusive range over `duration_ms`, given as
            `min_duration_ms` and `max_duration_ms`. Either bound may stand alone.
        max_duration_ms (int | None | Unset): Inclusive range over `duration_ms`, given as
            `min_duration_ms` and `max_duration_ms`. Either bound may stand alone.
        is_empty_run (bool | None | Unset): Match `is_empty_run`. Omit to list both.
        sort (list[ListPipelineRunsSortType0Item] | None | Unset): Keys to sort by, applied in the
            order given. Pairs positionally with `order`, which must have the same number of entries.
        order (list[ListPipelineRunsOrderType0Item] | None | Unset): Sort directions, one per
            `sort` key and in the same order. Required whenever `sort` is supplied.
        cursor (None | str | Unset): Opaque cursor from a previous response's `next_cursor`;
            returns the rows after it under the same `sort` and `order`. Mutually exclusive with
            `offset`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | ListPagePipelineRunResponse]
    """
    kwargs = _get_kwargs(
        workspace_id=workspace_id,
        limit=limit,
        offset=offset,
        start=start,
        end=end,
        timezone=timezone,
        q=q,
        status=status,
        pipeline_name=pipeline_name,
        dataset_name=dataset_name,
        destination_name=destination_name,
        job_run_id=job_run_id,
        error_step=error_step,
        min_duration_ms=min_duration_ms,
        max_duration_ms=max_duration_ms,
        is_empty_run=is_empty_run,
        sort=sort,
        order=order,
        cursor=cursor,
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
    status: list[PipelineRunStatus] | None | Unset = UNSET,
    pipeline_name: list[str] | None | Unset = UNSET,
    dataset_name: list[str] | None | Unset = UNSET,
    destination_name: list[str] | None | Unset = UNSET,
    job_run_id: list[UUID] | None | Unset = UNSET,
    error_step: list[str] | None | Unset = UNSET,
    min_duration_ms: int | None | Unset = UNSET,
    max_duration_ms: int | None | Unset = UNSET,
    is_empty_run: bool | None | Unset = UNSET,
    sort: list[ListPipelineRunsSortType0Item] | None | Unset = UNSET,
    order: list[ListPipelineRunsOrderType0Item] | None | Unset = UNSET,
    cursor: None | str | Unset = UNSET,
) -> ErrorResponse | ListPagePipelineRunResponse | None:
    """ListPipelineRuns

    Lists the pipeline runs of a workspace whose `started_at` falls in the time range
    `[start, end)`, newest first by default.

    Search with `q` over the pipeline name, or by exact run id; filter by status,
    pipeline, dataset, destination, job run, error step, duration, or empty run; sort
    with paired `sort` and `order` lists.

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
        q (None | str | Unset): Case-insensitive substring match on `pipeline_name`. A value that
            is a UUID also matches the exact `id`.
        status (list[PipelineRunStatus] | None | Unset): Exact match on `status`. Repeat the
            parameter to match any of several values.
        pipeline_name (list[str] | None | Unset): Exact match on `pipeline_name`. Repeat the
            parameter to match any of several values.
        dataset_name (list[str] | None | Unset): Exact match on `dataset_name`. Repeat the
            parameter to match any of several values.
        destination_name (list[str] | None | Unset): Exact match on `destination_name`. Repeat the
            parameter to match any of several values.
        job_run_id (list[UUID] | None | Unset): Exact match on `job_run_id`. Repeat the parameter
            to match any of several values.
        error_step (list[str] | None | Unset): Exact match on `error_step`. Repeat the parameter
            to match any of several values.
        min_duration_ms (int | None | Unset): Inclusive range over `duration_ms`, given as
            `min_duration_ms` and `max_duration_ms`. Either bound may stand alone.
        max_duration_ms (int | None | Unset): Inclusive range over `duration_ms`, given as
            `min_duration_ms` and `max_duration_ms`. Either bound may stand alone.
        is_empty_run (bool | None | Unset): Match `is_empty_run`. Omit to list both.
        sort (list[ListPipelineRunsSortType0Item] | None | Unset): Keys to sort by, applied in the
            order given. Pairs positionally with `order`, which must have the same number of entries.
        order (list[ListPipelineRunsOrderType0Item] | None | Unset): Sort directions, one per
            `sort` key and in the same order. Required whenever `sort` is supplied.
        cursor (None | str | Unset): Opaque cursor from a previous response's `next_cursor`;
            returns the rows after it under the same `sort` and `order`. Mutually exclusive with
            `offset`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | ListPagePipelineRunResponse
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
            status=status,
            pipeline_name=pipeline_name,
            dataset_name=dataset_name,
            destination_name=destination_name,
            job_run_id=job_run_id,
            error_step=error_step,
            min_duration_ms=min_duration_ms,
            max_duration_ms=max_duration_ms,
            is_empty_run=is_empty_run,
            sort=sort,
            order=order,
            cursor=cursor,
        )
    ).parsed
