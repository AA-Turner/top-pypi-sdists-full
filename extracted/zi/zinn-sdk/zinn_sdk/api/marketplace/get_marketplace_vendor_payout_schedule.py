from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_payout_schedule import MarketplacePayoutSchedule
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/vendor/payout-schedule",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplacePayoutSchedule | None:
    if response.status_code == 200:
        response_200 = MarketplacePayoutSchedule.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarketplacePayoutSchedule]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MarketplacePayoutSchedule]:
    """When the next payout run is, the minimum, and the instant tier.

     Payouts run automatically on Fridays at 10:00 UTC with a US$50 minimum (owner ruling 2026-10-25). A
    seller in the instant tier — 20+ completed orders and no refund, dispute or chargeback in the last
    90 days — is paid when each sale completes. Evaluated live.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePayoutSchedule]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | MarketplacePayoutSchedule | None:
    """When the next payout run is, the minimum, and the instant tier.

     Payouts run automatically on Fridays at 10:00 UTC with a US$50 minimum (owner ruling 2026-10-25). A
    seller in the instant tier — 20+ completed orders and no refund, dispute or chargeback in the last
    90 days — is paid when each sale completes. Evaluated live.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePayoutSchedule
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MarketplacePayoutSchedule]:
    """When the next payout run is, the minimum, and the instant tier.

     Payouts run automatically on Fridays at 10:00 UTC with a US$50 minimum (owner ruling 2026-10-25). A
    seller in the instant tier — 20+ completed orders and no refund, dispute or chargeback in the last
    90 days — is paid when each sale completes. Evaluated live.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePayoutSchedule]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | MarketplacePayoutSchedule | None:
    """When the next payout run is, the minimum, and the instant tier.

     Payouts run automatically on Fridays at 10:00 UTC with a US$50 minimum (owner ruling 2026-10-25). A
    seller in the instant tier — 20+ completed orders and no refund, dispute or chargeback in the last
    90 days — is paid when each sale completes. Evaluated live.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePayoutSchedule
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
