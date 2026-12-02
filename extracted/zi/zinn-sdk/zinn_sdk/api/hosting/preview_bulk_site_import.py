from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.bulk_site_import_preview import BulkSiteImportPreview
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
        "url": "/v1/bulk-site-imports/preview",
    }

    if isinstance(body, BulkSiteImportRequest):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/json"
    if isinstance(body, BulkSiteImportUpload):
        _kwargs["files"] = body.to_multipart()

        headers["Content-Type"] = "multipart/form-data; boundary=+++"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BulkSiteImportPreview | Error | None:
    if response.status_code == 200:
        response_200 = BulkSiteImportPreview.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[BulkSiteImportPreview | Error]:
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
) -> Response[BulkSiteImportPreview | Error]:
    """Check every row of a site file before anything is created.

     Parses the rows (CSV; comma, semicolon or tab; a header row naming the columns, or no header and the
    columns in the template's order, so a pasted list of domains works) over the batch `defaults`, and
    answers per row what is wrong with it, by column: field validation by the one-site create path's own
    rules, an unknown site type, an unknown CDN, an own CDN account that is not connected (or not
    acknowledged on a platform-managed line), duplicates inside the file, a domain that is already one
    of the account's sites, and rows past the plan's remaining site slots. Nothing is written. A file
    that cannot be read at all comes back as `file_error` with a `200`, so the screen can say why. ⛔
    `POST` for a read: a file does not fit in a query string. Requires `sites.create`.

    Args:
        body (BulkSiteImportRequest):
        body (BulkSiteImportUpload):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkSiteImportPreview | Error]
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
) -> BulkSiteImportPreview | Error | None:
    """Check every row of a site file before anything is created.

     Parses the rows (CSV; comma, semicolon or tab; a header row naming the columns, or no header and the
    columns in the template's order, so a pasted list of domains works) over the batch `defaults`, and
    answers per row what is wrong with it, by column: field validation by the one-site create path's own
    rules, an unknown site type, an unknown CDN, an own CDN account that is not connected (or not
    acknowledged on a platform-managed line), duplicates inside the file, a domain that is already one
    of the account's sites, and rows past the plan's remaining site slots. Nothing is written. A file
    that cannot be read at all comes back as `file_error` with a `200`, so the screen can say why. ⛔
    `POST` for a read: a file does not fit in a query string. Requires `sites.create`.

    Args:
        body (BulkSiteImportRequest):
        body (BulkSiteImportUpload):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkSiteImportPreview | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: BulkSiteImportRequest | BulkSiteImportUpload | Unset = UNSET,
) -> Response[BulkSiteImportPreview | Error]:
    """Check every row of a site file before anything is created.

     Parses the rows (CSV; comma, semicolon or tab; a header row naming the columns, or no header and the
    columns in the template's order, so a pasted list of domains works) over the batch `defaults`, and
    answers per row what is wrong with it, by column: field validation by the one-site create path's own
    rules, an unknown site type, an unknown CDN, an own CDN account that is not connected (or not
    acknowledged on a platform-managed line), duplicates inside the file, a domain that is already one
    of the account's sites, and rows past the plan's remaining site slots. Nothing is written. A file
    that cannot be read at all comes back as `file_error` with a `200`, so the screen can say why. ⛔
    `POST` for a read: a file does not fit in a query string. Requires `sites.create`.

    Args:
        body (BulkSiteImportRequest):
        body (BulkSiteImportUpload):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkSiteImportPreview | Error]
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
) -> BulkSiteImportPreview | Error | None:
    """Check every row of a site file before anything is created.

     Parses the rows (CSV; comma, semicolon or tab; a header row naming the columns, or no header and the
    columns in the template's order, so a pasted list of domains works) over the batch `defaults`, and
    answers per row what is wrong with it, by column: field validation by the one-site create path's own
    rules, an unknown site type, an unknown CDN, an own CDN account that is not connected (or not
    acknowledged on a platform-managed line), duplicates inside the file, a domain that is already one
    of the account's sites, and rows past the plan's remaining site slots. Nothing is written. A file
    that cannot be read at all comes back as `file_error` with a `200`, so the screen can say why. ⛔
    `POST` for a read: a file does not fit in a query string. Requires `sites.create`.

    Args:
        body (BulkSiteImportRequest):
        body (BulkSiteImportUpload):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkSiteImportPreview | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
