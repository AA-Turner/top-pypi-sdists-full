from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.fx_rate_list import FxRateList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    if_none_match: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(if_none_match, Unset):
        headers["If-None-Match"] = str(if_none_match)

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/catalog/fx-rates",
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | Error | FxRateList | None:
    if response.status_code == 200:
        response_200 = FxRateList.from_dict(response.json())

        return response_200

    if response.status_code == 304:
        response_304 = cast(Any, None)
        return response_304

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | Error | FxRateList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error | FxRateList]:
    """List the current FX rates vs the USD base.

     The current stored exchange rates (each currency vs the USD base) the platform uses to derive per-
    currency prices, refreshed on a schedule (docs/29 §1-2). The frontend `CurrencySwitcher` and the
    admin helper lines (docs/29 §5) read these. **Public** reference data — no auth, no tenant scope.
    `rate_vs_usd` is a **string** decimal, never a JSON float, so no floating-point value ever
    represents the rate a price was derived from (§2.8). Empty until the first refresh runs (prices fall
    back to USD, never an error). Cacheable exactly like `listCatalogPlans`.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | FxRateList]
    """

    kwargs = _get_kwargs(
        if_none_match=if_none_match,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    if_none_match: str | Unset = UNSET,
) -> Any | Error | FxRateList | None:
    """List the current FX rates vs the USD base.

     The current stored exchange rates (each currency vs the USD base) the platform uses to derive per-
    currency prices, refreshed on a schedule (docs/29 §1-2). The frontend `CurrencySwitcher` and the
    admin helper lines (docs/29 §5) read these. **Public** reference data — no auth, no tenant scope.
    `rate_vs_usd` is a **string** decimal, never a JSON float, so no floating-point value ever
    represents the rate a price was derived from (§2.8). Empty until the first refresh runs (prices fall
    back to USD, never an error). Cacheable exactly like `listCatalogPlans`.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | FxRateList
    """

    return sync_detailed(
        client=client,
        if_none_match=if_none_match,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error | FxRateList]:
    """List the current FX rates vs the USD base.

     The current stored exchange rates (each currency vs the USD base) the platform uses to derive per-
    currency prices, refreshed on a schedule (docs/29 §1-2). The frontend `CurrencySwitcher` and the
    admin helper lines (docs/29 §5) read these. **Public** reference data — no auth, no tenant scope.
    `rate_vs_usd` is a **string** decimal, never a JSON float, so no floating-point value ever
    represents the rate a price was derived from (§2.8). Empty until the first refresh runs (prices fall
    back to USD, never an error). Cacheable exactly like `listCatalogPlans`.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | FxRateList]
    """

    kwargs = _get_kwargs(
        if_none_match=if_none_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    if_none_match: str | Unset = UNSET,
) -> Any | Error | FxRateList | None:
    """List the current FX rates vs the USD base.

     The current stored exchange rates (each currency vs the USD base) the platform uses to derive per-
    currency prices, refreshed on a schedule (docs/29 §1-2). The frontend `CurrencySwitcher` and the
    admin helper lines (docs/29 §5) read these. **Public** reference data — no auth, no tenant scope.
    `rate_vs_usd` is a **string** decimal, never a JSON float, so no floating-point value ever
    represents the rate a price was derived from (§2.8). Empty until the first refresh runs (prices fall
    back to USD, never an error). Cacheable exactly like `listCatalogPlans`.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | FxRateList
    """

    return (
        await asyncio_detailed(
            client=client,
            if_none_match=if_none_match,
        )
    ).parsed
