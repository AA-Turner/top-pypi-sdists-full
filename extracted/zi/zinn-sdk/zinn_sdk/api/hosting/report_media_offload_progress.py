from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.report_media_offload_progress_body import ReportMediaOffloadProgressBody
from ...models.report_media_offload_progress_response_200 import ReportMediaOffloadProgressResponse200
from ...types import Response


def _get_kwargs(
    *,
    body: ReportMediaOffloadProgressBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/media-offload/report",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ReportMediaOffloadProgressResponse200 | None:
    if response.status_code == 200:
        response_200 = ReportMediaOffloadProgressResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ReportMediaOffloadProgressResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: ReportMediaOffloadProgressBody,
) -> Response[Error | ReportMediaOffloadProgressResponse200]:
    """What the WordPress plugin says it has offloaded so far.

     Called by the Zinn® Media Offload plugin with a bearer plugin token, to report its progress and
    receive the settings it should currently apply.

    **These numbers are a diagnostic and never a bill.** They come from a plugin on the customer's own
    server, so a customer wanting a smaller invoice could simply send smaller ones. Storage is metered
    by measuring the bucket. What this endpoint feeds is the dashboard's "your plugin last checked in
    nine minutes ago and has moved 4,102 files".

    Args:
        body (ReportMediaOffloadProgressBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReportMediaOffloadProgressResponse200]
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
    body: ReportMediaOffloadProgressBody,
) -> Error | ReportMediaOffloadProgressResponse200 | None:
    """What the WordPress plugin says it has offloaded so far.

     Called by the Zinn® Media Offload plugin with a bearer plugin token, to report its progress and
    receive the settings it should currently apply.

    **These numbers are a diagnostic and never a bill.** They come from a plugin on the customer's own
    server, so a customer wanting a smaller invoice could simply send smaller ones. Storage is metered
    by measuring the bucket. What this endpoint feeds is the dashboard's "your plugin last checked in
    nine minutes ago and has moved 4,102 files".

    Args:
        body (ReportMediaOffloadProgressBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReportMediaOffloadProgressResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: ReportMediaOffloadProgressBody,
) -> Response[Error | ReportMediaOffloadProgressResponse200]:
    """What the WordPress plugin says it has offloaded so far.

     Called by the Zinn® Media Offload plugin with a bearer plugin token, to report its progress and
    receive the settings it should currently apply.

    **These numbers are a diagnostic and never a bill.** They come from a plugin on the customer's own
    server, so a customer wanting a smaller invoice could simply send smaller ones. Storage is metered
    by measuring the bucket. What this endpoint feeds is the dashboard's "your plugin last checked in
    nine minutes ago and has moved 4,102 files".

    Args:
        body (ReportMediaOffloadProgressBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReportMediaOffloadProgressResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: ReportMediaOffloadProgressBody,
) -> Error | ReportMediaOffloadProgressResponse200 | None:
    """What the WordPress plugin says it has offloaded so far.

     Called by the Zinn® Media Offload plugin with a bearer plugin token, to report its progress and
    receive the settings it should currently apply.

    **These numbers are a diagnostic and never a bill.** They come from a plugin on the customer's own
    server, so a customer wanting a smaller invoice could simply send smaller ones. Storage is metered
    by measuring the bucket. What this endpoint feeds is the dashboard's "your plugin last checked in
    nine minutes ago and has moved 4,102 files".

    Args:
        body (ReportMediaOffloadProgressBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReportMediaOffloadProgressResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
