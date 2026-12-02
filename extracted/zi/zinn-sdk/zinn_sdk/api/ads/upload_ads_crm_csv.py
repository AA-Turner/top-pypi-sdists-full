from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.upload_ads_crm_csv_body import UploadAdsCrmCsvBody
from ...models.upload_ads_crm_csv_response_200 import UploadAdsCrmCsvResponse200
from ...models.upload_ads_crm_csv_vendor import UploadAdsCrmCsvVendor
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    vendor: UploadAdsCrmCsvVendor,
    *,
    body: UploadAdsCrmCsvBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/crm-sources/{vendor}/upload".format(
            connection_id=quote(str(connection_id), safe=""),
            vendor=quote(str(vendor), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UploadAdsCrmCsvResponse200 | None:
    if response.status_code == 200:
        response_200 = UploadAdsCrmCsvResponse200.from_dict(response.json())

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
) -> Response[Error | UploadAdsCrmCsvResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    vendor: UploadAdsCrmCsvVendor,
    *,
    client: AuthenticatedClient | Client,
    body: UploadAdsCrmCsvBody,
) -> Response[Error | UploadAdsCrmCsvResponse200]:
    """Send one CSV file of leads or of calls (za-160).

     Gated on `ads.manage`; audit action `ads.crm_upload`. At most 5,000 rows / 5 MB per file (send any
    number of files). A lead at a mapped stage, and a call at least `min_call_seconds` long, become one
    outcome each, only with consent; the same file twice stores nothing twice. Stored outcomes are
    uploaded to the network by the outcome push.

    Args:
        connection_id (UUID):
        vendor (UploadAdsCrmCsvVendor):
        body (UploadAdsCrmCsvBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UploadAdsCrmCsvResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        vendor=vendor,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    vendor: UploadAdsCrmCsvVendor,
    *,
    client: AuthenticatedClient | Client,
    body: UploadAdsCrmCsvBody,
) -> Error | UploadAdsCrmCsvResponse200 | None:
    """Send one CSV file of leads or of calls (za-160).

     Gated on `ads.manage`; audit action `ads.crm_upload`. At most 5,000 rows / 5 MB per file (send any
    number of files). A lead at a mapped stage, and a call at least `min_call_seconds` long, become one
    outcome each, only with consent; the same file twice stores nothing twice. Stored outcomes are
    uploaded to the network by the outcome push.

    Args:
        connection_id (UUID):
        vendor (UploadAdsCrmCsvVendor):
        body (UploadAdsCrmCsvBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UploadAdsCrmCsvResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        vendor=vendor,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    vendor: UploadAdsCrmCsvVendor,
    *,
    client: AuthenticatedClient | Client,
    body: UploadAdsCrmCsvBody,
) -> Response[Error | UploadAdsCrmCsvResponse200]:
    """Send one CSV file of leads or of calls (za-160).

     Gated on `ads.manage`; audit action `ads.crm_upload`. At most 5,000 rows / 5 MB per file (send any
    number of files). A lead at a mapped stage, and a call at least `min_call_seconds` long, become one
    outcome each, only with consent; the same file twice stores nothing twice. Stored outcomes are
    uploaded to the network by the outcome push.

    Args:
        connection_id (UUID):
        vendor (UploadAdsCrmCsvVendor):
        body (UploadAdsCrmCsvBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UploadAdsCrmCsvResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        vendor=vendor,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    vendor: UploadAdsCrmCsvVendor,
    *,
    client: AuthenticatedClient | Client,
    body: UploadAdsCrmCsvBody,
) -> Error | UploadAdsCrmCsvResponse200 | None:
    """Send one CSV file of leads or of calls (za-160).

     Gated on `ads.manage`; audit action `ads.crm_upload`. At most 5,000 rows / 5 MB per file (send any
    number of files). A lead at a mapped stage, and a call at least `min_call_seconds` long, become one
    outcome each, only with consent; the same file twice stores nothing twice. Stored outcomes are
    uploaded to the network by the outcome push.

    Args:
        connection_id (UUID):
        vendor (UploadAdsCrmCsvVendor):
        body (UploadAdsCrmCsvBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UploadAdsCrmCsvResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            vendor=vendor,
            client=client,
            body=body,
        )
    ).parsed
