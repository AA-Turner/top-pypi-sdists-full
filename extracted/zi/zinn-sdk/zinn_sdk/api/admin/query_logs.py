import datetime
from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.log_page import LogPage
from ...models.query_logs_level import QueryLogsLevel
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
    level: QueryLogsLevel | Unset = UNSET,
    contains: str | Unset = UNSET,
    since: datetime.datetime | Unset = UNSET,
    until: datetime.datetime | Unset = UNSET,
    limit: int | Unset = 200,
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

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/logs",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | LogPage | None:
    if response.status_code == 200:
        response_200 = LogPage.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | LogPage]:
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
    level: QueryLogsLevel | Unset = UNSET,
    contains: str | Unset = UNSET,
    since: datetime.datetime | Unset = UNSET,
    until: datetime.datetime | Unset = UNSET,
    limit: int | Unset = 200,
) -> Response[Error | LogPage]:
    """Read fleet, worker and platform logs (staff).

     A query surface over the Loki the platform already runs - **not** a second collector (docs/68
    section 2: an independent tail would double storage and produce two disagreeing answers). Requires
    staff + `ops.logs.read`.

    **There is no LogQL parameter and there must never be one.** The caller sends validated fields; the
    engine composes the query. A passthrough is an injection surface and a way to read streams the
    caller was not offered. The composed query is RETURNED so an operator can see what was actually
    asked and open it in Grafana, but it is never accepted as input.

    **Every retrieval is audit-logged - including refusals and empty results.** Log lines can contain
    customer data, so reading them is privileged in the same way `abuse.*` is, and "who looked" must not
    depend on what they found. The audit row records who, which source, which window and which filters;
    never the lines.

    At least one source label is required. A query with no source would read every stream on the
    platform, and is refused rather than defaulted.

    Args:
        namespace (str | Unset):
        pod (str | Unset):
        container (str | Unset):
        node (str | Unset):
        job (str | Unset):
        box (str | Unset):
        role (str | Unset):
        env (str | Unset):
        level (QueryLogsLevel | Unset):
        contains (str | Unset):
        since (datetime.datetime | Unset):
        until (datetime.datetime | Unset):
        limit (int | Unset):  Default: 200.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LogPage]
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
        limit=limit,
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
    level: QueryLogsLevel | Unset = UNSET,
    contains: str | Unset = UNSET,
    since: datetime.datetime | Unset = UNSET,
    until: datetime.datetime | Unset = UNSET,
    limit: int | Unset = 200,
) -> Error | LogPage | None:
    """Read fleet, worker and platform logs (staff).

     A query surface over the Loki the platform already runs - **not** a second collector (docs/68
    section 2: an independent tail would double storage and produce two disagreeing answers). Requires
    staff + `ops.logs.read`.

    **There is no LogQL parameter and there must never be one.** The caller sends validated fields; the
    engine composes the query. A passthrough is an injection surface and a way to read streams the
    caller was not offered. The composed query is RETURNED so an operator can see what was actually
    asked and open it in Grafana, but it is never accepted as input.

    **Every retrieval is audit-logged - including refusals and empty results.** Log lines can contain
    customer data, so reading them is privileged in the same way `abuse.*` is, and "who looked" must not
    depend on what they found. The audit row records who, which source, which window and which filters;
    never the lines.

    At least one source label is required. A query with no source would read every stream on the
    platform, and is refused rather than defaulted.

    Args:
        namespace (str | Unset):
        pod (str | Unset):
        container (str | Unset):
        node (str | Unset):
        job (str | Unset):
        box (str | Unset):
        role (str | Unset):
        env (str | Unset):
        level (QueryLogsLevel | Unset):
        contains (str | Unset):
        since (datetime.datetime | Unset):
        until (datetime.datetime | Unset):
        limit (int | Unset):  Default: 200.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LogPage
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
        limit=limit,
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
    level: QueryLogsLevel | Unset = UNSET,
    contains: str | Unset = UNSET,
    since: datetime.datetime | Unset = UNSET,
    until: datetime.datetime | Unset = UNSET,
    limit: int | Unset = 200,
) -> Response[Error | LogPage]:
    """Read fleet, worker and platform logs (staff).

     A query surface over the Loki the platform already runs - **not** a second collector (docs/68
    section 2: an independent tail would double storage and produce two disagreeing answers). Requires
    staff + `ops.logs.read`.

    **There is no LogQL parameter and there must never be one.** The caller sends validated fields; the
    engine composes the query. A passthrough is an injection surface and a way to read streams the
    caller was not offered. The composed query is RETURNED so an operator can see what was actually
    asked and open it in Grafana, but it is never accepted as input.

    **Every retrieval is audit-logged - including refusals and empty results.** Log lines can contain
    customer data, so reading them is privileged in the same way `abuse.*` is, and "who looked" must not
    depend on what they found. The audit row records who, which source, which window and which filters;
    never the lines.

    At least one source label is required. A query with no source would read every stream on the
    platform, and is refused rather than defaulted.

    Args:
        namespace (str | Unset):
        pod (str | Unset):
        container (str | Unset):
        node (str | Unset):
        job (str | Unset):
        box (str | Unset):
        role (str | Unset):
        env (str | Unset):
        level (QueryLogsLevel | Unset):
        contains (str | Unset):
        since (datetime.datetime | Unset):
        until (datetime.datetime | Unset):
        limit (int | Unset):  Default: 200.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LogPage]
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
        limit=limit,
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
    level: QueryLogsLevel | Unset = UNSET,
    contains: str | Unset = UNSET,
    since: datetime.datetime | Unset = UNSET,
    until: datetime.datetime | Unset = UNSET,
    limit: int | Unset = 200,
) -> Error | LogPage | None:
    """Read fleet, worker and platform logs (staff).

     A query surface over the Loki the platform already runs - **not** a second collector (docs/68
    section 2: an independent tail would double storage and produce two disagreeing answers). Requires
    staff + `ops.logs.read`.

    **There is no LogQL parameter and there must never be one.** The caller sends validated fields; the
    engine composes the query. A passthrough is an injection surface and a way to read streams the
    caller was not offered. The composed query is RETURNED so an operator can see what was actually
    asked and open it in Grafana, but it is never accepted as input.

    **Every retrieval is audit-logged - including refusals and empty results.** Log lines can contain
    customer data, so reading them is privileged in the same way `abuse.*` is, and "who looked" must not
    depend on what they found. The audit row records who, which source, which window and which filters;
    never the lines.

    At least one source label is required. A query with no source would read every stream on the
    platform, and is refused rather than defaulted.

    Args:
        namespace (str | Unset):
        pod (str | Unset):
        container (str | Unset):
        node (str | Unset):
        job (str | Unset):
        box (str | Unset):
        role (str | Unset):
        env (str | Unset):
        level (QueryLogsLevel | Unset):
        contains (str | Unset):
        since (datetime.datetime | Unset):
        until (datetime.datetime | Unset):
        limit (int | Unset):  Default: 200.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LogPage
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
            limit=limit,
        )
    ).parsed
