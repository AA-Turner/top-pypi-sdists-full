from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_offer_order_list import SeoOfferOrderList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-connection/offers/orders",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoOfferOrderList | None:
    if response.status_code == 200:
        response_200 = SeoOfferOrderList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoOfferOrderList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Error | SeoOfferOrderList]:
    """The orders this site placed, with where each one is now.

     Newest first, at most 50. The status is read from the basket the order opened, the order the basket
    became and any marketplace sale behind it — `basket`, `awaiting_payment`, `payment_failed`, `paid`,
    `brief_needed`, `in_progress`, `delivered`, `done`, `disputed`, `cancelled`, `refunded`, `expired`,
    or `opened` for an offer that continues on a dashboard page instead of a basket.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoOfferOrderList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
) -> Error | SeoOfferOrderList | None:
    """The orders this site placed, with where each one is now.

     Newest first, at most 50. The status is read from the basket the order opened, the order the basket
    became and any marketplace sale behind it — `basket`, `awaiting_payment`, `payment_failed`, `paid`,
    `brief_needed`, `in_progress`, `delivered`, `done`, `disputed`, `cancelled`, `refunded`, `expired`,
    or `opened` for an offer that continues on a dashboard page instead of a basket.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoOfferOrderList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Error | SeoOfferOrderList]:
    """The orders this site placed, with where each one is now.

     Newest first, at most 50. The status is read from the basket the order opened, the order the basket
    became and any marketplace sale behind it — `basket`, `awaiting_payment`, `payment_failed`, `paid`,
    `brief_needed`, `in_progress`, `delivered`, `done`, `disputed`, `cancelled`, `refunded`, `expired`,
    or `opened` for an offer that continues on a dashboard page instead of a basket.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoOfferOrderList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
) -> Error | SeoOfferOrderList | None:
    """The orders this site placed, with where each one is now.

     Newest first, at most 50. The status is read from the basket the order opened, the order the basket
    became and any marketplace sale behind it — `basket`, `awaiting_payment`, `payment_failed`, `paid`,
    `brief_needed`, `in_progress`, `delivered`, `done`, `disputed`, `cancelled`, `refunded`, `expired`,
    or `opened` for an offer that continues on a dashboard page instead of a basket.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoOfferOrderList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
