from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_payout_readiness import MarketplacePayoutReadiness
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/vendor/payout-readiness",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplacePayoutReadiness | None:
    if response.status_code == 200:
        response_200 = MarketplacePayoutReadiness.from_dict(response.json())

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
) -> Response[Error | MarketplacePayoutReadiness]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MarketplacePayoutReadiness]:
    """Whether money may leave the platform to this seller, and why not.

     docs/82 §7a: *"the vendor is told exactly why and what to do."*

    ⭐ The same computation the payout runner performs, rendered for the seller. One producer, two
    audiences — a screen that re-derived the reasons would drift from the gate, and the drift would show
    as a seller told they are ready while the runner refuses.

    ⛔ Verification is optional until the first payout and then mandatory. An unverified seller may list,
    sell and be accepted; it is the **payout** that is held, never the sale.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePayoutReadiness]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | MarketplacePayoutReadiness | None:
    """Whether money may leave the platform to this seller, and why not.

     docs/82 §7a: *"the vendor is told exactly why and what to do."*

    ⭐ The same computation the payout runner performs, rendered for the seller. One producer, two
    audiences — a screen that re-derived the reasons would drift from the gate, and the drift would show
    as a seller told they are ready while the runner refuses.

    ⛔ Verification is optional until the first payout and then mandatory. An unverified seller may list,
    sell and be accepted; it is the **payout** that is held, never the sale.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePayoutReadiness
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MarketplacePayoutReadiness]:
    """Whether money may leave the platform to this seller, and why not.

     docs/82 §7a: *"the vendor is told exactly why and what to do."*

    ⭐ The same computation the payout runner performs, rendered for the seller. One producer, two
    audiences — a screen that re-derived the reasons would drift from the gate, and the drift would show
    as a seller told they are ready while the runner refuses.

    ⛔ Verification is optional until the first payout and then mandatory. An unverified seller may list,
    sell and be accepted; it is the **payout** that is held, never the sale.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePayoutReadiness]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | MarketplacePayoutReadiness | None:
    """Whether money may leave the platform to this seller, and why not.

     docs/82 §7a: *"the vendor is told exactly why and what to do."*

    ⭐ The same computation the payout runner performs, rendered for the seller. One producer, two
    audiences — a screen that re-derived the reasons would drift from the gate, and the drift would show
    as a seller told they are ready while the runner refuses.

    ⛔ Verification is optional until the first payout and then mandatory. An unverified seller may list,
    sell and be accepted; it is the **payout** that is held, never the sale.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePayoutReadiness
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
