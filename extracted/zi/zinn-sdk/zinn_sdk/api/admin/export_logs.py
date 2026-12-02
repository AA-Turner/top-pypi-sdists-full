import datetime
from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.export_logs_level import ExportLogsLevel
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    namespace: str | Unset = UNSET,
    pod: str | Unset = UNSET,
    container: str | Unset = UNSET,
    node: str | Unset = UNSET,
    job: str | Unset = UNSET,
    box: str | Unset = UNSET,
    role: str | Unset = UNSET,
    env: str | Unset = UNSET,
    level: ExportLogsLevel | Unset = UNSET,
    contains: str | Unset = UNSET,
    since: datetime.datetime | Unset = UNSET,
    until: datetime.datetime | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["namespace"] = namespace

    params["pod"] = pod

    params["container"] = container

    params["node"] = node

    params["job"] = job

    params["box"] = box

    params["role"] = role

    params["env"] = env

    json_level: str | Unset = UNSET
    if not isinstance(level, Unset):
        json_level = level.value

    params["level"] = json_level

    params["contains"] = contains

    json_since: str | Unset = UNSET
    if not isinstance(since, Unset):
        json_since = since.isoformat()
    params["since"] = json_since

    json_until: str | Unset = UNSET
    if not isinstance(until, Unset):
        json_until = until.isoformat()
    params["until"] = json_until

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/logs/export",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | str | None:
    if response.status_code == 200:
        response_200 = response.text
        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | str]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    namespace: str | Unset = UNSET,
    pod: str | Unset = UNSET,
    container: str | Unset = UNSET,
    node: str | Unset = UNSET,
    job: str | Unset = UNSET,
    box: str | Unset = UNSET,
    role: str | Unset = UNSET,
    env: str | Unset = UNSET,
    level: ExportLogsLevel | Unset = UNSET,
    contains: str | Unset = UNSET,
    since: datetime.datetime | Unset = UNSET,
    until: datetime.datetime | Unset = UNSET,
) -> Response[Error | str]:
    """Download a bounded window of logs (staff).

     The same query, streamed to a file. Requires staff + `ops.logs.read`, and every export is audit-
    logged **before** the stream starts - a generator abandoned half-way would never reach an audit call
    placed at the end.

    **Bounded three ways, because an unbounded export is a denial-of-service against our own cluster**
    (docs/68 section 2.4): a maximum window, a maximum row count, and a per-request chunk size below
    Loki's own `max_entries_limit_per_query` so a single upstream call cannot ask for an unbounded
    response either. The window is walked backwards in chunks and nothing larger than one chunk is ever
    held in memory.

    If the row cap is reached the file ends with an explicit TRUNCATED line. It never ends silently: a
    log file that stops early but looks complete is how an investigation concludes that nothing happened
    after 04:12.

    Args:
        namespace (str | Unset):
        pod (str | Unset):
        container (str | Unset):
        node (str | Unset):
        job (str | Unset):
        box (str | Unset):
        role (str | Unset):
        env (str | Unset):
        level (ExportLogsLevel | Unset):
        contains (str | Unset):
        since (datetime.datetime | Unset):
        until (datetime.datetime | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | str]
    """

    kwargs = _get_kwargs(
        namespace=namespace,
        pod=pod,
        container=container,
        node=node,
        job=job,
        box=box,
        role=role,
        env=env,
        level=level,
        contains=contains,
        since=since,
        until=until,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    namespace: str | Unset = UNSET,
    pod: str | Unset = UNSET,
    container: str | Unset = UNSET,
    node: str | Unset = UNSET,
    job: str | Unset = UNSET,
    box: str | Unset = UNSET,
    role: str | Unset = UNSET,
    env: str | Unset = UNSET,
    level: ExportLogsLevel | Unset = UNSET,
    contains: str | Unset = UNSET,
    since: datetime.datetime | Unset = UNSET,
    until: datetime.datetime | Unset = UNSET,
) -> Error | str | None:
    """Download a bounded window of logs (staff).

     The same query, streamed to a file. Requires staff + `ops.logs.read`, and every export is audit-
    logged **before** the stream starts - a generator abandoned half-way would never reach an audit call
    placed at the end.

    **Bounded three ways, because an unbounded export is a denial-of-service against our own cluster**
    (docs/68 section 2.4): a maximum window, a maximum row count, and a per-request chunk size below
    Loki's own `max_entries_limit_per_query` so a single upstream call cannot ask for an unbounded
    response either. The window is walked backwards in chunks and nothing larger than one chunk is ever
    held in memory.

    If the row cap is reached the file ends with an explicit TRUNCATED line. It never ends silently: a
    log file that stops early but looks complete is how an investigation concludes that nothing happened
    after 04:12.

    Args:
        namespace (str | Unset):
        pod (str | Unset):
        container (str | Unset):
        node (str | Unset):
        job (str | Unset):
        box (str | Unset):
        role (str | Unset):
        env (str | Unset):
        level (ExportLogsLevel | Unset):
        contains (str | Unset):
        since (datetime.datetime | Unset):
        until (datetime.datetime | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | str
    """

    return sync_detailed(
        client=client,
        namespace=namespace,
        pod=pod,
        container=container,
        node=node,
        job=job,
        box=box,
        role=role,
        env=env,
        level=level,
        contains=contains,
        since=since,
        until=until,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    namespace: str | Unset = UNSET,
    pod: str | Unset = UNSET,
    container: str | Unset = UNSET,
    node: str | Unset = UNSET,
    job: str | Unset = UNSET,
    box: str | Unset = UNSET,
    role: str | Unset = UNSET,
    env: str | Unset = UNSET,
    level: ExportLogsLevel | Unset = UNSET,
    contains: str | Unset = UNSET,
    since: datetime.datetime | Unset = UNSET,
    until: datetime.datetime | Unset = UNSET,
) -> Response[Error | str]:
    """Download a bounded window of logs (staff).

     The same query, streamed to a file. Requires staff + `ops.logs.read`, and every export is audit-
    logged **before** the stream starts - a generator abandoned half-way would never reach an audit call
    placed at the end.

    **Bounded three ways, because an unbounded export is a denial-of-service against our own cluster**
    (docs/68 section 2.4): a maximum window, a maximum row count, and a per-request chunk size below
    Loki's own `max_entries_limit_per_query` so a single upstream call cannot ask for an unbounded
    response either. The window is walked backwards in chunks and nothing larger than one chunk is ever
    held in memory.

    If the row cap is reached the file ends with an explicit TRUNCATED line. It never ends silently: a
    log file that stops early but looks complete is how an investigation concludes that nothing happened
    after 04:12.

    Args:
        namespace (str | Unset):
        pod (str | Unset):
        container (str | Unset):
        node (str | Unset):
        job (str | Unset):
        box (str | Unset):
        role (str | Unset):
        env (str | Unset):
        level (ExportLogsLevel | Unset):
        contains (str | Unset):
        since (datetime.datetime | Unset):
        until (datetime.datetime | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | str]
    """

    kwargs = _get_kwargs(
        namespace=namespace,
        pod=pod,
        container=container,
        node=node,
        job=job,
        box=box,
        role=role,
        env=env,
        level=level,
        contains=contains,
        since=since,
        until=until,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    namespace: str | Unset = UNSET,
    pod: str | Unset = UNSET,
    container: str | Unset = UNSET,
    node: str | Unset = UNSET,
    job: str | Unset = UNSET,
    box: str | Unset = UNSET,
    role: str | Unset = UNSET,
    env: str | Unset = UNSET,
    level: ExportLogsLevel | Unset = UNSET,
    contains: str | Unset = UNSET,
    since: datetime.datetime | Unset = UNSET,
    until: datetime.datetime | Unset = UNSET,
) -> Error | str | None:
    """Download a bounded window of logs (staff).

     The same query, streamed to a file. Requires staff + `ops.logs.read`, and every export is audit-
    logged **before** the stream starts - a generator abandoned half-way would never reach an audit call
    placed at the end.

    **Bounded three ways, because an unbounded export is a denial-of-service against our own cluster**
    (docs/68 section 2.4): a maximum window, a maximum row count, and a per-request chunk size below
    Loki's own `max_entries_limit_per_query` so a single upstream call cannot ask for an unbounded
    response either. The window is walked backwards in chunks and nothing larger than one chunk is ever
    held in memory.

    If the row cap is reached the file ends with an explicit TRUNCATED line. It never ends silently: a
    log file that stops early but looks complete is how an investigation concludes that nothing happened
    after 04:12.

    Args:
        namespace (str | Unset):
        pod (str | Unset):
        container (str | Unset):
        node (str | Unset):
        job (str | Unset):
        box (str | Unset):
        role (str | Unset):
        env (str | Unset):
        level (ExportLogsLevel | Unset):
        contains (str | Unset):
        since (datetime.datetime | Unset):
        until (datetime.datetime | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | str
    """

    return (
        await asyncio_detailed(
            client=client,
            namespace=namespace,
            pod=pod,
            container=container,
            node=node,
            job=job,
            box=box,
            role=role,
            env=env,
            level=level,
            contains=contains,
            since=since,
            until=until,
        )
    ).parsed
