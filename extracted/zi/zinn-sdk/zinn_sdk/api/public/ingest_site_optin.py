from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_optin_ingest_result import SiteOptinIngestResult
from ...models.site_optin_tick import SiteOptinTick
from ...types import Response


def _get_kwargs(
    *,
    body: SiteOptinTick,
    x_zinn_cache_timestamp: str,
    x_zinn_cache_signature: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Zinn-Cache-Timestamp"] = str(x_zinn_cache_timestamp)

    headers["X-Zinn-Cache-Signature"] = str(x_zinn_cache_signature)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/site-optin/ingest",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteOptinIngestResult | None:
    if response.status_code == 200:
        response_200 = SiteOptinIngestResult.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = SiteOptinIngestResult.from_dict(response.json())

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
) -> Response[Error | SiteOptinIngestResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SiteOptinTick,
    x_zinn_cache_timestamp: str,
    x_zinn_cache_signature: str,
) -> Response[Error | SiteOptinIngestResult]:
    """Receive one ticked visitor offers box from a hosted site (signed webhook).

     What a hosted WordPress site POSTs when a visitor TICKED the offers box on a form. Signed with the
    same HMAC scheme as `ingestSiteLinks` (`X-Zinn-Cache-Timestamp`, `X-Zinn-Cache-Signature:
    sha256=<hex>` over `"<timestamp>\\n<body>"`). `202` = queued (stored asynchronously with its consent
    evidence); `200 accepted: false` = the box is off for this site, drop it. A replay with the same
    `idempotency_key` creates nothing new. The IP is hashed on arrival and never stored raw. Every
    refusal is uninformative on purpose (unknown host 404, bad signature 401).

    Args:
        x_zinn_cache_timestamp (str):
        x_zinn_cache_signature (str):
        body (SiteOptinTick):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteOptinIngestResult]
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
    body: SiteOptinTick,
    x_zinn_cache_timestamp: str,
    x_zinn_cache_signature: str,
) -> Error | SiteOptinIngestResult | None:
    """Receive one ticked visitor offers box from a hosted site (signed webhook).

     What a hosted WordPress site POSTs when a visitor TICKED the offers box on a form. Signed with the
    same HMAC scheme as `ingestSiteLinks` (`X-Zinn-Cache-Timestamp`, `X-Zinn-Cache-Signature:
    sha256=<hex>` over `"<timestamp>\\n<body>"`). `202` = queued (stored asynchronously with its consent
    evidence); `200 accepted: false` = the box is off for this site, drop it. A replay with the same
    `idempotency_key` creates nothing new. The IP is hashed on arrival and never stored raw. Every
    refusal is uninformative on purpose (unknown host 404, bad signature 401).

    Args:
        x_zinn_cache_timestamp (str):
        x_zinn_cache_signature (str):
        body (SiteOptinTick):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteOptinIngestResult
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
    body: SiteOptinTick,
    x_zinn_cache_timestamp: str,
    x_zinn_cache_signature: str,
) -> Response[Error | SiteOptinIngestResult]:
    """Receive one ticked visitor offers box from a hosted site (signed webhook).

     What a hosted WordPress site POSTs when a visitor TICKED the offers box on a form. Signed with the
    same HMAC scheme as `ingestSiteLinks` (`X-Zinn-Cache-Timestamp`, `X-Zinn-Cache-Signature:
    sha256=<hex>` over `"<timestamp>\\n<body>"`). `202` = queued (stored asynchronously with its consent
    evidence); `200 accepted: false` = the box is off for this site, drop it. A replay with the same
    `idempotency_key` creates nothing new. The IP is hashed on arrival and never stored raw. Every
    refusal is uninformative on purpose (unknown host 404, bad signature 401).

    Args:
        x_zinn_cache_timestamp (str):
        x_zinn_cache_signature (str):
        body (SiteOptinTick):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteOptinIngestResult]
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
    body: SiteOptinTick,
    x_zinn_cache_timestamp: str,
    x_zinn_cache_signature: str,
) -> Error | SiteOptinIngestResult | None:
    """Receive one ticked visitor offers box from a hosted site (signed webhook).

     What a hosted WordPress site POSTs when a visitor TICKED the offers box on a form. Signed with the
    same HMAC scheme as `ingestSiteLinks` (`X-Zinn-Cache-Timestamp`, `X-Zinn-Cache-Signature:
    sha256=<hex>` over `"<timestamp>\\n<body>"`). `202` = queued (stored asynchronously with its consent
    evidence); `200 accepted: false` = the box is off for this site, drop it. A replay with the same
    `idempotency_key` creates nothing new. The IP is hashed on arrival and never stored raw. Every
    refusal is uninformative on purpose (unknown host 404, bad signature 401).

    Args:
        x_zinn_cache_timestamp (str):
        x_zinn_cache_signature (str):
        body (SiteOptinTick):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteOptinIngestResult
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            x_zinn_cache_timestamp=x_zinn_cache_timestamp,
            x_zinn_cache_signature=x_zinn_cache_signature,
        )
    ).parsed
