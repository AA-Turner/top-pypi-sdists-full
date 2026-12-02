from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.bulk_site_import_template import BulkSiteImportTemplate
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/bulk-site-imports/template",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BulkSiteImportTemplate | Error | None:
    if response.status_code == 200:
        response_200 = BulkSiteImportTemplate.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[BulkSiteImportTemplate | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[BulkSiteImportTemplate | Error]:
    """The columns, allowed values and example file for Add many sites.

     s1014 BULKUPLOAD. The single source of the upload format: the deploy form's "Many sites" mode
    renders its "Download example CSV" button and its instructions table from this, so the example file
    is by construction one the importer accepts. Requires `sites.create`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkSiteImportTemplate | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> BulkSiteImportTemplate | Error | None:
    """The columns, allowed values and example file for Add many sites.

     s1014 BULKUPLOAD. The single source of the upload format: the deploy form's "Many sites" mode
    renders its "Download example CSV" button and its instructions table from this, so the example file
    is by construction one the importer accepts. Requires `sites.create`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkSiteImportTemplate | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[BulkSiteImportTemplate | Error]:
    """The columns, allowed values and example file for Add many sites.

     s1014 BULKUPLOAD. The single source of the upload format: the deploy form's "Many sites" mode
    renders its "Download example CSV" button and its instructions table from this, so the example file
    is by construction one the importer accepts. Requires `sites.create`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkSiteImportTemplate | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> BulkSiteImportTemplate | Error | None:
    """The columns, allowed values and example file for Add many sites.

     s1014 BULKUPLOAD. The single source of the upload format: the deploy form's "Many sites" mode
    renders its "Download example CSV" button and its instructions table from this, so the example file
    is by construction one the importer accepts. Requires `sites.create`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkSiteImportTemplate | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
