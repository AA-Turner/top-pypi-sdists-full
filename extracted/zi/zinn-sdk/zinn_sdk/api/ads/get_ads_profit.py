from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_profit import AdsProfit
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/profit".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsProfit | Error | None:
    if response.status_code == 200:
        response_200 = AdsProfit.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdsProfit | Error]:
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
) -> Response[AdsProfit | Error]:
    """Profit bidding (POAS) — value basis, product costs, fee estimates and the margin sent.

     Gated on `ads.view` (docs/1006 §68, za-189). With `value_basis` `profit`, every checkout sale
    (Stripe, Paddle, Freemius) uploads to the network as its MARGIN: price minus the tax inside it, the
    provider's fee (reported by Paddle and Freemius, else the source's estimate), the product's cost
    (`products`, in the sale's currency, else `default_cost_bp` of the price) and any refund — so tROAS
    optimises profit, not revenue. `summary` is the last `summary.days` of checkout sales: revenue
    against the margin, per currency, and the products sold that have no cost yet. An account on a
    network other than Google or Microsoft is a `422` `refusal.adsconnect.platformNotSupported`; a write
    naming a duplicate or blank product, or another account's checkout source, is a `422`
    `refusal.adsconnect.profitBadSettings` (FIX-189).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsProfit | Error]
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
) -> AdsProfit | Error | None:
    """Profit bidding (POAS) — value basis, product costs, fee estimates and the margin sent.

     Gated on `ads.view` (docs/1006 §68, za-189). With `value_basis` `profit`, every checkout sale
    (Stripe, Paddle, Freemius) uploads to the network as its MARGIN: price minus the tax inside it, the
    provider's fee (reported by Paddle and Freemius, else the source's estimate), the product's cost
    (`products`, in the sale's currency, else `default_cost_bp` of the price) and any refund — so tROAS
    optimises profit, not revenue. `summary` is the last `summary.days` of checkout sales: revenue
    against the margin, per currency, and the products sold that have no cost yet. An account on a
    network other than Google or Microsoft is a `422` `refusal.adsconnect.platformNotSupported`; a write
    naming a duplicate or blank product, or another account's checkout source, is a `422`
    `refusal.adsconnect.profitBadSettings` (FIX-189).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsProfit | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsProfit | Error]:
    """Profit bidding (POAS) — value basis, product costs, fee estimates and the margin sent.

     Gated on `ads.view` (docs/1006 §68, za-189). With `value_basis` `profit`, every checkout sale
    (Stripe, Paddle, Freemius) uploads to the network as its MARGIN: price minus the tax inside it, the
    provider's fee (reported by Paddle and Freemius, else the source's estimate), the product's cost
    (`products`, in the sale's currency, else `default_cost_bp` of the price) and any refund — so tROAS
    optimises profit, not revenue. `summary` is the last `summary.days` of checkout sales: revenue
    against the margin, per currency, and the products sold that have no cost yet. An account on a
    network other than Google or Microsoft is a `422` `refusal.adsconnect.platformNotSupported`; a write
    naming a duplicate or blank product, or another account's checkout source, is a `422`
    `refusal.adsconnect.profitBadSettings` (FIX-189).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsProfit | Error]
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
) -> AdsProfit | Error | None:
    """Profit bidding (POAS) — value basis, product costs, fee estimates and the margin sent.

     Gated on `ads.view` (docs/1006 §68, za-189). With `value_basis` `profit`, every checkout sale
    (Stripe, Paddle, Freemius) uploads to the network as its MARGIN: price minus the tax inside it, the
    provider's fee (reported by Paddle and Freemius, else the source's estimate), the product's cost
    (`products`, in the sale's currency, else `default_cost_bp` of the price) and any refund — so tROAS
    optimises profit, not revenue. `summary` is the last `summary.days` of checkout sales: revenue
    against the margin, per currency, and the products sold that have no cost yet. An account on a
    network other than Google or Microsoft is a `422` `refusal.adsconnect.platformNotSupported`; a write
    naming a duplicate or blank product, or another account's checkout source, is a `422`
    `refusal.adsconnect.profitBadSettings` (FIX-189).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsProfit | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
