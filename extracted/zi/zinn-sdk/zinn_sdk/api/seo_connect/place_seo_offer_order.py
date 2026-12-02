from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_offer_order import SeoOfferOrder
from ...models.seo_offer_order_input import SeoOfferOrderInput
from ...types import Response


def _get_kwargs(
    *,
    body: SeoOfferOrderInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-connection/offers/orders",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SeoOfferOrder | None:
    if response.status_code == 201:
        response_201 = SeoOfferOrder.from_dict(response.json())

        return response_201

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
) -> Response[Error | SeoOfferOrder]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: SeoOfferOrderInput,
) -> Response[Error | SeoOfferOrder]:
    """Open the basket an offer's order needs. Charges nothing.

     Needs the `seo.run` scope. Puts the product in a NEW basket for the site's organization, priced by
    the basket from the live row (the request carries no amount), and answers the dashboard address
    where the person pays it, signed in, in a new tab. Nothing is charged, captured or authorised here.
    A marketplace product takes the chosen `package_id` (one of `listSeoOfferListings`); a domain takes
    the full `domain`; `context` carries the finding, the page, the anchor, a brief and the A/B
    `variant` the site showed. A service a person delivers (the done-for-you SEO-plugin migration)
    carries the site and its context to the staff task, and is refused with
    `refusal.seoOffers.notInGoodStanding` when the account is suspended or closed (§2.46).

    Args:
        body (SeoOfferOrderInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoOfferOrder]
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
    client: AuthenticatedClient,
    body: SeoOfferOrderInput,
) -> Error | SeoOfferOrder | None:
    """Open the basket an offer's order needs. Charges nothing.

     Needs the `seo.run` scope. Puts the product in a NEW basket for the site's organization, priced by
    the basket from the live row (the request carries no amount), and answers the dashboard address
    where the person pays it, signed in, in a new tab. Nothing is charged, captured or authorised here.
    A marketplace product takes the chosen `package_id` (one of `listSeoOfferListings`); a domain takes
    the full `domain`; `context` carries the finding, the page, the anchor, a brief and the A/B
    `variant` the site showed. A service a person delivers (the done-for-you SEO-plugin migration)
    carries the site and its context to the staff task, and is refused with
    `refusal.seoOffers.notInGoodStanding` when the account is suspended or closed (§2.46).

    Args:
        body (SeoOfferOrderInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoOfferOrder
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: SeoOfferOrderInput,
) -> Response[Error | SeoOfferOrder]:
    """Open the basket an offer's order needs. Charges nothing.

     Needs the `seo.run` scope. Puts the product in a NEW basket for the site's organization, priced by
    the basket from the live row (the request carries no amount), and answers the dashboard address
    where the person pays it, signed in, in a new tab. Nothing is charged, captured or authorised here.
    A marketplace product takes the chosen `package_id` (one of `listSeoOfferListings`); a domain takes
    the full `domain`; `context` carries the finding, the page, the anchor, a brief and the A/B
    `variant` the site showed. A service a person delivers (the done-for-you SEO-plugin migration)
    carries the site and its context to the staff task, and is refused with
    `refusal.seoOffers.notInGoodStanding` when the account is suspended or closed (§2.46).

    Args:
        body (SeoOfferOrderInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoOfferOrder]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: SeoOfferOrderInput,
) -> Error | SeoOfferOrder | None:
    """Open the basket an offer's order needs. Charges nothing.

     Needs the `seo.run` scope. Puts the product in a NEW basket for the site's organization, priced by
    the basket from the live row (the request carries no amount), and answers the dashboard address
    where the person pays it, signed in, in a new tab. Nothing is charged, captured or authorised here.
    A marketplace product takes the chosen `package_id` (one of `listSeoOfferListings`); a domain takes
    the full `domain`; `context` carries the finding, the page, the anchor, a brief and the A/B
    `variant` the site showed. A service a person delivers (the done-for-you SEO-plugin migration)
    carries the site and its context to the staff task, and is refused with
    `refusal.seoOffers.notInGoodStanding` when the account is suspended or closed (§2.46).

    Args:
        body (SeoOfferOrderInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoOfferOrder
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
