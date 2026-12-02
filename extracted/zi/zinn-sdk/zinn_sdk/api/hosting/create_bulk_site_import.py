from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.bulk_job import BulkJob
from ...models.bulk_site_import_request import BulkSiteImportRequest
from ...models.bulk_site_import_upload import BulkSiteImportUpload
from ...models.error import Error
from ...types import UNSET, Response


def _get_kwargs(
    *,
    body: BulkSiteImportRequest | BulkSiteImportUpload | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/bulk-site-imports",
    }

    if isinstance(body, BulkSiteImportRequest):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/json"
    if isinstance(body, BulkSiteImportUpload):
        _kwargs["files"] = body.to_multipart()

        headers["Content-Type"] = "multipart/form-data; boundary=+++"

    _kwargs["headers"] = headers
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
    *,
    client: AuthenticatedClient | Client,
    body: BulkSiteImportRequest | BulkSiteImportUpload | Unset = UNSET,
) -> Response[BulkJob | Error]:
    """Add many sites — one per valid row of a file.

     Re-checks the file exactly as the preview does and enrols every VALID row as an item of a
    `site_create` bulk job; invalid rows are left out (the preview named them). Each row is then created
    through the same path as `POST /v1/sites`, so the site-slot quota, plan allowances and hostname
    rules apply per row. Refused with a `422` before anything is written when no row is valid or the
    file cannot be read; rows past the plan's room are flagged by the check and not enrolled. One
    durable job with bounded concurrency and no row cap: the bound is the quota. Follow progress with
    `GET /v1/bulk-jobs/{bulkJobId}`. Requires `sites.create`.

    Args:
        body (BulkSiteImportRequest):
        body (BulkSiteImportUpload):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkJob | Error]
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
    body: BulkSiteImportRequest | BulkSiteImportUpload | Unset = UNSET,
) -> BulkJob | Error | None:
    """Add many sites — one per valid row of a file.

     Re-checks the file exactly as the preview does and enrols every VALID row as an item of a
    `site_create` bulk job; invalid rows are left out (the preview named them). Each row is then created
    through the same path as `POST /v1/sites`, so the site-slot quota, plan allowances and hostname
    rules apply per row. Refused with a `422` before anything is written when no row is valid or the
    file cannot be read; rows past the plan's room are flagged by the check and not enrolled. One
    durable job with bounded concurrency and no row cap: the bound is the quota. Follow progress with
    `GET /v1/bulk-jobs/{bulkJobId}`. Requires `sites.create`.

    Args:
        body (BulkSiteImportRequest):
        body (BulkSiteImportUpload):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkJob | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: BulkSiteImportRequest | BulkSiteImportUpload | Unset = UNSET,
) -> Response[BulkJob | Error]:
    """Add many sites — one per valid row of a file.

     Re-checks the file exactly as the preview does and enrols every VALID row as an item of a
    `site_create` bulk job; invalid rows are left out (the preview named them). Each row is then created
    through the same path as `POST /v1/sites`, so the site-slot quota, plan allowances and hostname
    rules apply per row. Refused with a `422` before anything is written when no row is valid or the
    file cannot be read; rows past the plan's room are flagged by the check and not enrolled. One
    durable job with bounded concurrency and no row cap: the bound is the quota. Follow progress with
    `GET /v1/bulk-jobs/{bulkJobId}`. Requires `sites.create`.

    Args:
        body (BulkSiteImportRequest):
        body (BulkSiteImportUpload):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkJob | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: BulkSiteImportRequest | BulkSiteImportUpload | Unset = UNSET,
) -> BulkJob | Error | None:
    """Add many sites — one per valid row of a file.

     Re-checks the file exactly as the preview does and enrols every VALID row as an item of a
    `site_create` bulk job; invalid rows are left out (the preview named them). Each row is then created
    through the same path as `POST /v1/sites`, so the site-slot quota, plan allowances and hostname
    rules apply per row. Refused with a `422` before anything is written when no row is valid or the
    file cannot be read; rows past the plan's room are flagged by the check and not enrolled. One
    durable job with bounded concurrency and no row cap: the bound is the quota. Follow progress with
    `GET /v1/bulk-jobs/{bulkJobId}`. Requires `sites.create`.

    Args:
        body (BulkSiteImportRequest):
        body (BulkSiteImportUpload):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkJob | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
