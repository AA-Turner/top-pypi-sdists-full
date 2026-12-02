from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_domain_vetting_report_response_200 import GetDomainVettingReportResponse200
from ...types import Response


def _get_kwargs(
    report_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/domain-vetting/reports/{report_id}".format(
            report_id=quote(str(report_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetDomainVettingReportResponse200 | None:
    if response.status_code == 200:
        response_200 = GetDomainVettingReportResponse200.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetDomainVettingReportResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    report_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetDomainVettingReportResponse200]:
    """One domain vetting report — verdict, reasons and evidence.

     The report as it stands. While `status` is `queued` or `running` poll again. A `complete` or
    `partial` report carries a 0-100 `score`, a `verdict` (`clean`, `care`, `risk`), the `reasons`
    behind it (worst first, each a stable `code` with `params` the screen renders in the reader's
    language) and the evidence in `parts`. `missing` names the parts that could not be read this time;
    they are left out of the score, never scored as clean. A `null` score means "not scored", never
    zero.

    Args:
        report_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetDomainVettingReportResponse200]
    """

    kwargs = _get_kwargs(
        report_id=report_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    report_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetDomainVettingReportResponse200 | None:
    """One domain vetting report — verdict, reasons and evidence.

     The report as it stands. While `status` is `queued` or `running` poll again. A `complete` or
    `partial` report carries a 0-100 `score`, a `verdict` (`clean`, `care`, `risk`), the `reasons`
    behind it (worst first, each a stable `code` with `params` the screen renders in the reader's
    language) and the evidence in `parts`. `missing` names the parts that could not be read this time;
    they are left out of the score, never scored as clean. A `null` score means "not scored", never
    zero.

    Args:
        report_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetDomainVettingReportResponse200
    """

    return sync_detailed(
        report_id=report_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    report_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetDomainVettingReportResponse200]:
    """One domain vetting report — verdict, reasons and evidence.

     The report as it stands. While `status` is `queued` or `running` poll again. A `complete` or
    `partial` report carries a 0-100 `score`, a `verdict` (`clean`, `care`, `risk`), the `reasons`
    behind it (worst first, each a stable `code` with `params` the screen renders in the reader's
    language) and the evidence in `parts`. `missing` names the parts that could not be read this time;
    they are left out of the score, never scored as clean. A `null` score means "not scored", never
    zero.

    Args:
        report_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetDomainVettingReportResponse200]
    """

    kwargs = _get_kwargs(
        report_id=report_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    report_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetDomainVettingReportResponse200 | None:
    """One domain vetting report — verdict, reasons and evidence.

     The report as it stands. While `status` is `queued` or `running` poll again. A `complete` or
    `partial` report carries a 0-100 `score`, a `verdict` (`clean`, `care`, `risk`), the `reasons`
    behind it (worst first, each a stable `code` with `params` the screen renders in the reader's
    language) and the evidence in `parts`. `missing` names the parts that could not be read this time;
    they are left out of the score, never scored as clean. A `null` score means "not scored", never
    zero.

    Args:
        report_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetDomainVettingReportResponse200
    """

    return (
        await asyncio_detailed(
            report_id=report_id,
            client=client,
        )
    ).parsed
