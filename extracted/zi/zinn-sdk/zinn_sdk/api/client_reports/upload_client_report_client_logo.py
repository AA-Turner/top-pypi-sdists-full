from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.client_report_client import ClientReportClient
from ...models.error import Error
from ...models.upload_client_report_client_logo_body import UploadClientReportClientLogoBody
from ...types import Response


def _get_kwargs(
    client_id: UUID,
    *,
    body: UploadClientReportClientLogoBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/client-reports/clients/{client_id}/logo".format(
            client_id=quote(str(client_id), safe=""),
        ),
    }

    _kwargs["files"] = body.to_multipart()

    headers["Content-Type"] = "multipart/form-data; boundary=+++"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ClientReportClient | Error | None:
    if response.status_code == 201:
        response_201 = ClientReportClient.from_dict(response.json())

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
) -> Response[ClientReportClient | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    client_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadClientReportClientLogoBody,
) -> Response[ClientReportClient | Error]:
    """Upload the client's own logo, printed beside "Prepared for" on its reports.

     Zinn® SEO stage E5. The same vetting and store as a brand logo (PNG, JPEG or WebP, size and
    dimension limits). Frozen onto every report made afterwards, so an old report keeps the mark it was
    sent with. Requires `sites.create`.

    Args:
        client_id (UUID):
        body (UploadClientReportClientLogoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientReportClient | Error]
    """

    kwargs = _get_kwargs(
        client_id=client_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    client_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadClientReportClientLogoBody,
) -> ClientReportClient | Error | None:
    """Upload the client's own logo, printed beside "Prepared for" on its reports.

     Zinn® SEO stage E5. The same vetting and store as a brand logo (PNG, JPEG or WebP, size and
    dimension limits). Frozen onto every report made afterwards, so an old report keeps the mark it was
    sent with. Requires `sites.create`.

    Args:
        client_id (UUID):
        body (UploadClientReportClientLogoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientReportClient | Error
    """

    return sync_detailed(
        client_id=client_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    client_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadClientReportClientLogoBody,
) -> Response[ClientReportClient | Error]:
    """Upload the client's own logo, printed beside "Prepared for" on its reports.

     Zinn® SEO stage E5. The same vetting and store as a brand logo (PNG, JPEG or WebP, size and
    dimension limits). Frozen onto every report made afterwards, so an old report keeps the mark it was
    sent with. Requires `sites.create`.

    Args:
        client_id (UUID):
        body (UploadClientReportClientLogoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientReportClient | Error]
    """

    kwargs = _get_kwargs(
        client_id=client_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    client_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadClientReportClientLogoBody,
) -> ClientReportClient | Error | None:
    """Upload the client's own logo, printed beside "Prepared for" on its reports.

     Zinn® SEO stage E5. The same vetting and store as a brand logo (PNG, JPEG or WebP, size and
    dimension limits). Frozen onto every report made afterwards, so an old report keeps the mark it was
    sent with. Requires `sites.create`.

    Args:
        client_id (UUID):
        body (UploadClientReportClientLogoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientReportClient | Error
    """

    return (
        await asyncio_detailed(
            client_id=client_id,
            client=client,
            body=body,
        )
    ).parsed
