from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_event_report import SiteEventReport
from ...models.site_event_report_request import SiteEventReportRequest
from ...types import Response


def _get_kwargs(
    *,
    body: SiteEventReportRequest,
    x_zinn_cache_timestamp: str,
    x_zinn_cache_signature: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Zinn-Cache-Timestamp"] = str(x_zinn_cache_timestamp)

    headers["X-Zinn-Cache-Signature"] = str(x_zinn_cache_signature)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/site-events/ingest",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteEventReport | None:
    if response.status_code == 202:
        response_202 = SiteEventReport.from_dict(response.json())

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
) -> Response[Error | SiteEventReport]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SiteEventReportRequest,
    x_zinn_cache_timestamp: str,
    x_zinn_cache_signature: str,
) -> Response[Error | SiteEventReport]:
    """Receive a site's report about its own changes (signed webhook).

     What a site's Zinn® plugin POSTs when something changed on it — a plugin activated or deactivated,
    core or a theme updated, a theme switched — plus the PHP version it is running.

    **Machine-to-machine; there is no principal.** WordPress is talking, not a person, so there is no
    session, no API key and no organisation header. Authentication is an **HMAC-SHA256** over
    `"<timestamp>\\n<body>"` in `X-Zinn-Cache-Signature` (`sha256=<hex>`), with `X-Zinn-Cache-Timestamp`
    carrying the unix seconds — the same scheme the plugin already uses for its cache-purge mirror.

    **The secret is derived, never stored.** The engine resolves `site` to a hosted site by primary
    domain, derives that site's webhook secret from the platform master key, and compares in constant
    time. The organisation comes from the **resolved site**: a valid signature proves the sender holds
    that site's secret and proves nothing whatsoever about any other tenant.

    **Every refusal is uninformative on purpose.** An unknown hostname is a bare `404` and a bad
    signature a bare `401`, because a chattier answer would tell anyone who can guess a hostname which
    domains this platform hosts.

    **Idempotent.** WordPress fires some of these hooks more than once per change and the POST is fire-
    and-forget, so a duplicate delivery is accepted with `stored: 0` rather than refused — replay safety
    lives in the database.

    Args:
        x_zinn_cache_timestamp (str):
        x_zinn_cache_signature (str):
        body (SiteEventReportRequest): What a site's Zinn® plugin reports about itself (docs/85
            §6.2).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteEventReport]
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
    body: SiteEventReportRequest,
    x_zinn_cache_timestamp: str,
    x_zinn_cache_signature: str,
) -> Error | SiteEventReport | None:
    """Receive a site's report about its own changes (signed webhook).

     What a site's Zinn® plugin POSTs when something changed on it — a plugin activated or deactivated,
    core or a theme updated, a theme switched — plus the PHP version it is running.

    **Machine-to-machine; there is no principal.** WordPress is talking, not a person, so there is no
    session, no API key and no organisation header. Authentication is an **HMAC-SHA256** over
    `"<timestamp>\\n<body>"` in `X-Zinn-Cache-Signature` (`sha256=<hex>`), with `X-Zinn-Cache-Timestamp`
    carrying the unix seconds — the same scheme the plugin already uses for its cache-purge mirror.

    **The secret is derived, never stored.** The engine resolves `site` to a hosted site by primary
    domain, derives that site's webhook secret from the platform master key, and compares in constant
    time. The organisation comes from the **resolved site**: a valid signature proves the sender holds
    that site's secret and proves nothing whatsoever about any other tenant.

    **Every refusal is uninformative on purpose.** An unknown hostname is a bare `404` and a bad
    signature a bare `401`, because a chattier answer would tell anyone who can guess a hostname which
    domains this platform hosts.

    **Idempotent.** WordPress fires some of these hooks more than once per change and the POST is fire-
    and-forget, so a duplicate delivery is accepted with `stored: 0` rather than refused — replay safety
    lives in the database.

    Args:
        x_zinn_cache_timestamp (str):
        x_zinn_cache_signature (str):
        body (SiteEventReportRequest): What a site's Zinn® plugin reports about itself (docs/85
            §6.2).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteEventReport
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
    body: SiteEventReportRequest,
    x_zinn_cache_timestamp: str,
    x_zinn_cache_signature: str,
) -> Response[Error | SiteEventReport]:
    """Receive a site's report about its own changes (signed webhook).

     What a site's Zinn® plugin POSTs when something changed on it — a plugin activated or deactivated,
    core or a theme updated, a theme switched — plus the PHP version it is running.

    **Machine-to-machine; there is no principal.** WordPress is talking, not a person, so there is no
    session, no API key and no organisation header. Authentication is an **HMAC-SHA256** over
    `"<timestamp>\\n<body>"` in `X-Zinn-Cache-Signature` (`sha256=<hex>`), with `X-Zinn-Cache-Timestamp`
    carrying the unix seconds — the same scheme the plugin already uses for its cache-purge mirror.

    **The secret is derived, never stored.** The engine resolves `site` to a hosted site by primary
    domain, derives that site's webhook secret from the platform master key, and compares in constant
    time. The organisation comes from the **resolved site**: a valid signature proves the sender holds
    that site's secret and proves nothing whatsoever about any other tenant.

    **Every refusal is uninformative on purpose.** An unknown hostname is a bare `404` and a bad
    signature a bare `401`, because a chattier answer would tell anyone who can guess a hostname which
    domains this platform hosts.

    **Idempotent.** WordPress fires some of these hooks more than once per change and the POST is fire-
    and-forget, so a duplicate delivery is accepted with `stored: 0` rather than refused — replay safety
    lives in the database.

    Args:
        x_zinn_cache_timestamp (str):
        x_zinn_cache_signature (str):
        body (SiteEventReportRequest): What a site's Zinn® plugin reports about itself (docs/85
            §6.2).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteEventReport]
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
    body: SiteEventReportRequest,
    x_zinn_cache_timestamp: str,
    x_zinn_cache_signature: str,
) -> Error | SiteEventReport | None:
    """Receive a site's report about its own changes (signed webhook).

     What a site's Zinn® plugin POSTs when something changed on it — a plugin activated or deactivated,
    core or a theme updated, a theme switched — plus the PHP version it is running.

    **Machine-to-machine; there is no principal.** WordPress is talking, not a person, so there is no
    session, no API key and no organisation header. Authentication is an **HMAC-SHA256** over
    `"<timestamp>\\n<body>"` in `X-Zinn-Cache-Signature` (`sha256=<hex>`), with `X-Zinn-Cache-Timestamp`
    carrying the unix seconds — the same scheme the plugin already uses for its cache-purge mirror.

    **The secret is derived, never stored.** The engine resolves `site` to a hosted site by primary
    domain, derives that site's webhook secret from the platform master key, and compares in constant
    time. The organisation comes from the **resolved site**: a valid signature proves the sender holds
    that site's secret and proves nothing whatsoever about any other tenant.

    **Every refusal is uninformative on purpose.** An unknown hostname is a bare `404` and a bad
    signature a bare `401`, because a chattier answer would tell anyone who can guess a hostname which
    domains this platform hosts.

    **Idempotent.** WordPress fires some of these hooks more than once per change and the POST is fire-
    and-forget, so a duplicate delivery is accepted with `stored: 0` rather than refused — replay safety
    lives in the database.

    Args:
        x_zinn_cache_timestamp (str):
        x_zinn_cache_signature (str):
        body (SiteEventReportRequest): What a site's Zinn® plugin reports about itself (docs/85
            §6.2).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteEventReport
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            x_zinn_cache_timestamp=x_zinn_cache_timestamp,
            x_zinn_cache_signature=x_zinn_cache_signature,
        )
    ).parsed
