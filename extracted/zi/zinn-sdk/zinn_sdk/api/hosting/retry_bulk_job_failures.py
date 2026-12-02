from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.bulk_job import BulkJob
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    bulk_job_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/bulk-jobs/{bulk_job_id}/retry-failed".format(
            bulk_job_id=quote(str(bulk_job_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> BulkJob | Error | None:
    if response.status_code == 202:
        response_202 = BulkJob.from_dict(response.json())

        return response_202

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[BulkJob | Error]:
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
) -> Response[BulkJob | Error]:
    """Run a bulk job's failures again.

     Puts the `failed` and `skipped` items back to `pending` and restarts the job's workflow. A skip that
    a retry cannot change (a final answer such as `file_missing`, or a site that cannot do the job, such
    as `no_cdn`) is left as it is: exactly the items whose `retryable` is true are reopened.

    ⭐ `unsupported` items are **not** reopened, and that is deliberate: a platform with no shell will
    not grow one because somebody pressed a button, so a retry that provably does nothing is how a
    control stops being believed.

    A job that is still running is a `409` — the restart reuses the job's own workflow id, so this
    cannot start a second pass over the same rows. A job with nothing left to retry is a `422`. Requires
    `sites.view` plus the operation's own key.

    Args:
        bulk_job_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkJob | Error]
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
) -> BulkJob | Error | None:
    """Run a bulk job's failures again.

     Puts the `failed` and `skipped` items back to `pending` and restarts the job's workflow. A skip that
    a retry cannot change (a final answer such as `file_missing`, or a site that cannot do the job, such
    as `no_cdn`) is left as it is: exactly the items whose `retryable` is true are reopened.

    ⭐ `unsupported` items are **not** reopened, and that is deliberate: a platform with no shell will
    not grow one because somebody pressed a button, so a retry that provably does nothing is how a
    control stops being believed.

    A job that is still running is a `409` — the restart reuses the job's own workflow id, so this
    cannot start a second pass over the same rows. A job with nothing left to retry is a `422`. Requires
    `sites.view` plus the operation's own key.

    Args:
        bulk_job_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkJob | Error
    """

    return sync_detailed(
        bulk_job_id=bulk_job_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    bulk_job_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[BulkJob | Error]:
    """Run a bulk job's failures again.

     Puts the `failed` and `skipped` items back to `pending` and restarts the job's workflow. A skip that
    a retry cannot change (a final answer such as `file_missing`, or a site that cannot do the job, such
    as `no_cdn`) is left as it is: exactly the items whose `retryable` is true are reopened.

    ⭐ `unsupported` items are **not** reopened, and that is deliberate: a platform with no shell will
    not grow one because somebody pressed a button, so a retry that provably does nothing is how a
    control stops being believed.

    A job that is still running is a `409` — the restart reuses the job's own workflow id, so this
    cannot start a second pass over the same rows. A job with nothing left to retry is a `422`. Requires
    `sites.view` plus the operation's own key.

    Args:
        bulk_job_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkJob | Error]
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
) -> BulkJob | Error | None:
    """Run a bulk job's failures again.

     Puts the `failed` and `skipped` items back to `pending` and restarts the job's workflow. A skip that
    a retry cannot change (a final answer such as `file_missing`, or a site that cannot do the job, such
    as `no_cdn`) is left as it is: exactly the items whose `retryable` is true are reopened.

    ⭐ `unsupported` items are **not** reopened, and that is deliberate: a platform with no shell will
    not grow one because somebody pressed a button, so a retry that provably does nothing is how a
    control stops being believed.

    A job that is still running is a `409` — the restart reuses the job's own workflow id, so this
    cannot start a second pass over the same rows. A job with nothing left to retry is a `422`. Requires
    `sites.view` plus the operation's own key.

    Args:
        bulk_job_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkJob | Error
    """

    return (
        await asyncio_detailed(
            bulk_job_id=bulk_job_id,
            client=client,
        )
    ).parsed
