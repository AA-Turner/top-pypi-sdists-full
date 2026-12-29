from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_project_quote import MarketplaceProjectQuote
from ...models.quote_marketplace_project_body import QuoteMarketplaceProjectBody
from ...types import Response


def _get_kwargs(
    project_id: UUID,
    *,
    body: QuoteMarketplaceProjectBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/projects/{project_id}/quotes".format(
            project_id=quote(str(project_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceProjectQuote | None:
    if response.status_code == 201:
        response_201 = MarketplaceProjectQuote.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
) -> Response[Error | MarketplaceProjectQuote]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    project_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: QuoteMarketplaceProjectBody,
) -> Response[Error | MarketplaceProjectQuote]:
    """Quote on an open project (approved Zinner®).

     Requires `marketplace.sell` in the seller's organisation. The quote is sold under one of the
    freelancer's own LIVE listings in an SEO, link building, guest post, AI or development vertical, so
    commission, tax and the order rules come from that listing's type. The message opens (or continues)
    a `direct` thread with the buyer. One live quote per freelancer per project. New business here has
    moved to Zinn Hub®: `422` with detail code `MOVED_TO_ZINNHUB`, whose `message` is
    https://zinnhub.com/projects/ (or `CLOSED`, with no address, for a branded reseller's client).

    Args:
        project_id (UUID):
        body (QuoteMarketplaceProjectBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceProjectQuote]
    """

    kwargs = _get_kwargs(
        project_id=project_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    project_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: QuoteMarketplaceProjectBody,
) -> Error | MarketplaceProjectQuote | None:
    """Quote on an open project (approved Zinner®).

     Requires `marketplace.sell` in the seller's organisation. The quote is sold under one of the
    freelancer's own LIVE listings in an SEO, link building, guest post, AI or development vertical, so
    commission, tax and the order rules come from that listing's type. The message opens (or continues)
    a `direct` thread with the buyer. One live quote per freelancer per project. New business here has
    moved to Zinn Hub®: `422` with detail code `MOVED_TO_ZINNHUB`, whose `message` is
    https://zinnhub.com/projects/ (or `CLOSED`, with no address, for a branded reseller's client).

    Args:
        project_id (UUID):
        body (QuoteMarketplaceProjectBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceProjectQuote
    """

    return sync_detailed(
        project_id=project_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    project_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: QuoteMarketplaceProjectBody,
) -> Response[Error | MarketplaceProjectQuote]:
    """Quote on an open project (approved Zinner®).

     Requires `marketplace.sell` in the seller's organisation. The quote is sold under one of the
    freelancer's own LIVE listings in an SEO, link building, guest post, AI or development vertical, so
    commission, tax and the order rules come from that listing's type. The message opens (or continues)
    a `direct` thread with the buyer. One live quote per freelancer per project. New business here has
    moved to Zinn Hub®: `422` with detail code `MOVED_TO_ZINNHUB`, whose `message` is
    https://zinnhub.com/projects/ (or `CLOSED`, with no address, for a branded reseller's client).

    Args:
        project_id (UUID):
        body (QuoteMarketplaceProjectBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceProjectQuote]
    """

    kwargs = _get_kwargs(
        project_id=project_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    project_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: QuoteMarketplaceProjectBody,
) -> Error | MarketplaceProjectQuote | None:
    """Quote on an open project (approved Zinner®).

     Requires `marketplace.sell` in the seller's organisation. The quote is sold under one of the
    freelancer's own LIVE listings in an SEO, link building, guest post, AI or development vertical, so
    commission, tax and the order rules come from that listing's type. The message opens (or continues)
    a `direct` thread with the buyer. One live quote per freelancer per project. New business here has
    moved to Zinn Hub®: `422` with detail code `MOVED_TO_ZINNHUB`, whose `message` is
    https://zinnhub.com/projects/ (or `CLOSED`, with no address, for a branded reseller's client).

    Args:
        project_id (UUID):
        body (QuoteMarketplaceProjectBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceProjectQuote
    """

    return (
        await asyncio_detailed(
            project_id=project_id,
            client=client,
            body=body,
        )
    ).parsed
