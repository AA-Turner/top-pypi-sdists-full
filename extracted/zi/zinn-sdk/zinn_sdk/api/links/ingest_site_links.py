from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_link_receipt import SiteLinkReceipt
from ...models.site_link_report_request import SiteLinkReportRequest
from ...types import Response


def _get_kwargs(
    *,
    body: SiteLinkReportRequest,
    x_zinn_cache_timestamp: str,
    x_zinn_cache_signature: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Zinn-Cache-Timestamp"] = str(x_zinn_cache_timestamp)

    headers["X-Zinn-Cache-Signature"] = str(x_zinn_cache_signature)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/site-links/ingest",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteLinkReceipt | None:
    if response.status_code == 202:
        response_202 = SiteLinkReceipt.from_dict(response.json())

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
) -> Response[Error | SiteLinkReceipt]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SiteLinkReportRequest,
    x_zinn_cache_timestamp: str,
    x_zinn_cache_signature: str,
) -> Response[Error | SiteLinkReceipt]:
    """Receive one batch of a site's outbound-link scan (signed webhook).

     What a site's Zinn® plugin POSTs when its scheduled link scan runs: the posts it looked at, and for
    each one every outbound `<a>` tag it found, with how many times that tag appears in that post.

    **Machine-to-machine; there is no principal.** Authentication is the **same HMAC scheme**
    `ingestSiteEvents` uses — SHA-256 over `"<timestamp>\\n<body>"` in `X-Zinn-Cache-Signature`, with
    `X-Zinn-Cache-Timestamp` carrying the unix seconds, against a secret **derived** per site from the
    platform master key. ⛔ Deliberately not a second scheme: one secret, one derivation, one place for
    the two ends to agree. The organisation comes from the **resolved site** and never from the body.

    **A scan is a SNAPSHOT, delivered in batches.** One pass over a site carries one `scan_id` across as
    many requests as it takes; the request carrying `complete: true` triggers reconciliation, which
    deletes every post and placement for that site not stamped with that pass. ⛔ That is what makes a
    link the customer **removed** disappear from the report — an append-only index rots into a permanent
    overcount and looks authoritative while it does.

    ⛔ **An abandoned pass deletes nothing.** No completing batch, no sweep: the report goes stale rather
    than wrong-by-deletion.

    ⛔ **A batch from a superseded pass is ignored whole** and answers `ignored: true`. The plugin's POST
    is fire-and-forget with a two-second timeout, so a batch landing after the next cron tick has begun
    is expected; mixing it in would let a finished pass sweep away the live one's rows.

    **Every refusal is uninformative on purpose** — an unknown hostname is a bare `404` and a bad
    signature a bare `401`, because a chattier answer would tell anyone who can guess a hostname which
    domains this platform hosts.

    Args:
        x_zinn_cache_timestamp (str):
        x_zinn_cache_signature (str):
        body (SiteLinkReportRequest): One batch of a site's outbound-link scan. Many of these make
            one pass; they all carry the same `scan_id`, and the one with `complete: true` ends it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteLinkReceipt]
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
    body: SiteLinkReportRequest,
    x_zinn_cache_timestamp: str,
    x_zinn_cache_signature: str,
) -> Error | SiteLinkReceipt | None:
    """Receive one batch of a site's outbound-link scan (signed webhook).

     What a site's Zinn® plugin POSTs when its scheduled link scan runs: the posts it looked at, and for
    each one every outbound `<a>` tag it found, with how many times that tag appears in that post.

    **Machine-to-machine; there is no principal.** Authentication is the **same HMAC scheme**
    `ingestSiteEvents` uses — SHA-256 over `"<timestamp>\\n<body>"` in `X-Zinn-Cache-Signature`, with
    `X-Zinn-Cache-Timestamp` carrying the unix seconds, against a secret **derived** per site from the
    platform master key. ⛔ Deliberately not a second scheme: one secret, one derivation, one place for
    the two ends to agree. The organisation comes from the **resolved site** and never from the body.

    **A scan is a SNAPSHOT, delivered in batches.** One pass over a site carries one `scan_id` across as
    many requests as it takes; the request carrying `complete: true` triggers reconciliation, which
    deletes every post and placement for that site not stamped with that pass. ⛔ That is what makes a
    link the customer **removed** disappear from the report — an append-only index rots into a permanent
    overcount and looks authoritative while it does.

    ⛔ **An abandoned pass deletes nothing.** No completing batch, no sweep: the report goes stale rather
    than wrong-by-deletion.

    ⛔ **A batch from a superseded pass is ignored whole** and answers `ignored: true`. The plugin's POST
    is fire-and-forget with a two-second timeout, so a batch landing after the next cron tick has begun
    is expected; mixing it in would let a finished pass sweep away the live one's rows.

    **Every refusal is uninformative on purpose** — an unknown hostname is a bare `404` and a bad
    signature a bare `401`, because a chattier answer would tell anyone who can guess a hostname which
    domains this platform hosts.

    Args:
        x_zinn_cache_timestamp (str):
        x_zinn_cache_signature (str):
        body (SiteLinkReportRequest): One batch of a site's outbound-link scan. Many of these make
            one pass; they all carry the same `scan_id`, and the one with `complete: true` ends it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteLinkReceipt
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
    body: SiteLinkReportRequest,
    x_zinn_cache_timestamp: str,
    x_zinn_cache_signature: str,
) -> Response[Error | SiteLinkReceipt]:
    """Receive one batch of a site's outbound-link scan (signed webhook).

     What a site's Zinn® plugin POSTs when its scheduled link scan runs: the posts it looked at, and for
    each one every outbound `<a>` tag it found, with how many times that tag appears in that post.

    **Machine-to-machine; there is no principal.** Authentication is the **same HMAC scheme**
    `ingestSiteEvents` uses — SHA-256 over `"<timestamp>\\n<body>"` in `X-Zinn-Cache-Signature`, with
    `X-Zinn-Cache-Timestamp` carrying the unix seconds, against a secret **derived** per site from the
    platform master key. ⛔ Deliberately not a second scheme: one secret, one derivation, one place for
    the two ends to agree. The organisation comes from the **resolved site** and never from the body.

    **A scan is a SNAPSHOT, delivered in batches.** One pass over a site carries one `scan_id` across as
    many requests as it takes; the request carrying `complete: true` triggers reconciliation, which
    deletes every post and placement for that site not stamped with that pass. ⛔ That is what makes a
    link the customer **removed** disappear from the report — an append-only index rots into a permanent
    overcount and looks authoritative while it does.

    ⛔ **An abandoned pass deletes nothing.** No completing batch, no sweep: the report goes stale rather
    than wrong-by-deletion.

    ⛔ **A batch from a superseded pass is ignored whole** and answers `ignored: true`. The plugin's POST
    is fire-and-forget with a two-second timeout, so a batch landing after the next cron tick has begun
    is expected; mixing it in would let a finished pass sweep away the live one's rows.

    **Every refusal is uninformative on purpose** — an unknown hostname is a bare `404` and a bad
    signature a bare `401`, because a chattier answer would tell anyone who can guess a hostname which
    domains this platform hosts.

    Args:
        x_zinn_cache_timestamp (str):
        x_zinn_cache_signature (str):
        body (SiteLinkReportRequest): One batch of a site's outbound-link scan. Many of these make
            one pass; they all carry the same `scan_id`, and the one with `complete: true` ends it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteLinkReceipt]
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
    body: SiteLinkReportRequest,
    x_zinn_cache_timestamp: str,
    x_zinn_cache_signature: str,
) -> Error | SiteLinkReceipt | None:
    """Receive one batch of a site's outbound-link scan (signed webhook).

     What a site's Zinn® plugin POSTs when its scheduled link scan runs: the posts it looked at, and for
    each one every outbound `<a>` tag it found, with how many times that tag appears in that post.

    **Machine-to-machine; there is no principal.** Authentication is the **same HMAC scheme**
    `ingestSiteEvents` uses — SHA-256 over `"<timestamp>\\n<body>"` in `X-Zinn-Cache-Signature`, with
    `X-Zinn-Cache-Timestamp` carrying the unix seconds, against a secret **derived** per site from the
    platform master key. ⛔ Deliberately not a second scheme: one secret, one derivation, one place for
    the two ends to agree. The organisation comes from the **resolved site** and never from the body.

    **A scan is a SNAPSHOT, delivered in batches.** One pass over a site carries one `scan_id` across as
    many requests as it takes; the request carrying `complete: true` triggers reconciliation, which
    deletes every post and placement for that site not stamped with that pass. ⛔ That is what makes a
    link the customer **removed** disappear from the report — an append-only index rots into a permanent
    overcount and looks authoritative while it does.

    ⛔ **An abandoned pass deletes nothing.** No completing batch, no sweep: the report goes stale rather
    than wrong-by-deletion.

    ⛔ **A batch from a superseded pass is ignored whole** and answers `ignored: true`. The plugin's POST
    is fire-and-forget with a two-second timeout, so a batch landing after the next cron tick has begun
    is expected; mixing it in would let a finished pass sweep away the live one's rows.

    **Every refusal is uninformative on purpose** — an unknown hostname is a bare `404` and a bad
    signature a bare `401`, because a chattier answer would tell anyone who can guess a hostname which
    domains this platform hosts.

    Args:
        x_zinn_cache_timestamp (str):
        x_zinn_cache_signature (str):
        body (SiteLinkReportRequest): One batch of a site's outbound-link scan. Many of these make
            one pass; they all carry the same `scan_id`, and the one with `complete: true` ends it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteLinkReceipt
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            x_zinn_cache_timestamp=x_zinn_cache_timestamp,
            x_zinn_cache_signature=x_zinn_cache_signature,
        )
    ).parsed
