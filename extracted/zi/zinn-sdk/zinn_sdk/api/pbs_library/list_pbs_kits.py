from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_pbs_kits_tier import ListPbsKitsTier
from ...models.pbs_kit_catalogue import PbsKitCatalogue
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    tier: ListPbsKitsTier | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_tier: str | Unset = UNSET
    if not isinstance(tier, Unset):
        json_tier = tier.value

    params["tier"] = json_tier

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/pbs-library/kits",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PbsKitCatalogue | None:
    if response.status_code == 200:
        response_200 = PbsKitCatalogue.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PbsKitCatalogue]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    tier: ListPbsKitsTier | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Response[Error | PbsKitCatalogue]:
    """List the Page Builder Sandwich website kits.

     Every kit with its pages (titles only), palette and preview. Public: with no token every Pro kit is
    listed with `locked: true` (the free plugin shows it greyed out with a Go Pro upsell, feature
    pbs-r2); with a Pro licence session `pro_unlocked` is true and nothing is locked. Budget 600/hour
    per IP.

    Args:
        tier (ListPbsKitsTier | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PbsKitCatalogue]
    """

    kwargs = _get_kwargs(
        tier=tier,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
    tier: ListPbsKitsTier | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Error | PbsKitCatalogue | None:
    """List the Page Builder Sandwich website kits.

     Every kit with its pages (titles only), palette and preview. Public: with no token every Pro kit is
    listed with `locked: true` (the free plugin shows it greyed out with a Go Pro upsell, feature
    pbs-r2); with a Pro licence session `pro_unlocked` is true and nothing is locked. Budget 600/hour
    per IP.

    Args:
        tier (ListPbsKitsTier | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PbsKitCatalogue
    """

    return sync_detailed(
        client=client,
        tier=tier,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    tier: ListPbsKitsTier | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Response[Error | PbsKitCatalogue]:
    """List the Page Builder Sandwich website kits.

     Every kit with its pages (titles only), palette and preview. Public: with no token every Pro kit is
    listed with `locked: true` (the free plugin shows it greyed out with a Go Pro upsell, feature
    pbs-r2); with a Pro licence session `pro_unlocked` is true and nothing is locked. Budget 600/hour
    per IP.

    Args:
        tier (ListPbsKitsTier | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PbsKitCatalogue]
    """

    kwargs = _get_kwargs(
        tier=tier,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    tier: ListPbsKitsTier | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Error | PbsKitCatalogue | None:
    """List the Page Builder Sandwich website kits.

     Every kit with its pages (titles only), palette and preview. Public: with no token every Pro kit is
    listed with `locked: true` (the free plugin shows it greyed out with a Go Pro upsell, feature
    pbs-r2); with a Pro licence session `pro_unlocked` is true and nothing is locked. Budget 600/hour
    per IP.

    Args:
        tier (ListPbsKitsTier | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PbsKitCatalogue
    """

    return (
        await asyncio_detailed(
            client=client,
            tier=tier,
            locale=locale,
        )
    ).parsed
