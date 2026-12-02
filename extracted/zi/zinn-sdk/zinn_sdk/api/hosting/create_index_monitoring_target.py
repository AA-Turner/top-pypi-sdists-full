from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.index_monitoring_target import IndexMonitoringTarget
from ...models.index_monitoring_target_create import IndexMonitoringTargetCreate
from ...types import Response


def _get_kwargs(
    *,
    body: IndexMonitoringTargetCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/index-monitoring",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | IndexMonitoringTarget | None:
    if response.status_code == 201:
        response_201 = IndexMonitoringTarget.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | IndexMonitoringTarget]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: IndexMonitoringTargetCreate,
) -> Response[Error | IndexMonitoringTarget]:
    """Monitor another page, or a whole site hosted elsewhere.

     Creates one monitored target. `kind` decides which product and therefore which allowance it
    consumes, and the two are **not** interchangeable: a `section` needs a `path` and consumes
    `indexing_targets`; an `external_site` takes no `path` and consumes `external_index_sites`.

    Does **not** check the target. The next scheduled sweep does, on this account's normal cadence — so
    creating a target costs nothing, and a typo costs nothing.

    Answers `409` when the same page is already monitored, rather than succeeding silently: a duplicate
    would consume a second allowance slot and a second check every day for the same answer.

    Answers `422` with `ALLOWANCE_EXCEEDED` when the relevant allowance is full, carrying the limit in
    `details` and naming the add-on that raises it.

    Args:
        body (IndexMonitoringTargetCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | IndexMonitoringTarget]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: IndexMonitoringTargetCreate,
) -> Error | IndexMonitoringTarget | None:
    """Monitor another page, or a whole site hosted elsewhere.

     Creates one monitored target. `kind` decides which product and therefore which allowance it
    consumes, and the two are **not** interchangeable: a `section` needs a `path` and consumes
    `indexing_targets`; an `external_site` takes no `path` and consumes `external_index_sites`.

    Does **not** check the target. The next scheduled sweep does, on this account's normal cadence — so
    creating a target costs nothing, and a typo costs nothing.

    Answers `409` when the same page is already monitored, rather than succeeding silently: a duplicate
    would consume a second allowance slot and a second check every day for the same answer.

    Answers `422` with `ALLOWANCE_EXCEEDED` when the relevant allowance is full, carrying the limit in
    `details` and naming the add-on that raises it.

    Args:
        body (IndexMonitoringTargetCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | IndexMonitoringTarget
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: IndexMonitoringTargetCreate,
) -> Response[Error | IndexMonitoringTarget]:
    """Monitor another page, or a whole site hosted elsewhere.

     Creates one monitored target. `kind` decides which product and therefore which allowance it
    consumes, and the two are **not** interchangeable: a `section` needs a `path` and consumes
    `indexing_targets`; an `external_site` takes no `path` and consumes `external_index_sites`.

    Does **not** check the target. The next scheduled sweep does, on this account's normal cadence — so
    creating a target costs nothing, and a typo costs nothing.

    Answers `409` when the same page is already monitored, rather than succeeding silently: a duplicate
    would consume a second allowance slot and a second check every day for the same answer.

    Answers `422` with `ALLOWANCE_EXCEEDED` when the relevant allowance is full, carrying the limit in
    `details` and naming the add-on that raises it.

    Args:
        body (IndexMonitoringTargetCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | IndexMonitoringTarget]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: IndexMonitoringTargetCreate,
) -> Error | IndexMonitoringTarget | None:
    """Monitor another page, or a whole site hosted elsewhere.

     Creates one monitored target. `kind` decides which product and therefore which allowance it
    consumes, and the two are **not** interchangeable: a `section` needs a `path` and consumes
    `indexing_targets`; an `external_site` takes no `path` and consumes `external_index_sites`.

    Does **not** check the target. The next scheduled sweep does, on this account's normal cadence — so
    creating a target costs nothing, and a typo costs nothing.

    Answers `409` when the same page is already monitored, rather than succeeding silently: a duplicate
    would consume a second allowance slot and a second check every day for the same answer.

    Answers `422` with `ALLOWANCE_EXCEEDED` when the relevant allowance is full, carrying the limit in
    `details` and naming the add-on that raises it.

    Args:
        body (IndexMonitoringTargetCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | IndexMonitoringTarget
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
