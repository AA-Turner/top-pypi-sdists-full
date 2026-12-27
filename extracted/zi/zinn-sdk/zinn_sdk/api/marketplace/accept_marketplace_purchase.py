from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_purchase import MarketplacePurchase
from ...types import Response


def _get_kwargs(
    sale_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/purchases/{sale_id}/accept".format(
            sale_id=quote(str(sale_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplacePurchase | None:
    if response.status_code == 200:
        response_200 = MarketplacePurchase.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarketplacePurchase]:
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
) -> Response[Error | MarketplacePurchase]:
    """Accept delivery — the act that releases the seller's money.

     Requires `billing.payment.manage` in your organisation. The buyer's **explicit act**, and it is
    FINAL: it ends the refund window and releases the vendor's payout. The warning belongs on the
    client, before the button is pressed — an endpoint cannot warn anybody.

    Answers **200** on a replay as well as on the first call. The buyer's click and the auto-accept
    timer genuinely race, so acceptance converges rather than raising: a retried request from a client
    that already succeeded is not an error to that client, and the payable is released exactly once
    regardless.

    Scoped to the BUYER's org. A seller reaching for their own sale here gets a 404 — acceptance is the
    buyer's act alone, and a vendor who could press it would be paying themselves.

    Args:
        sale_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePurchase]
    """

    kwargs = _get_kwargs(
        sale_id=sale_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MarketplacePurchase | None:
    """Accept delivery — the act that releases the seller's money.

     Requires `billing.payment.manage` in your organisation. The buyer's **explicit act**, and it is
    FINAL: it ends the refund window and releases the vendor's payout. The warning belongs on the
    client, before the button is pressed — an endpoint cannot warn anybody.

    Answers **200** on a replay as well as on the first call. The buyer's click and the auto-accept
    timer genuinely race, so acceptance converges rather than raising: a retried request from a client
    that already succeeded is not an error to that client, and the payable is released exactly once
    regardless.

    Scoped to the BUYER's org. A seller reaching for their own sale here gets a 404 — acceptance is the
    buyer's act alone, and a vendor who could press it would be paying themselves.

    Args:
        sale_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePurchase
    """

    return sync_detailed(
        sale_id=sale_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MarketplacePurchase]:
    """Accept delivery — the act that releases the seller's money.

     Requires `billing.payment.manage` in your organisation. The buyer's **explicit act**, and it is
    FINAL: it ends the refund window and releases the vendor's payout. The warning belongs on the
    client, before the button is pressed — an endpoint cannot warn anybody.

    Answers **200** on a replay as well as on the first call. The buyer's click and the auto-accept
    timer genuinely race, so acceptance converges rather than raising: a retried request from a client
    that already succeeded is not an error to that client, and the payable is released exactly once
    regardless.

    Scoped to the BUYER's org. A seller reaching for their own sale here gets a 404 — acceptance is the
    buyer's act alone, and a vendor who could press it would be paying themselves.

    Args:
        sale_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePurchase]
    """

    kwargs = _get_kwargs(
        sale_id=sale_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MarketplacePurchase | None:
    """Accept delivery — the act that releases the seller's money.

     Requires `billing.payment.manage` in your organisation. The buyer's **explicit act**, and it is
    FINAL: it ends the refund window and releases the vendor's payout. The warning belongs on the
    client, before the button is pressed — an endpoint cannot warn anybody.

    Answers **200** on a replay as well as on the first call. The buyer's click and the auto-accept
    timer genuinely race, so acceptance converges rather than raising: a retried request from a client
    that already succeeded is not an error to that client, and the payable is released exactly once
    regardless.

    Scoped to the BUYER's org. A seller reaching for their own sale here gets a 404 — acceptance is the
    buyer's act alone, and a vendor who could press it would be paying themselves.

    Args:
        sale_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePurchase
    """

    return (
        await asyncio_detailed(
            sale_id=sale_id,
            client=client,
        )
    ).parsed
