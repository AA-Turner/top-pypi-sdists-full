from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_payout_statement import MarketplacePayoutStatement
from ...types import Response


def _get_kwargs(
    payout_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/vendor/payouts/{payout_id}/statement".format(
            payout_id=quote(str(payout_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplacePayoutStatement | None:
    if response.status_code == 200:
        response_200 = MarketplacePayoutStatement.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarketplacePayoutStatement]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    payout_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MarketplacePayoutStatement]:
    """One paid payout's statement — also the self-billed invoice.

     docs/78 §11.4 + §13.2. Every paid payout has a statement listing each sale (gross, commission, net),
    the at-cost provider fee, what reached the seller, the method and the provider's reference. Under
    self-billing it doubles as the seller's invoice to us, numbered from the gapless `SBI` series. ⛔ A
    payout that is not paid has no statement (404), and another seller's payout is a 404, never a 403.

    Args:
        payout_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePayoutStatement]
    """

    kwargs = _get_kwargs(
        payout_id=payout_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    payout_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MarketplacePayoutStatement | None:
    """One paid payout's statement — also the self-billed invoice.

     docs/78 §11.4 + §13.2. Every paid payout has a statement listing each sale (gross, commission, net),
    the at-cost provider fee, what reached the seller, the method and the provider's reference. Under
    self-billing it doubles as the seller's invoice to us, numbered from the gapless `SBI` series. ⛔ A
    payout that is not paid has no statement (404), and another seller's payout is a 404, never a 403.

    Args:
        payout_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePayoutStatement
    """

    return sync_detailed(
        payout_id=payout_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    payout_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MarketplacePayoutStatement]:
    """One paid payout's statement — also the self-billed invoice.

     docs/78 §11.4 + §13.2. Every paid payout has a statement listing each sale (gross, commission, net),
    the at-cost provider fee, what reached the seller, the method and the provider's reference. Under
    self-billing it doubles as the seller's invoice to us, numbered from the gapless `SBI` series. ⛔ A
    payout that is not paid has no statement (404), and another seller's payout is a 404, never a 403.

    Args:
        payout_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePayoutStatement]
    """

    kwargs = _get_kwargs(
        payout_id=payout_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    payout_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MarketplacePayoutStatement | None:
    """One paid payout's statement — also the self-billed invoice.

     docs/78 §11.4 + §13.2. Every paid payout has a statement listing each sale (gross, commission, net),
    the at-cost provider fee, what reached the seller, the method and the provider's reference. Under
    self-billing it doubles as the seller's invoice to us, numbered from the gapless `SBI` series. ⛔ A
    payout that is not paid has no statement (404), and another seller's payout is a 404, never a 403.

    Args:
        payout_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePayoutStatement
    """

    return (
        await asyncio_detailed(
            payout_id=payout_id,
            client=client,
        )
    ).parsed
