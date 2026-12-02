from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.brand_logo import BrandLogo
from ...models.error import Error
from ...models.upload_brand_logo_body import UploadBrandLogoBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: UploadBrandLogoBody,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/branding/logo",
        "params": params,
    }

    _kwargs["files"] = body.to_multipart()

    headers["Content-Type"] = "multipart/form-data; boundary=+++"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> BrandLogo | Error | None:
    if response.status_code == 200:
        response_200 = BrandLogo.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[BrandLogo | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UploadBrandLogoBody,
    org_id: UUID | Unset = UNSET,
) -> Response[BrandLogo | Error]:
    """Upload your logo.

     Your logo, as an image file. Requires `reseller.manage`.

    ⚖️ **Uploaded, never linked** — owner ruling 2026-09-01. We store the image ourselves and serve it
    from `GET /v1/branding/logo/{sha256}`, and that is what makes it possible to print it on your
    invoices: an invoice is rendered offline from a frozen copy of the document and cannot fetch
    anything, so a link to your own web server could never appear on one. It would also mean a document
    that changes if your site goes down.

    Send the file as the `logo` part of a `multipart/form-data` request. PNG, JPEG, WebP and GIF, up to
    256 KB and 4000 px on a side. ⛔ SVG is refused: it can carry scripts and remote references.

    ⛔ Changing your logo does **not** change invoices already issued. Each document keeps the logo it
    was issued with, because it is referenced by a digest of the exact image.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UploadBrandLogoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BrandLogo | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: UploadBrandLogoBody,
    org_id: UUID | Unset = UNSET,
) -> BrandLogo | Error | None:
    """Upload your logo.

     Your logo, as an image file. Requires `reseller.manage`.

    ⚖️ **Uploaded, never linked** — owner ruling 2026-09-01. We store the image ourselves and serve it
    from `GET /v1/branding/logo/{sha256}`, and that is what makes it possible to print it on your
    invoices: an invoice is rendered offline from a frozen copy of the document and cannot fetch
    anything, so a link to your own web server could never appear on one. It would also mean a document
    that changes if your site goes down.

    Send the file as the `logo` part of a `multipart/form-data` request. PNG, JPEG, WebP and GIF, up to
    256 KB and 4000 px on a side. ⛔ SVG is refused: it can carry scripts and remote references.

    ⛔ Changing your logo does **not** change invoices already issued. Each document keeps the logo it
    was issued with, because it is referenced by a digest of the exact image.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UploadBrandLogoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BrandLogo | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UploadBrandLogoBody,
    org_id: UUID | Unset = UNSET,
) -> Response[BrandLogo | Error]:
    """Upload your logo.

     Your logo, as an image file. Requires `reseller.manage`.

    ⚖️ **Uploaded, never linked** — owner ruling 2026-09-01. We store the image ourselves and serve it
    from `GET /v1/branding/logo/{sha256}`, and that is what makes it possible to print it on your
    invoices: an invoice is rendered offline from a frozen copy of the document and cannot fetch
    anything, so a link to your own web server could never appear on one. It would also mean a document
    that changes if your site goes down.

    Send the file as the `logo` part of a `multipart/form-data` request. PNG, JPEG, WebP and GIF, up to
    256 KB and 4000 px on a side. ⛔ SVG is refused: it can carry scripts and remote references.

    ⛔ Changing your logo does **not** change invoices already issued. Each document keeps the logo it
    was issued with, because it is referenced by a digest of the exact image.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UploadBrandLogoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BrandLogo | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: UploadBrandLogoBody,
    org_id: UUID | Unset = UNSET,
) -> BrandLogo | Error | None:
    """Upload your logo.

     Your logo, as an image file. Requires `reseller.manage`.

    ⚖️ **Uploaded, never linked** — owner ruling 2026-09-01. We store the image ourselves and serve it
    from `GET /v1/branding/logo/{sha256}`, and that is what makes it possible to print it on your
    invoices: an invoice is rendered offline from a frozen copy of the document and cannot fetch
    anything, so a link to your own web server could never appear on one. It would also mean a document
    that changes if your site goes down.

    Send the file as the `logo` part of a `multipart/form-data` request. PNG, JPEG, WebP and GIF, up to
    256 KB and 4000 px on a side. ⛔ SVG is refused: it can carry scripts and remote references.

    ⛔ Changing your logo does **not** change invoices already issued. Each document keeps the logo it
    was issued with, because it is referenced by a digest of the exact image.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UploadBrandLogoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BrandLogo | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
