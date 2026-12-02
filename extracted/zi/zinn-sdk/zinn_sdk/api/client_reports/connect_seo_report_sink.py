from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.connect_seo_report_sink_body import ConnectSeoReportSinkBody
from ...models.connect_seo_report_sink_response_201 import ConnectSeoReportSinkResponse201
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: ConnectSeoReportSinkBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/client-reports/sinks",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ConnectSeoReportSinkResponse201 | Error | None:
    if response.status_code == 201:
        response_201 = ConnectSeoReportSinkResponse201.from_dict(response.json())

        return response_201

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ConnectSeoReportSinkResponse201 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ConnectSeoReportSinkBody,
) -> Response[ConnectSeoReportSinkResponse201 | Error]:
    """Start connecting a Google account to receive one client's reports.

     Returns Google's consent URL (open it in the same tab). Google asks only for `drive.file` — access
    to the files this app creates, nothing else in the account — plus the account's e-mail. On return
    the client's spreadsheet (one tab per figure set plus a history tab, rewritten with every new
    report) or folder (one PDF per report) is created in that account and the latest report is copied at
    once. Connecting again replaces the previous connection of the same kind for that client. Requires
    `sites.create`.

    Args:
        body (ConnectSeoReportSinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectSeoReportSinkResponse201 | Error]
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
    body: ConnectSeoReportSinkBody,
) -> ConnectSeoReportSinkResponse201 | Error | None:
    """Start connecting a Google account to receive one client's reports.

     Returns Google's consent URL (open it in the same tab). Google asks only for `drive.file` — access
    to the files this app creates, nothing else in the account — plus the account's e-mail. On return
    the client's spreadsheet (one tab per figure set plus a history tab, rewritten with every new
    report) or folder (one PDF per report) is created in that account and the latest report is copied at
    once. Connecting again replaces the previous connection of the same kind for that client. Requires
    `sites.create`.

    Args:
        body (ConnectSeoReportSinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectSeoReportSinkResponse201 | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ConnectSeoReportSinkBody,
) -> Response[ConnectSeoReportSinkResponse201 | Error]:
    """Start connecting a Google account to receive one client's reports.

     Returns Google's consent URL (open it in the same tab). Google asks only for `drive.file` — access
    to the files this app creates, nothing else in the account — plus the account's e-mail. On return
    the client's spreadsheet (one tab per figure set plus a history tab, rewritten with every new
    report) or folder (one PDF per report) is created in that account and the latest report is copied at
    once. Connecting again replaces the previous connection of the same kind for that client. Requires
    `sites.create`.

    Args:
        body (ConnectSeoReportSinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectSeoReportSinkResponse201 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ConnectSeoReportSinkBody,
) -> ConnectSeoReportSinkResponse201 | Error | None:
    """Start connecting a Google account to receive one client's reports.

     Returns Google's consent URL (open it in the same tab). Google asks only for `drive.file` — access
    to the files this app creates, nothing else in the account — plus the account's e-mail. On return
    the client's spreadsheet (one tab per figure set plus a history tab, rewritten with every new
    report) or folder (one PDF per report) is created in that account and the latest report is copied at
    once. Connecting again replaces the previous connection of the same kind for that client. Requires
    `sites.create`.

    Args:
        body (ConnectSeoReportSinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectSeoReportSinkResponse201 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
