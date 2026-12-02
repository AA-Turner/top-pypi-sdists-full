from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_site_apm_traces_response_200 import ListSiteApmTracesResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    transaction: str | Unset = UNSET,
    limit: int | Unset = 20,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["transaction"] = transaction

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/apm/traces".format(
            site_id=quote(str(site_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListSiteApmTracesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListSiteApmTracesResponse200.from_dict(response.json())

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
) -> Response[Error | ListSiteApmTracesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    transaction: str | Unset = UNSET,
    limit: int | Unset = 20,
) -> Response[Error | ListSiteApmTracesResponse200]:
    """List the individual profiled requests kept for a site.

     The sampled requests stored whole, slowest first. A trace is one real request with its function-
    level breakdown attached; the aggregates above carry the honest averages so the sampling cannot
    mislead about typical performance.

    ⛔ Kept for a bounded period (7 days) because a trace with its breakdown is the only row in this
    vertical that accumulates. The ranked tables keep far longer for a fortieth of the storage.

    Requires `sites.view` and the `request_profiling` entitlement.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        transaction (str | Unset):
        limit (int | Unset):  Default: 20.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListSiteApmTracesResponse200]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        transaction=transaction,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    transaction: str | Unset = UNSET,
    limit: int | Unset = 20,
) -> Error | ListSiteApmTracesResponse200 | None:
    """List the individual profiled requests kept for a site.

     The sampled requests stored whole, slowest first. A trace is one real request with its function-
    level breakdown attached; the aggregates above carry the honest averages so the sampling cannot
    mislead about typical performance.

    ⛔ Kept for a bounded period (7 days) because a trace with its breakdown is the only row in this
    vertical that accumulates. The ranked tables keep far longer for a fortieth of the storage.

    Requires `sites.view` and the `request_profiling` entitlement.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        transaction (str | Unset):
        limit (int | Unset):  Default: 20.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListSiteApmTracesResponse200
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        transaction=transaction,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    transaction: str | Unset = UNSET,
    limit: int | Unset = 20,
) -> Response[Error | ListSiteApmTracesResponse200]:
    """List the individual profiled requests kept for a site.

     The sampled requests stored whole, slowest first. A trace is one real request with its function-
    level breakdown attached; the aggregates above carry the honest averages so the sampling cannot
    mislead about typical performance.

    ⛔ Kept for a bounded period (7 days) because a trace with its breakdown is the only row in this
    vertical that accumulates. The ranked tables keep far longer for a fortieth of the storage.

    Requires `sites.view` and the `request_profiling` entitlement.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        transaction (str | Unset):
        limit (int | Unset):  Default: 20.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListSiteApmTracesResponse200]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        transaction=transaction,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    transaction: str | Unset = UNSET,
    limit: int | Unset = 20,
) -> Error | ListSiteApmTracesResponse200 | None:
    """List the individual profiled requests kept for a site.

     The sampled requests stored whole, slowest first. A trace is one real request with its function-
    level breakdown attached; the aggregates above carry the honest averages so the sampling cannot
    mislead about typical performance.

    ⛔ Kept for a bounded period (7 days) because a trace with its breakdown is the only row in this
    vertical that accumulates. The ranked tables keep far longer for a fortieth of the storage.

    Requires `sites.view` and the `request_profiling` entitlement.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        transaction (str | Unset):
        limit (int | Unset):  Default: 20.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListSiteApmTracesResponse200
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            transaction=transaction,
            limit=limit,
        )
    ).parsed
