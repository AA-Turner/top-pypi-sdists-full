from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.privacy_download_link import PrivacyDownloadLink
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    request_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/orgs/{org_id}/privacy/exports/{request_id}/download".format(
            org_id=quote(str(org_id), safe=""),
            request_id=quote(str(request_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PrivacyDownloadLink | None:
    if response.status_code == 200:
        response_200 = PrivacyDownloadLink.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PrivacyDownloadLink]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    org_id: UUID,
    request_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PrivacyDownloadLink]:
    """A signed, 15-minute download link for a ready export.

     Mints a presigned URL straight to object storage (never proxied). The URL is a credential: it is
    returned once, never logged or stored, and expires after 15 minutes — ask again for a fresh one
    while the export is within its 7 days. Audit-logged as `privacy.export.downloaded`. Needs a recent
    sign-in. **409** when the export is not ready or has expired.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        request_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PrivacyDownloadLink]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        request_id=request_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    request_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PrivacyDownloadLink | None:
    """A signed, 15-minute download link for a ready export.

     Mints a presigned URL straight to object storage (never proxied). The URL is a credential: it is
    returned once, never logged or stored, and expires after 15 minutes — ask again for a fresh one
    while the export is within its 7 days. Audit-logged as `privacy.export.downloaded`. Needs a recent
    sign-in. **409** when the export is not ready or has expired.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        request_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PrivacyDownloadLink
    """

    return sync_detailed(
        org_id=org_id,
        request_id=request_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    request_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PrivacyDownloadLink]:
    """A signed, 15-minute download link for a ready export.

     Mints a presigned URL straight to object storage (never proxied). The URL is a credential: it is
    returned once, never logged or stored, and expires after 15 minutes — ask again for a fresh one
    while the export is within its 7 days. Audit-logged as `privacy.export.downloaded`. Needs a recent
    sign-in. **409** when the export is not ready or has expired.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        request_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PrivacyDownloadLink]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        request_id=request_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    request_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PrivacyDownloadLink | None:
    """A signed, 15-minute download link for a ready export.

     Mints a presigned URL straight to object storage (never proxied). The URL is a credential: it is
    returned once, never logged or stored, and expires after 15 minutes — ask again for a fresh one
    while the export is within its 7 days. Audit-logged as `privacy.export.downloaded`. Needs a recent
    sign-in. **409** when the export is not ready or has expired.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        request_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PrivacyDownloadLink
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            request_id=request_id,
            client=client,
        )
    ).parsed
