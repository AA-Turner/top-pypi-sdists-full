from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_marketplace_search_log_days import GetMarketplaceSearchLogDays
from ...models.marketplace_search_log import MarketplaceSearchLog
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    vertical: str | Unset = UNSET,
    days: GetMarketplaceSearchLogDays | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["vertical"] = vertical

    json_days: int | Unset = UNSET
    if not isinstance(days, Unset):
        json_days = days.value

    params["days"] = json_days

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/marketplace/search-log",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceSearchLog | None:
    if response.status_code == 200:
        response_200 = MarketplaceSearchLog.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarketplaceSearchLog]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    vertical: str | Unset = UNSET,
    days: GetMarketplaceSearchLogDays | Unset = UNSET,
) -> Response[Error | MarketplaceSearchLog]:
    """What buyers searched the storefront for, and what came back empty.

     docs/83 §2a. Owner ask 2026-08-08: *"searches tracked and logged so we can see what people look
    for"*, with zero-result searches visible to staff.

    ⛔ **The rollup is written on the storefront's read path and read here and nowhere else.** A producer
    with no consumer is not a feature (CLAUDE.md §2.38), which is why this endpoint and the
    `#/marketplace-search` screen shipped in the same change as the writer.

    ⭐ **Two lists in one response, not two endpoints.** "What is popular" and "what found nothing" are
    the same question asked twice and a staff member wants both on one screen; two round trips would
    also let the halves disagree about the window they cover.

    ⚠️ Counted **per phrase per day**, not one row per search — bounded by how many different things
    people ask for rather than by traffic, which is what makes it safe on the most crawlable endpoint
    the platform owns.

    Args:
        vertical (str | Unset):
        days (GetMarketplaceSearchLogDays | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceSearchLog]
    """

    kwargs = _get_kwargs(
        vertical=vertical,
        days=days,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    vertical: str | Unset = UNSET,
    days: GetMarketplaceSearchLogDays | Unset = UNSET,
) -> Error | MarketplaceSearchLog | None:
    """What buyers searched the storefront for, and what came back empty.

     docs/83 §2a. Owner ask 2026-08-08: *"searches tracked and logged so we can see what people look
    for"*, with zero-result searches visible to staff.

    ⛔ **The rollup is written on the storefront's read path and read here and nowhere else.** A producer
    with no consumer is not a feature (CLAUDE.md §2.38), which is why this endpoint and the
    `#/marketplace-search` screen shipped in the same change as the writer.

    ⭐ **Two lists in one response, not two endpoints.** "What is popular" and "what found nothing" are
    the same question asked twice and a staff member wants both on one screen; two round trips would
    also let the halves disagree about the window they cover.

    ⚠️ Counted **per phrase per day**, not one row per search — bounded by how many different things
    people ask for rather than by traffic, which is what makes it safe on the most crawlable endpoint
    the platform owns.

    Args:
        vertical (str | Unset):
        days (GetMarketplaceSearchLogDays | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceSearchLog
    """

    return sync_detailed(
        client=client,
        vertical=vertical,
        days=days,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    vertical: str | Unset = UNSET,
    days: GetMarketplaceSearchLogDays | Unset = UNSET,
) -> Response[Error | MarketplaceSearchLog]:
    """What buyers searched the storefront for, and what came back empty.

     docs/83 §2a. Owner ask 2026-08-08: *"searches tracked and logged so we can see what people look
    for"*, with zero-result searches visible to staff.

    ⛔ **The rollup is written on the storefront's read path and read here and nowhere else.** A producer
    with no consumer is not a feature (CLAUDE.md §2.38), which is why this endpoint and the
    `#/marketplace-search` screen shipped in the same change as the writer.

    ⭐ **Two lists in one response, not two endpoints.** "What is popular" and "what found nothing" are
    the same question asked twice and a staff member wants both on one screen; two round trips would
    also let the halves disagree about the window they cover.

    ⚠️ Counted **per phrase per day**, not one row per search — bounded by how many different things
    people ask for rather than by traffic, which is what makes it safe on the most crawlable endpoint
    the platform owns.

    Args:
        vertical (str | Unset):
        days (GetMarketplaceSearchLogDays | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceSearchLog]
    """

    kwargs = _get_kwargs(
        vertical=vertical,
        days=days,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    vertical: str | Unset = UNSET,
    days: GetMarketplaceSearchLogDays | Unset = UNSET,
) -> Error | MarketplaceSearchLog | None:
    """What buyers searched the storefront for, and what came back empty.

     docs/83 §2a. Owner ask 2026-08-08: *"searches tracked and logged so we can see what people look
    for"*, with zero-result searches visible to staff.

    ⛔ **The rollup is written on the storefront's read path and read here and nowhere else.** A producer
    with no consumer is not a feature (CLAUDE.md §2.38), which is why this endpoint and the
    `#/marketplace-search` screen shipped in the same change as the writer.

    ⭐ **Two lists in one response, not two endpoints.** "What is popular" and "what found nothing" are
    the same question asked twice and a staff member wants both on one screen; two round trips would
    also let the halves disagree about the window they cover.

    ⚠️ Counted **per phrase per day**, not one row per search — bounded by how many different things
    people ask for rather than by traffic, which is what makes it safe on the most crawlable endpoint
    the platform owns.

    Args:
        vertical (str | Unset):
        days (GetMarketplaceSearchLogDays | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceSearchLog
    """

    return (
        await asyncio_detailed(
            client=client,
            vertical=vertical,
            days=days,
        )
    ).parsed
