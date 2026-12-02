from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_offer_key import SeoOfferKey
from ...models.seo_offer_listings import SeoOfferListings
from ...types import UNSET, Response, Unset


def _get_kwargs(
    offer: SeoOfferKey,
    product: str,
    *,
    q: str | Unset = UNSET,
    max_price_minor: int | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["q"] = q

    params["max_price_minor"] = max_price_minor

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-connection/offers/{offer}/{product}/listings".format(
            offer=quote(str(offer), safe=""),
            product=quote(str(product), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoOfferListings | None:
    if response.status_code == 200:
        response_200 = SeoOfferListings.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoOfferListings]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    offer: SeoOfferKey,
    product: str,
    *,
    client: AuthenticatedClient,
    q: str | Unset = UNSET,
    max_price_minor: int | Unset = UNSET,
) -> Response[Error | SeoOfferListings]:
    """The live marketplace listings a link, article, citation or expert offer sells.

     At most 24, cheapest package first, each with up to four packages on sale. Spends nothing.

    Args:
        offer (SeoOfferKey):
        product (str):
        q (str | Unset):
        max_price_minor (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoOfferListings]
    """

    kwargs = _get_kwargs(
        offer=offer,
        product=product,
        q=q,
        max_price_minor=max_price_minor,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    offer: SeoOfferKey,
    product: str,
    *,
    client: AuthenticatedClient,
    q: str | Unset = UNSET,
    max_price_minor: int | Unset = UNSET,
) -> Error | SeoOfferListings | None:
    """The live marketplace listings a link, article, citation or expert offer sells.

     At most 24, cheapest package first, each with up to four packages on sale. Spends nothing.

    Args:
        offer (SeoOfferKey):
        product (str):
        q (str | Unset):
        max_price_minor (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoOfferListings
    """

    return sync_detailed(
        offer=offer,
        product=product,
        client=client,
        q=q,
        max_price_minor=max_price_minor,
    ).parsed


async def asyncio_detailed(
    offer: SeoOfferKey,
    product: str,
    *,
    client: AuthenticatedClient,
    q: str | Unset = UNSET,
    max_price_minor: int | Unset = UNSET,
) -> Response[Error | SeoOfferListings]:
    """The live marketplace listings a link, article, citation or expert offer sells.

     At most 24, cheapest package first, each with up to four packages on sale. Spends nothing.

    Args:
        offer (SeoOfferKey):
        product (str):
        q (str | Unset):
        max_price_minor (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoOfferListings]
    """

    kwargs = _get_kwargs(
        offer=offer,
        product=product,
        q=q,
        max_price_minor=max_price_minor,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    offer: SeoOfferKey,
    product: str,
    *,
    client: AuthenticatedClient,
    q: str | Unset = UNSET,
    max_price_minor: int | Unset = UNSET,
) -> Error | SeoOfferListings | None:
    """The live marketplace listings a link, article, citation or expert offer sells.

     At most 24, cheapest package first, each with up to four packages on sale. Spends nothing.

    Args:
        offer (SeoOfferKey):
        product (str):
        q (str | Unset):
        max_price_minor (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoOfferListings
    """

    return (
        await asyncio_detailed(
            offer=offer,
            product=product,
            client=client,
            q=q,
            max_price_minor=max_price_minor,
        )
    ).parsed
