from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_payout_settings import MarketplacePayoutSettings
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/marketplace/payout-settings",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplacePayoutSettings | None:
    if response.status_code == 200:
        response_200 = MarketplacePayoutSettings.from_dict(response.json())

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
) -> Response[Error | MarketplacePayoutSettings]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MarketplacePayoutSettings]:
    """The payout ceilings and the rails they apply to.

     docs/82 §10c #8 — $5,000 per payout and $20,000 per run, and both are ROWS an operator can change
    rather than constants in code (CLAUDE.md §2.35). A business number nobody can change without a
    deploy is one that will be wrong on the day it matters.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePayoutSettings]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | MarketplacePayoutSettings | None:
    """The payout ceilings and the rails they apply to.

     docs/82 §10c #8 — $5,000 per payout and $20,000 per run, and both are ROWS an operator can change
    rather than constants in code (CLAUDE.md §2.35). A business number nobody can change without a
    deploy is one that will be wrong on the day it matters.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePayoutSettings
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MarketplacePayoutSettings]:
    """The payout ceilings and the rails they apply to.

     docs/82 §10c #8 — $5,000 per payout and $20,000 per run, and both are ROWS an operator can change
    rather than constants in code (CLAUDE.md §2.35). A business number nobody can change without a
    deploy is one that will be wrong on the day it matters.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePayoutSettings]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | MarketplacePayoutSettings | None:
    """The payout ceilings and the rails they apply to.

     docs/82 §10c #8 — $5,000 per payout and $20,000 per run, and both are ROWS an operator can change
    rather than constants in code (CLAUDE.md §2.35). A business number nobody can change without a
    deploy is one that will be wrong on the day it matters.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePayoutSettings
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
