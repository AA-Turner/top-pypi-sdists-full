from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_link_guarantee import MarketplaceLinkGuarantee
from ...models.replace_marketplace_guaranteed_link_body import ReplaceMarketplaceGuaranteedLinkBody
from ...types import Response


def _get_kwargs(
    sale_id: UUID,
    *,
    body: ReplaceMarketplaceGuaranteedLinkBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/vendor/sales/{sale_id}/link-replacement".format(
            sale_id=quote(str(sale_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceLinkGuarantee | None:
    if response.status_code == 200:
        response_200 = MarketplaceLinkGuarantee.from_dict(response.json())

        return response_200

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
) -> Response[Error | MarketplaceLinkGuarantee]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReplaceMarketplaceGuaranteedLinkBody,
) -> Response[Error | MarketplaceLinkGuarantee]:
    """Replace a guaranteed link that has stopped reading, with a new page.

     Requires `marketplace.sell` in the seller's organisation. Owner [A282]/[A283]. A guaranteed link
    that is `failing` or `replacement_due` is replaced by the seller with the address of a page that
    carries it. The page is read in this request and saved only if the link to the buyer's page is on
    it; the row is then `live` again and the buyer is told. Scoped to the SELLER's org.

    Args:
        sale_id (UUID):
        body (ReplaceMarketplaceGuaranteedLinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceLinkGuarantee]
    """

    kwargs = _get_kwargs(
        sale_id=sale_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReplaceMarketplaceGuaranteedLinkBody,
) -> Error | MarketplaceLinkGuarantee | None:
    """Replace a guaranteed link that has stopped reading, with a new page.

     Requires `marketplace.sell` in the seller's organisation. Owner [A282]/[A283]. A guaranteed link
    that is `failing` or `replacement_due` is replaced by the seller with the address of a page that
    carries it. The page is read in this request and saved only if the link to the buyer's page is on
    it; the row is then `live` again and the buyer is told. Scoped to the SELLER's org.

    Args:
        sale_id (UUID):
        body (ReplaceMarketplaceGuaranteedLinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceLinkGuarantee
    """

    return sync_detailed(
        sale_id=sale_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReplaceMarketplaceGuaranteedLinkBody,
) -> Response[Error | MarketplaceLinkGuarantee]:
    """Replace a guaranteed link that has stopped reading, with a new page.

     Requires `marketplace.sell` in the seller's organisation. Owner [A282]/[A283]. A guaranteed link
    that is `failing` or `replacement_due` is replaced by the seller with the address of a page that
    carries it. The page is read in this request and saved only if the link to the buyer's page is on
    it; the row is then `live` again and the buyer is told. Scoped to the SELLER's org.

    Args:
        sale_id (UUID):
        body (ReplaceMarketplaceGuaranteedLinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceLinkGuarantee]
    """

    kwargs = _get_kwargs(
        sale_id=sale_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReplaceMarketplaceGuaranteedLinkBody,
) -> Error | MarketplaceLinkGuarantee | None:
    """Replace a guaranteed link that has stopped reading, with a new page.

     Requires `marketplace.sell` in the seller's organisation. Owner [A282]/[A283]. A guaranteed link
    that is `failing` or `replacement_due` is replaced by the seller with the address of a page that
    carries it. The page is read in this request and saved only if the link to the buyer's page is on
    it; the row is then `live` again and the buyer is told. Scoped to the SELLER's org.

    Args:
        sale_id (UUID):
        body (ReplaceMarketplaceGuaranteedLinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceLinkGuarantee
    """

    return (
        await asyncio_detailed(
            sale_id=sale_id,
            client=client,
            body=body,
        )
    ).parsed
