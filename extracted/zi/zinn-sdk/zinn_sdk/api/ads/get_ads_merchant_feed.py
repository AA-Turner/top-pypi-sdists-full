from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_ads_merchant_feed_response_200 import GetAdsMerchantFeedResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/merchant-feed".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetAdsMerchantFeedResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAdsMerchantFeedResponse200.from_dict(response.json())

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
) -> Response[Error | GetAdsMerchantFeedResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetAdsMerchantFeedResponse200]:
    """The account's Shopping + Merchant Center feed audit (za-188).

     Gated on `ads.view`. The settings and the last daily audit of the product feed: products the network
    disapproved or limited (missing GTIN, price or availability mismatch, policy, landing page), our own
    landing-page read of every product that spent, out-of-stock products still spending (linked to the
    stock pause), and product-level waste — spend with no sale over the threshold (the customer's own,
    or Recommended: the account's own cost per sale) — with each exclusion queued for approval. Read
    from our own row; the audit runs in the connection's daily Temporal child, never in the request
    (docs/1006 §80).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsMerchantFeedResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetAdsMerchantFeedResponse200 | None:
    """The account's Shopping + Merchant Center feed audit (za-188).

     Gated on `ads.view`. The settings and the last daily audit of the product feed: products the network
    disapproved or limited (missing GTIN, price or availability mismatch, policy, landing page), our own
    landing-page read of every product that spent, out-of-stock products still spending (linked to the
    stock pause), and product-level waste — spend with no sale over the threshold (the customer's own,
    or Recommended: the account's own cost per sale) — with each exclusion queued for approval. Read
    from our own row; the audit runs in the connection's daily Temporal child, never in the request
    (docs/1006 §80).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsMerchantFeedResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetAdsMerchantFeedResponse200]:
    """The account's Shopping + Merchant Center feed audit (za-188).

     Gated on `ads.view`. The settings and the last daily audit of the product feed: products the network
    disapproved or limited (missing GTIN, price or availability mismatch, policy, landing page), our own
    landing-page read of every product that spent, out-of-stock products still spending (linked to the
    stock pause), and product-level waste — spend with no sale over the threshold (the customer's own,
    or Recommended: the account's own cost per sale) — with each exclusion queued for approval. Read
    from our own row; the audit runs in the connection's daily Temporal child, never in the request
    (docs/1006 §80).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsMerchantFeedResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetAdsMerchantFeedResponse200 | None:
    """The account's Shopping + Merchant Center feed audit (za-188).

     Gated on `ads.view`. The settings and the last daily audit of the product feed: products the network
    disapproved or limited (missing GTIN, price or availability mismatch, policy, landing page), our own
    landing-page read of every product that spent, out-of-stock products still spending (linked to the
    stock pause), and product-level waste — spend with no sale over the threshold (the customer's own,
    or Recommended: the account's own cost per sale) — with each exclusion queued for approval. Read
    from our own row; the audit runs in the connection's daily Temporal child, never in the request
    (docs/1006 §80).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsMerchantFeedResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
