from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ci_host_report_accepted import CiHostReportAccepted
from ...models.ci_host_report_input import CiHostReportInput
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: CiHostReportInput,
    x_zinn_timestamp: str,
    x_zinn_signature: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Zinn-Timestamp"] = str(x_zinn_timestamp)

    headers["X-Zinn-Signature"] = str(x_zinn_signature)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ci-fleet/report",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CiHostReportAccepted | Error | None:
    if response.status_code == 202:
        response_202 = CiHostReportAccepted.from_dict(response.json())

        return response_202

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CiHostReportAccepted | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CiHostReportInput,
    x_zinn_timestamp: str,
    x_zinn_signature: str,
) -> Response[CiHostReportAccepted | Error]:
    """One CI runner box reporting its own capacity (HMAC-signed).

     Written by `zinn-ci-health-report.timer` on each CI box every five minutes. The sender is a machine
    outside the cluster and holds no Zinn® principal, so the request is authenticated by an HMAC
    signature over `"<timestamp>\\n<body>"` in `X-Zinn-Signature`, with `X-Zinn-Timestamp` bounding
    replay to five minutes — the same scheme as `/v1/webhooks/inbound-email`.

    The box pushes rather than being scraped because it is outside the cluster with no inbound path, and
    — the property that decides it — **a box with zero inodes can still report its inode count**: `df`,
    `systemctl show` and `curl` need no disk write, while a design whose telemetry has to write a file
    is blind at exactly 100%.

    Every numeric field is nullable. A field the reporter could not read is `null` and is stored as
    `null`; it is never coerced to `0`, because 0% is what a healthy box looks like. If the ingest
    secret is not configured the endpoint answers `503` and stores nothing — it never accepts an
    unsigned report.

    Args:
        x_zinn_timestamp (str):
        x_zinn_signature (str):
        body (CiHostReportInput): ⛔ Every number is nullable on purpose. The reporter sends `null`
            for a field it could not read, and the engine stores `null` — never `0`, which is what a
            healthy box looks like.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CiHostReportAccepted | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        x_zinn_timestamp=x_zinn_timestamp,
        x_zinn_signature=x_zinn_signature,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: CiHostReportInput,
    x_zinn_timestamp: str,
    x_zinn_signature: str,
) -> CiHostReportAccepted | Error | None:
    """One CI runner box reporting its own capacity (HMAC-signed).

     Written by `zinn-ci-health-report.timer` on each CI box every five minutes. The sender is a machine
    outside the cluster and holds no Zinn® principal, so the request is authenticated by an HMAC
    signature over `"<timestamp>\\n<body>"` in `X-Zinn-Signature`, with `X-Zinn-Timestamp` bounding
    replay to five minutes — the same scheme as `/v1/webhooks/inbound-email`.

    The box pushes rather than being scraped because it is outside the cluster with no inbound path, and
    — the property that decides it — **a box with zero inodes can still report its inode count**: `df`,
    `systemctl show` and `curl` need no disk write, while a design whose telemetry has to write a file
    is blind at exactly 100%.

    Every numeric field is nullable. A field the reporter could not read is `null` and is stored as
    `null`; it is never coerced to `0`, because 0% is what a healthy box looks like. If the ingest
    secret is not configured the endpoint answers `503` and stores nothing — it never accepts an
    unsigned report.

    Args:
        x_zinn_timestamp (str):
        x_zinn_signature (str):
        body (CiHostReportInput): ⛔ Every number is nullable on purpose. The reporter sends `null`
            for a field it could not read, and the engine stores `null` — never `0`, which is what a
            healthy box looks like.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CiHostReportAccepted | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        x_zinn_timestamp=x_zinn_timestamp,
        x_zinn_signature=x_zinn_signature,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CiHostReportInput,
    x_zinn_timestamp: str,
    x_zinn_signature: str,
) -> Response[CiHostReportAccepted | Error]:
    """One CI runner box reporting its own capacity (HMAC-signed).

     Written by `zinn-ci-health-report.timer` on each CI box every five minutes. The sender is a machine
    outside the cluster and holds no Zinn® principal, so the request is authenticated by an HMAC
    signature over `"<timestamp>\\n<body>"` in `X-Zinn-Signature`, with `X-Zinn-Timestamp` bounding
    replay to five minutes — the same scheme as `/v1/webhooks/inbound-email`.

    The box pushes rather than being scraped because it is outside the cluster with no inbound path, and
    — the property that decides it — **a box with zero inodes can still report its inode count**: `df`,
    `systemctl show` and `curl` need no disk write, while a design whose telemetry has to write a file
    is blind at exactly 100%.

    Every numeric field is nullable. A field the reporter could not read is `null` and is stored as
    `null`; it is never coerced to `0`, because 0% is what a healthy box looks like. If the ingest
    secret is not configured the endpoint answers `503` and stores nothing — it never accepts an
    unsigned report.

    Args:
        x_zinn_timestamp (str):
        x_zinn_signature (str):
        body (CiHostReportInput): ⛔ Every number is nullable on purpose. The reporter sends `null`
            for a field it could not read, and the engine stores `null` — never `0`, which is what a
            healthy box looks like.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CiHostReportAccepted | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        x_zinn_timestamp=x_zinn_timestamp,
        x_zinn_signature=x_zinn_signature,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: CiHostReportInput,
    x_zinn_timestamp: str,
    x_zinn_signature: str,
) -> CiHostReportAccepted | Error | None:
    """One CI runner box reporting its own capacity (HMAC-signed).

     Written by `zinn-ci-health-report.timer` on each CI box every five minutes. The sender is a machine
    outside the cluster and holds no Zinn® principal, so the request is authenticated by an HMAC
    signature over `"<timestamp>\\n<body>"` in `X-Zinn-Signature`, with `X-Zinn-Timestamp` bounding
    replay to five minutes — the same scheme as `/v1/webhooks/inbound-email`.

    The box pushes rather than being scraped because it is outside the cluster with no inbound path, and
    — the property that decides it — **a box with zero inodes can still report its inode count**: `df`,
    `systemctl show` and `curl` need no disk write, while a design whose telemetry has to write a file
    is blind at exactly 100%.

    Every numeric field is nullable. A field the reporter could not read is `null` and is stored as
    `null`; it is never coerced to `0`, because 0% is what a healthy box looks like. If the ingest
    secret is not configured the endpoint answers `503` and stores nothing — it never accepts an
    unsigned report.

    Args:
        x_zinn_timestamp (str):
        x_zinn_signature (str):
        body (CiHostReportInput): ⛔ Every number is nullable on purpose. The reporter sends `null`
            for a field it could not read, and the engine stores `null` — never `0`, which is what a
            healthy box looks like.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CiHostReportAccepted | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            x_zinn_timestamp=x_zinn_timestamp,
            x_zinn_signature=x_zinn_signature,
        )
    ).parsed
