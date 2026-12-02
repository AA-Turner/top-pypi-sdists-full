from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reject_abuse_report_body import RejectAbuseReportBody
from ...models.reject_abuse_report_response_200 import RejectAbuseReportResponse200
from ...types import Response


def _get_kwargs(
    report_id: UUID,
    *,
    body: RejectAbuseReportBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/abuse-reports/{report_id}/reject".format(
            report_id=quote(str(report_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RejectAbuseReportResponse200 | None:
    if response.status_code == 200:
        response_200 = RejectAbuseReportResponse200.from_dict(response.json())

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
) -> Response[Error | RejectAbuseReportResponse200]:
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
    body: RejectAbuseReportBody,
) -> Response[Error | RejectAbuseReportResponse200]:
    """Close a report as a false positive (staff).

     Requires staff + `abuse.manage`. `reason` is required — a rejected report with no reason cannot be
    defended to the provider that sent it. Kept distinct from `resolve` because "the customer fixed it"
    and "the provider was wrong" are different facts.

    Args:
        report_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RejectAbuseReportBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RejectAbuseReportResponse200]
    """

    kwargs = _get_kwargs(
        report_id=report_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    report_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RejectAbuseReportBody,
) -> Error | RejectAbuseReportResponse200 | None:
    """Close a report as a false positive (staff).

     Requires staff + `abuse.manage`. `reason` is required — a rejected report with no reason cannot be
    defended to the provider that sent it. Kept distinct from `resolve` because "the customer fixed it"
    and "the provider was wrong" are different facts.

    Args:
        report_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RejectAbuseReportBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RejectAbuseReportResponse200
    """

    return sync_detailed(
        report_id=report_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    report_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RejectAbuseReportBody,
) -> Response[Error | RejectAbuseReportResponse200]:
    """Close a report as a false positive (staff).

     Requires staff + `abuse.manage`. `reason` is required — a rejected report with no reason cannot be
    defended to the provider that sent it. Kept distinct from `resolve` because "the customer fixed it"
    and "the provider was wrong" are different facts.

    Args:
        report_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RejectAbuseReportBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RejectAbuseReportResponse200]
    """

    kwargs = _get_kwargs(
        report_id=report_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    report_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RejectAbuseReportBody,
) -> Error | RejectAbuseReportResponse200 | None:
    """Close a report as a false positive (staff).

     Requires staff + `abuse.manage`. `reason` is required — a rejected report with no reason cannot be
    defended to the provider that sent it. Kept distinct from `resolve` because "the customer fixed it"
    and "the provider was wrong" are different facts.

    Args:
        report_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RejectAbuseReportBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RejectAbuseReportResponse200
    """

    return (
        await asyncio_detailed(
            report_id=report_id,
            client=client,
            body=body,
        )
    ).parsed
