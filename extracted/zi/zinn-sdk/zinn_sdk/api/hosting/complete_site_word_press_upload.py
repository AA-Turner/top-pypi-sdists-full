from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.complete_site_word_press_upload_body import CompleteSiteWordPressUploadBody
from ...models.error import Error
from ...models.site_word_press_upload import SiteWordPressUpload
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    upload_id: UUID,
    *,
    body: CompleteSiteWordPressUploadBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/wordpress/uploads/{upload_id}/complete".format(
            site_id=quote(str(site_id), safe=""),
            upload_id=quote(str(upload_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteWordPressUpload | None:
    if response.status_code == 202:
        response_202 = SiteWordPressUpload.from_dict(response.json())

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
    upload_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CompleteSiteWordPressUploadBody,
) -> Response[Error | SiteWordPressUpload]:
    """Finish a resumable upload; the platform assembles and installs it.

     Every part must have arrived (`422` names the missing ones). `sha256` is the whole-file checksum, in
    either of two forms: the plain SHA-256 of the file (what `sha256sum` prints), or the composite form,
    the SHA-256 of the parts' raw SHA-256 digests concatenated in part order. A client can compute the
    composite one part at a time, without hashing the whole file at once. Answers `202` with the upload
    in `assembling`. The platform then streams the parts together and verifies the length and checksum.
    It installs with the same checks as `installSiteWordPressPlugin` / `installSiteWordPressTheme`, and
    the upload becomes `installed` or `failed`. Poll `getSiteWordPressUpload`. `503` if the installer is
    unreachable; the upload stays resumable and can be completed again.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        upload_id (UUID):
        body (CompleteSiteWordPressUploadBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressUpload]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        upload_id=upload_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    upload_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CompleteSiteWordPressUploadBody,
) -> Error | SiteWordPressUpload | None:
    """Finish a resumable upload; the platform assembles and installs it.

     Every part must have arrived (`422` names the missing ones). `sha256` is the whole-file checksum, in
    either of two forms: the plain SHA-256 of the file (what `sha256sum` prints), or the composite form,
    the SHA-256 of the parts' raw SHA-256 digests concatenated in part order. A client can compute the
    composite one part at a time, without hashing the whole file at once. Answers `202` with the upload
    in `assembling`. The platform then streams the parts together and verifies the length and checksum.
    It installs with the same checks as `installSiteWordPressPlugin` / `installSiteWordPressTheme`, and
    the upload becomes `installed` or `failed`. Poll `getSiteWordPressUpload`. `503` if the installer is
    unreachable; the upload stays resumable and can be completed again.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        upload_id (UUID):
        body (CompleteSiteWordPressUploadBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressUpload
    """

    return sync_detailed(
        site_id=site_id,
        upload_id=upload_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    upload_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CompleteSiteWordPressUploadBody,
) -> Response[Error | SiteWordPressUpload]:
    """Finish a resumable upload; the platform assembles and installs it.

     Every part must have arrived (`422` names the missing ones). `sha256` is the whole-file checksum, in
    either of two forms: the plain SHA-256 of the file (what `sha256sum` prints), or the composite form,
    the SHA-256 of the parts' raw SHA-256 digests concatenated in part order. A client can compute the
    composite one part at a time, without hashing the whole file at once. Answers `202` with the upload
    in `assembling`. The platform then streams the parts together and verifies the length and checksum.
    It installs with the same checks as `installSiteWordPressPlugin` / `installSiteWordPressTheme`, and
    the upload becomes `installed` or `failed`. Poll `getSiteWordPressUpload`. `503` if the installer is
    unreachable; the upload stays resumable and can be completed again.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        upload_id (UUID):
        body (CompleteSiteWordPressUploadBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressUpload]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        upload_id=upload_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    upload_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CompleteSiteWordPressUploadBody,
) -> Error | SiteWordPressUpload | None:
    """Finish a resumable upload; the platform assembles and installs it.

     Every part must have arrived (`422` names the missing ones). `sha256` is the whole-file checksum, in
    either of two forms: the plain SHA-256 of the file (what `sha256sum` prints), or the composite form,
    the SHA-256 of the parts' raw SHA-256 digests concatenated in part order. A client can compute the
    composite one part at a time, without hashing the whole file at once. Answers `202` with the upload
    in `assembling`. The platform then streams the parts together and verifies the length and checksum.
    It installs with the same checks as `installSiteWordPressPlugin` / `installSiteWordPressTheme`, and
    the upload becomes `installed` or `failed`. Poll `getSiteWordPressUpload`. `503` if the installer is
    unreachable; the upload stays resumable and can be completed again.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        upload_id (UUID):
        body (CompleteSiteWordPressUploadBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressUpload
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            upload_id=upload_id,
            client=client,
            body=body,
        )
    ).parsed
