from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.crawler_policy_response import CrawlerPolicyResponse
from ...models.crawler_policy_write import CrawlerPolicyWrite
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: CrawlerPolicyWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/crawler-policy".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CrawlerPolicyResponse | Error | None:
    if response.status_code == 200:
        response_200 = CrawlerPolicyResponse.from_dict(response.json())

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
) -> Response[CrawlerPolicyResponse | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CrawlerPolicyWrite,
) -> Response[CrawlerPolicyResponse | Error]:
    """Set a site's SEO-crawler-blocking policy.

     Set which SEO crawlers to block (`blocked` is a list of crawler keys from the catalog). An unknown
    key is a `422`; a search engine has no key, so it can never be blocked. Publishes
    `site.crawler_policy_changed` so the server-level rules are re-written. The response answers at once
    with `enforcement.reason: pending` on a platform that can carry the rules; a background workflow
    writes the server and records the outcome, which the GET then returns (D30500). Requires
    `sites.crawler.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CrawlerPolicyWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CrawlerPolicyResponse | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CrawlerPolicyWrite,
) -> CrawlerPolicyResponse | Error | None:
    """Set a site's SEO-crawler-blocking policy.

     Set which SEO crawlers to block (`blocked` is a list of crawler keys from the catalog). An unknown
    key is a `422`; a search engine has no key, so it can never be blocked. Publishes
    `site.crawler_policy_changed` so the server-level rules are re-written. The response answers at once
    with `enforcement.reason: pending` on a platform that can carry the rules; a background workflow
    writes the server and records the outcome, which the GET then returns (D30500). Requires
    `sites.crawler.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CrawlerPolicyWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CrawlerPolicyResponse | Error
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CrawlerPolicyWrite,
) -> Response[CrawlerPolicyResponse | Error]:
    """Set a site's SEO-crawler-blocking policy.

     Set which SEO crawlers to block (`blocked` is a list of crawler keys from the catalog). An unknown
    key is a `422`; a search engine has no key, so it can never be blocked. Publishes
    `site.crawler_policy_changed` so the server-level rules are re-written. The response answers at once
    with `enforcement.reason: pending` on a platform that can carry the rules; a background workflow
    writes the server and records the outcome, which the GET then returns (D30500). Requires
    `sites.crawler.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CrawlerPolicyWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CrawlerPolicyResponse | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CrawlerPolicyWrite,
) -> CrawlerPolicyResponse | Error | None:
    """Set a site's SEO-crawler-blocking policy.

     Set which SEO crawlers to block (`blocked` is a list of crawler keys from the catalog). An unknown
    key is a `422`; a search engine has no key, so it can never be blocked. Publishes
    `site.crawler_policy_changed` so the server-level rules are re-written. The response answers at once
    with `enforcement.reason: pending` on a platform that can carry the rules; a background workflow
    writes the server and records the outcome, which the GET then returns (D30500). Requires
    `sites.crawler.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CrawlerPolicyWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CrawlerPolicyResponse | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
