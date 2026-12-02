from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.client_report_brand import ClientReportBrand
from ...models.error import Error
from ...models.upload_client_report_brand_logo_body import UploadClientReportBrandLogoBody
from ...types import Response


def _get_kwargs(
    brand_id: UUID,
    *,
    body: UploadClientReportBrandLogoBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/client-reports/brands/{brand_id}/logo".format(
            brand_id=quote(str(brand_id), safe=""),
        ),
    }

    _kwargs["files"] = body.to_multipart()

    headers["Content-Type"] = "multipart/form-data; boundary=+++"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ClientReportBrand | Error | None:
    if response.status_code == 201:
        response_201 = ClientReportBrand.from_dict(response.json())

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
) -> Response[ClientReportBrand | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    brand_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadClientReportBrandLogoBody,
) -> Response[ClientReportBrand | Error]:
    """Upload the logo a report look carries.

     Vetted and stored content-addressed (the same store as the agency invoice logo); the PDF inlines the
    bytes as a `data:` URI and fetches nothing at render time. Requires `sites.create`.

    Args:
        brand_id (UUID):
        body (UploadClientReportBrandLogoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientReportBrand | Error]
    """

    kwargs = _get_kwargs(
        brand_id=brand_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    brand_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadClientReportBrandLogoBody,
) -> ClientReportBrand | Error | None:
    """Upload the logo a report look carries.

     Vetted and stored content-addressed (the same store as the agency invoice logo); the PDF inlines the
    bytes as a `data:` URI and fetches nothing at render time. Requires `sites.create`.

    Args:
        brand_id (UUID):
        body (UploadClientReportBrandLogoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientReportBrand | Error
    """

    return sync_detailed(
        brand_id=brand_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    brand_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadClientReportBrandLogoBody,
) -> Response[ClientReportBrand | Error]:
    """Upload the logo a report look carries.

     Vetted and stored content-addressed (the same store as the agency invoice logo); the PDF inlines the
    bytes as a `data:` URI and fetches nothing at render time. Requires `sites.create`.

    Args:
        brand_id (UUID):
        body (UploadClientReportBrandLogoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientReportBrand | Error]
    """

    kwargs = _get_kwargs(
        brand_id=brand_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    brand_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadClientReportBrandLogoBody,
) -> ClientReportBrand | Error | None:
    """Upload the logo a report look carries.

     Vetted and stored content-addressed (the same store as the agency invoice logo); the PDF inlines the
    bytes as a `data:` URI and fetches nothing at render time. Requires `sites.create`.

    Args:
        brand_id (UUID):
        body (UploadClientReportBrandLogoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientReportBrand | Error
    """

    return (
        await asyncio_detailed(
            brand_id=brand_id,
            client=client,
            body=body,
        )
    ).parsed
