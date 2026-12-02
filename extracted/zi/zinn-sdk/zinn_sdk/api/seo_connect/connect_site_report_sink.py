from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.client_report_sink_start import ClientReportSinkStart
from ...models.connect_site_report_sink_body import ConnectSiteReportSinkBody
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: ConnectSiteReportSinkBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-connection/reports/sinks",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ClientReportSinkStart | Error | None:
    if response.status_code == 201:
        response_201 = ClientReportSinkStart.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ClientReportSinkStart | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: ConnectSiteReportSinkBody,
) -> Response[ClientReportSinkStart | Error]:
    """Deliver this site's reports into a Google Sheet or Drive folder.

     Zinn® SEO stage P12. Answers Google's consent address. `return_url` (https, on THIS site only;
    anything else is ignored) is where Google's answer sends the browser, with
    `zseo_sink=connected|cancelled|scope|failed` added. Needs `seo.run`.

    Args:
        body (ConnectSiteReportSinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientReportSinkStart | Error]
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
    client: AuthenticatedClient,
    body: ConnectSiteReportSinkBody,
) -> ClientReportSinkStart | Error | None:
    """Deliver this site's reports into a Google Sheet or Drive folder.

     Zinn® SEO stage P12. Answers Google's consent address. `return_url` (https, on THIS site only;
    anything else is ignored) is where Google's answer sends the browser, with
    `zseo_sink=connected|cancelled|scope|failed` added. Needs `seo.run`.

    Args:
        body (ConnectSiteReportSinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientReportSinkStart | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: ConnectSiteReportSinkBody,
) -> Response[ClientReportSinkStart | Error]:
    """Deliver this site's reports into a Google Sheet or Drive folder.

     Zinn® SEO stage P12. Answers Google's consent address. `return_url` (https, on THIS site only;
    anything else is ignored) is where Google's answer sends the browser, with
    `zseo_sink=connected|cancelled|scope|failed` added. Needs `seo.run`.

    Args:
        body (ConnectSiteReportSinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientReportSinkStart | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: ConnectSiteReportSinkBody,
) -> ClientReportSinkStart | Error | None:
    """Deliver this site's reports into a Google Sheet or Drive folder.

     Zinn® SEO stage P12. Answers Google's consent address. `return_url` (https, on THIS site only;
    anything else is ignored) is where Google's answer sends the browser, with
    `zseo_sink=connected|cancelled|scope|failed` added. Needs `seo.run`.

    Args:
        body (ConnectSiteReportSinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientReportSinkStart | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
