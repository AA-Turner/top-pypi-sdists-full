from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_cache_health_accepted import SiteCacheHealthAccepted
from ...models.site_cache_health_report_request import SiteCacheHealthReportRequest
from ...types import Response


def _get_kwargs(
    *,
    body: SiteCacheHealthReportRequest,
    x_zinn_cache_timestamp: str,
    x_zinn_cache_signature: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Zinn-Cache-Timestamp"] = str(x_zinn_cache_timestamp)

    headers["X-Zinn-Cache-Signature"] = str(x_zinn_cache_signature)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/site-cache-health/ingest",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteCacheHealthAccepted | None:
    if response.status_code == 202:
        response_202 = SiteCacheHealthAccepted.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteCacheHealthAccepted]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SiteCacheHealthReportRequest,
    x_zinn_cache_timestamp: str,
    x_zinn_cache_signature: str,
) -> Response[Error | SiteCacheHealthAccepted]:
    """Receive a site's hourly Zinn® Cache Pro cache-health report (signed webhook).

     What Zinn® Cache Pro POSTs once an hour on a site we host: numbers and state only (no keys, no query
    text, no visitor data). Authenticated exactly like `ingestSiteEvents`; the organisation is the
    resolved site's. The latest report per site is kept, and a problem that appears (or clears) since
    the previous report notifies the customer once.

    Args:
        x_zinn_cache_timestamp (str):
        x_zinn_cache_signature (str):
        body (SiteCacheHealthReportRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCacheHealthAccepted]
    """

    kwargs = _get_kwargs(
        body=body,
        x_zinn_cache_timestamp=x_zinn_cache_timestamp,
        x_zinn_cache_signature=x_zinn_cache_signature,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: SiteCacheHealthReportRequest,
    x_zinn_cache_timestamp: str,
    x_zinn_cache_signature: str,
) -> Error | SiteCacheHealthAccepted | None:
    """Receive a site's hourly Zinn® Cache Pro cache-health report (signed webhook).

     What Zinn® Cache Pro POSTs once an hour on a site we host: numbers and state only (no keys, no query
    text, no visitor data). Authenticated exactly like `ingestSiteEvents`; the organisation is the
    resolved site's. The latest report per site is kept, and a problem that appears (or clears) since
    the previous report notifies the customer once.

    Args:
        x_zinn_cache_timestamp (str):
        x_zinn_cache_signature (str):
        body (SiteCacheHealthReportRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCacheHealthAccepted
    """

    return sync_detailed(
        client=client,
        body=body,
        x_zinn_cache_timestamp=x_zinn_cache_timestamp,
        x_zinn_cache_signature=x_zinn_cache_signature,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SiteCacheHealthReportRequest,
    x_zinn_cache_timestamp: str,
    x_zinn_cache_signature: str,
) -> Response[Error | SiteCacheHealthAccepted]:
    """Receive a site's hourly Zinn® Cache Pro cache-health report (signed webhook).

     What Zinn® Cache Pro POSTs once an hour on a site we host: numbers and state only (no keys, no query
    text, no visitor data). Authenticated exactly like `ingestSiteEvents`; the organisation is the
    resolved site's. The latest report per site is kept, and a problem that appears (or clears) since
    the previous report notifies the customer once.

    Args:
        x_zinn_cache_timestamp (str):
        x_zinn_cache_signature (str):
        body (SiteCacheHealthReportRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCacheHealthAccepted]
    """

    kwargs = _get_kwargs(
        body=body,
        x_zinn_cache_timestamp=x_zinn_cache_timestamp,
        x_zinn_cache_signature=x_zinn_cache_signature,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SiteCacheHealthReportRequest,
    x_zinn_cache_timestamp: str,
    x_zinn_cache_signature: str,
) -> Error | SiteCacheHealthAccepted | None:
    """Receive a site's hourly Zinn® Cache Pro cache-health report (signed webhook).

     What Zinn® Cache Pro POSTs once an hour on a site we host: numbers and state only (no keys, no query
    text, no visitor data). Authenticated exactly like `ingestSiteEvents`; the organisation is the
    resolved site's. The latest report per site is kept, and a problem that appears (or clears) since
    the previous report notifies the customer once.

    Args:
        x_zinn_cache_timestamp (str):
        x_zinn_cache_signature (str):
        body (SiteCacheHealthReportRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCacheHealthAccepted
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            x_zinn_cache_timestamp=x_zinn_cache_timestamp,
            x_zinn_cache_signature=x_zinn_cache_signature,
        )
    ).parsed
