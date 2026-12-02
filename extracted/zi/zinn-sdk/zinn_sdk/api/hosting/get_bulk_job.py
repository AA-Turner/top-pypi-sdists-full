from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.bulk_job_detail import BulkJobDetail
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    bulk_job_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/bulk-jobs/{bulk_job_id}".format(
            bulk_job_id=quote(str(bulk_job_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> BulkJobDetail | Error | None:
    if response.status_code == 200:
        response_200 = BulkJobDetail.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[BulkJobDetail | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    bulk_job_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[BulkJobDetail | Error]:
    """One bulk job and its per-site report.

     ⭐ The per-site rows are the feature. A job that reported only a count could not answer *"which of my
    sites missed it, and why?"*, and a bulk action whose failures are invisible is worse than none,
    because it is believed.

    A cheap database read, polled while a job is in flight, so it never describes a workflow and never
    calls a hosting adapter. Requires `sites.view`.

    Args:
        bulk_job_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkJobDetail | Error]
    """

    kwargs = _get_kwargs(
        bulk_job_id=bulk_job_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    bulk_job_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> BulkJobDetail | Error | None:
    """One bulk job and its per-site report.

     ⭐ The per-site rows are the feature. A job that reported only a count could not answer *"which of my
    sites missed it, and why?"*, and a bulk action whose failures are invisible is worse than none,
    because it is believed.

    A cheap database read, polled while a job is in flight, so it never describes a workflow and never
    calls a hosting adapter. Requires `sites.view`.

    Args:
        bulk_job_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkJobDetail | Error
    """

    return sync_detailed(
        bulk_job_id=bulk_job_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    bulk_job_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[BulkJobDetail | Error]:
    """One bulk job and its per-site report.

     ⭐ The per-site rows are the feature. A job that reported only a count could not answer *"which of my
    sites missed it, and why?"*, and a bulk action whose failures are invisible is worse than none,
    because it is believed.

    A cheap database read, polled while a job is in flight, so it never describes a workflow and never
    calls a hosting adapter. Requires `sites.view`.

    Args:
        bulk_job_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkJobDetail | Error]
    """

    kwargs = _get_kwargs(
        bulk_job_id=bulk_job_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    bulk_job_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> BulkJobDetail | Error | None:
    """One bulk job and its per-site report.

     ⭐ The per-site rows are the feature. A job that reported only a count could not answer *"which of my
    sites missed it, and why?"*, and a bulk action whose failures are invisible is worse than none,
    because it is believed.

    A cheap database read, polled while a job is in flight, so it never describes a workflow and never
    calls a hosting adapter. Requires `sites.view`.

    Args:
        bulk_job_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkJobDetail | Error
    """

    return (
        await asyncio_detailed(
            bulk_job_id=bulk_job_id,
            client=client,
        )
    ).parsed
