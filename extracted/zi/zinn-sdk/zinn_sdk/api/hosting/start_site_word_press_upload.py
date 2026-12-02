from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_word_press_upload import SiteWordPressUpload
from ...models.start_site_word_press_upload_body import StartSiteWordPressUploadBody
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: StartSiteWordPressUploadBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/wordpress/uploads".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteWordPressUpload | None:
    if response.status_code == 201:
        response_201 = SiteWordPressUpload.from_dict(response.json())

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

    if response.status_code == 413:
        response_413 = Error.from_dict(response.json())

        return response_413

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteWordPressUpload]:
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
    body: StartSiteWordPressUploadBody,
) -> Response[Error | SiteWordPressUpload]:
    """Start a resumable upload of a plugin or theme zip.

     Opens a **resumable upload** of a plugin or theme zip of up to **256 MB**. Use it for anything
    larger than a few megabytes, and always on a slow or unreliable connection. The file travels as
    small parts, each its own request, so no request comes near a timeout and a dropped connection costs
    one part rather than the whole file (D28103).

    The protocol: `start` (this call, declaring the file's size) → `PUT` every part
    (`uploadSiteWordPressUploadPart`, the platform decides `part_size`) → `complete` with the whole-file
    checksum. `GET` the upload at any point to see which parts have arrived, which is how a client
    resumes after a drop. Unfinished uploads expire after 24 hours and their parts are deleted.

    Refused up front, before any byte is sent: `413` for a file over 256 MB, `422` when the plan does
    not include uploading this kind. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StartSiteWordPressUploadBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressUpload]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: StartSiteWordPressUploadBody,
) -> Error | SiteWordPressUpload | None:
    """Start a resumable upload of a plugin or theme zip.

     Opens a **resumable upload** of a plugin or theme zip of up to **256 MB**. Use it for anything
    larger than a few megabytes, and always on a slow or unreliable connection. The file travels as
    small parts, each its own request, so no request comes near a timeout and a dropped connection costs
    one part rather than the whole file (D28103).

    The protocol: `start` (this call, declaring the file's size) → `PUT` every part
    (`uploadSiteWordPressUploadPart`, the platform decides `part_size`) → `complete` with the whole-file
    checksum. `GET` the upload at any point to see which parts have arrived, which is how a client
    resumes after a drop. Unfinished uploads expire after 24 hours and their parts are deleted.

    Refused up front, before any byte is sent: `413` for a file over 256 MB, `422` when the plan does
    not include uploading this kind. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StartSiteWordPressUploadBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressUpload
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: StartSiteWordPressUploadBody,
) -> Response[Error | SiteWordPressUpload]:
    """Start a resumable upload of a plugin or theme zip.

     Opens a **resumable upload** of a plugin or theme zip of up to **256 MB**. Use it for anything
    larger than a few megabytes, and always on a slow or unreliable connection. The file travels as
    small parts, each its own request, so no request comes near a timeout and a dropped connection costs
    one part rather than the whole file (D28103).

    The protocol: `start` (this call, declaring the file's size) → `PUT` every part
    (`uploadSiteWordPressUploadPart`, the platform decides `part_size`) → `complete` with the whole-file
    checksum. `GET` the upload at any point to see which parts have arrived, which is how a client
    resumes after a drop. Unfinished uploads expire after 24 hours and their parts are deleted.

    Refused up front, before any byte is sent: `413` for a file over 256 MB, `422` when the plan does
    not include uploading this kind. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StartSiteWordPressUploadBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressUpload]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: StartSiteWordPressUploadBody,
) -> Error | SiteWordPressUpload | None:
    """Start a resumable upload of a plugin or theme zip.

     Opens a **resumable upload** of a plugin or theme zip of up to **256 MB**. Use it for anything
    larger than a few megabytes, and always on a slow or unreliable connection. The file travels as
    small parts, each its own request, so no request comes near a timeout and a dropped connection costs
    one part rather than the whole file (D28103).

    The protocol: `start` (this call, declaring the file's size) → `PUT` every part
    (`uploadSiteWordPressUploadPart`, the platform decides `part_size`) → `complete` with the whole-file
    checksum. `GET` the upload at any point to see which parts have arrived, which is how a client
    resumes after a drop. Unfinished uploads expire after 24 hours and their parts are deleted.

    Refused up front, before any byte is sent: `413` for a file over 256 MB, `422` when the plan does
    not include uploading this kind. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StartSiteWordPressUploadBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressUpload
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
