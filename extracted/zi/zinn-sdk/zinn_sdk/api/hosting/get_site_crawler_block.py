from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.crawler_block import CrawlerBlock
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/crawler-block".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> CrawlerBlock | Error | None:
    if response.status_code == 200:
        response_200 = CrawlerBlock.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CrawlerBlock | Error]:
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
) -> Response[CrawlerBlock | Error]:
    """Deprecated: get a site's blocked-crawler selection (use getCrawlerPolicy).

     Deprecated: `crawler-policy` is the one crawler endpoint and the dashboard calls only that. A second
    representation of the same policy as `crawler-policy`, not a second setting: this one carries just
    the customer-facing selection, while `crawler-policy` additionally returns the rendered server rules
    that MCP and the hosting worker consume. `available_bots` is the catalog of blockable SEO crawlers,
    which by construction contains no search engine — so a customer cannot de-index themselves here,
    because Googlebot and Bingbot are not in the list to choose from. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CrawlerBlock | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> CrawlerBlock | Error | None:
    """Deprecated: get a site's blocked-crawler selection (use getCrawlerPolicy).

     Deprecated: `crawler-policy` is the one crawler endpoint and the dashboard calls only that. A second
    representation of the same policy as `crawler-policy`, not a second setting: this one carries just
    the customer-facing selection, while `crawler-policy` additionally returns the rendered server rules
    that MCP and the hosting worker consume. `available_bots` is the catalog of blockable SEO crawlers,
    which by construction contains no search engine — so a customer cannot de-index themselves here,
    because Googlebot and Bingbot are not in the list to choose from. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CrawlerBlock | Error
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[CrawlerBlock | Error]:
    """Deprecated: get a site's blocked-crawler selection (use getCrawlerPolicy).

     Deprecated: `crawler-policy` is the one crawler endpoint and the dashboard calls only that. A second
    representation of the same policy as `crawler-policy`, not a second setting: this one carries just
    the customer-facing selection, while `crawler-policy` additionally returns the rendered server rules
    that MCP and the hosting worker consume. `available_bots` is the catalog of blockable SEO crawlers,
    which by construction contains no search engine — so a customer cannot de-index themselves here,
    because Googlebot and Bingbot are not in the list to choose from. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CrawlerBlock | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> CrawlerBlock | Error | None:
    """Deprecated: get a site's blocked-crawler selection (use getCrawlerPolicy).

     Deprecated: `crawler-policy` is the one crawler endpoint and the dashboard calls only that. A second
    representation of the same policy as `crawler-policy`, not a second setting: this one carries just
    the customer-facing selection, while `crawler-policy` additionally returns the rendered server rules
    that MCP and the hosting worker consume. `available_bots` is the catalog of blockable SEO crawlers,
    which by construction contains no search engine — so a customer cannot de-index themselves here,
    because Googlebot and Bingbot are not in the list to choose from. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CrawlerBlock | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
