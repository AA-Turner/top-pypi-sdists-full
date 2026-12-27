from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.add_freelancer_portfolio_item_body import AddFreelancerPortfolioItemBody
from ...models.error import Error
from ...models.marketplace_portfolio_item import MarketplacePortfolioItem
from ...types import Response


def _get_kwargs(
    *,
    body: AddFreelancerPortfolioItemBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/freelancer/portfolio",
    }

    _kwargs["files"] = body.to_multipart()

    headers["Content-Type"] = "multipart/form-data; boundary=+++"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplacePortfolioItem | None:
    if response.status_code == 201:
        response_201 = MarketplacePortfolioItem.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarketplacePortfolioItem]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AddFreelancerPortfolioItemBody,
) -> Response[Error | MarketplacePortfolioItem]:
    """Add a piece of past work to your profile (up to 12).

     Requires `marketplace.sell` in the seller's organisation. Multipart. The optional picture is
    normalised and stored exactly like a listing picture (JPEG, PNG or WebP; served resized at the
    edge). A link must be https.

    Args:
        body (AddFreelancerPortfolioItemBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePortfolioItem]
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
    body: AddFreelancerPortfolioItemBody,
) -> Error | MarketplacePortfolioItem | None:
    """Add a piece of past work to your profile (up to 12).

     Requires `marketplace.sell` in the seller's organisation. Multipart. The optional picture is
    normalised and stored exactly like a listing picture (JPEG, PNG or WebP; served resized at the
    edge). A link must be https.

    Args:
        body (AddFreelancerPortfolioItemBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePortfolioItem
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AddFreelancerPortfolioItemBody,
) -> Response[Error | MarketplacePortfolioItem]:
    """Add a piece of past work to your profile (up to 12).

     Requires `marketplace.sell` in the seller's organisation. Multipart. The optional picture is
    normalised and stored exactly like a listing picture (JPEG, PNG or WebP; served resized at the
    edge). A link must be https.

    Args:
        body (AddFreelancerPortfolioItemBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePortfolioItem]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AddFreelancerPortfolioItemBody,
) -> Error | MarketplacePortfolioItem | None:
    """Add a piece of past work to your profile (up to 12).

     Requires `marketplace.sell` in the seller's organisation. Multipart. The optional picture is
    normalised and stored exactly like a listing picture (JPEG, PNG or WebP; served resized at the
    edge). A link must be https.

    Args:
        body (AddFreelancerPortfolioItemBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePortfolioItem
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
