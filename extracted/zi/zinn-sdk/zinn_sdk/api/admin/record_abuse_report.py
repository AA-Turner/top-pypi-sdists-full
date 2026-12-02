from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.record_abuse_report_body import RecordAbuseReportBody
from ...models.record_abuse_report_response_200 import RecordAbuseReportResponse200
from ...models.record_abuse_report_response_201 import RecordAbuseReportResponse201
from ...types import Response


def _get_kwargs(
    *,
    body: RecordAbuseReportBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/abuse-reports",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RecordAbuseReportResponse200 | RecordAbuseReportResponse201 | None:
    if response.status_code == 200:
        response_200 = RecordAbuseReportResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = RecordAbuseReportResponse201.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | RecordAbuseReportResponse200 | RecordAbuseReportResponse201]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RecordAbuseReportBody,
) -> Response[Error | RecordAbuseReportResponse200 | RecordAbuseReportResponse201]:
    """Record an abuse report a staff member has received (staff).

     The intake path for a provider notice that arrived by email or portal. Requires staff +
    `abuse.manage` — deliberately NOT `abuse.view`: reading the queue and putting a row into it are
    different acts, because recording starts a deadline against a customer's site and can lead to a
    suspension.

    Recording NEVER suspends the site. Providers forward complaints they have not adjudicated, so
    suspension stays a separate, explicitly-permissioned decision.

    Idempotent on `provider_ref` when one is supplied: a re-delivery of the same complaint returns the
    existing report with `created: false` and HTTP 200 rather than growing the queue. With no reference
    the report is stored, because a re-delivery and a genuine second complaint are indistinguishable and
    silently collapsing two real ones is unrecoverable.

    Args:
        body (RecordAbuseReportBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RecordAbuseReportResponse200 | RecordAbuseReportResponse201]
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
    body: RecordAbuseReportBody,
) -> Error | RecordAbuseReportResponse200 | RecordAbuseReportResponse201 | None:
    """Record an abuse report a staff member has received (staff).

     The intake path for a provider notice that arrived by email or portal. Requires staff +
    `abuse.manage` — deliberately NOT `abuse.view`: reading the queue and putting a row into it are
    different acts, because recording starts a deadline against a customer's site and can lead to a
    suspension.

    Recording NEVER suspends the site. Providers forward complaints they have not adjudicated, so
    suspension stays a separate, explicitly-permissioned decision.

    Idempotent on `provider_ref` when one is supplied: a re-delivery of the same complaint returns the
    existing report with `created: false` and HTTP 200 rather than growing the queue. With no reference
    the report is stored, because a re-delivery and a genuine second complaint are indistinguishable and
    silently collapsing two real ones is unrecoverable.

    Args:
        body (RecordAbuseReportBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RecordAbuseReportResponse200 | RecordAbuseReportResponse201
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RecordAbuseReportBody,
) -> Response[Error | RecordAbuseReportResponse200 | RecordAbuseReportResponse201]:
    """Record an abuse report a staff member has received (staff).

     The intake path for a provider notice that arrived by email or portal. Requires staff +
    `abuse.manage` — deliberately NOT `abuse.view`: reading the queue and putting a row into it are
    different acts, because recording starts a deadline against a customer's site and can lead to a
    suspension.

    Recording NEVER suspends the site. Providers forward complaints they have not adjudicated, so
    suspension stays a separate, explicitly-permissioned decision.

    Idempotent on `provider_ref` when one is supplied: a re-delivery of the same complaint returns the
    existing report with `created: false` and HTTP 200 rather than growing the queue. With no reference
    the report is stored, because a re-delivery and a genuine second complaint are indistinguishable and
    silently collapsing two real ones is unrecoverable.

    Args:
        body (RecordAbuseReportBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RecordAbuseReportResponse200 | RecordAbuseReportResponse201]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: RecordAbuseReportBody,
) -> Error | RecordAbuseReportResponse200 | RecordAbuseReportResponse201 | None:
    """Record an abuse report a staff member has received (staff).

     The intake path for a provider notice that arrived by email or portal. Requires staff +
    `abuse.manage` — deliberately NOT `abuse.view`: reading the queue and putting a row into it are
    different acts, because recording starts a deadline against a customer's site and can lead to a
    suspension.

    Recording NEVER suspends the site. Providers forward complaints they have not adjudicated, so
    suspension stays a separate, explicitly-permissioned decision.

    Idempotent on `provider_ref` when one is supplied: a re-delivery of the same complaint returns the
    existing report with `created: false` and HTTP 200 rather than growing the queue. With no reference
    the report is stored, because a re-delivery and a genuine second complaint are indistinguishable and
    silently collapsing two real ones is unrecoverable.

    Args:
        body (RecordAbuseReportBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RecordAbuseReportResponse200 | RecordAbuseReportResponse201
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
