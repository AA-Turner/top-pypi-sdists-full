from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_terms_response import ResellerTermsResponse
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
        "url": "/v1/catalog/reseller-terms",
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | Error | ResellerTermsResponse | None:
    if response.status_code == 200:
        response_200 = ResellerTermsResponse.from_dict(response.json())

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
) -> Response[Any | Error | ResellerTermsResponse]:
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
) -> Response[Any | Error | ResellerTermsResponse]:
    """The platform-wide reseller wholesale discount, per product line.

     The discount off list price that every reseller gets, per product line a reseller can sell, plus the
    discount on AI credit packs. **Public**: the reseller marketing pages state the discount model from
    this rather than from a typed percentage, because the discount is a dated wholesale-rate row that
    changes without a deploy. Only the platform-wide rates are returned; a reseller's own negotiated
    rate is never public. `discount_bps` is basis points (2500 = 25%). `scope` is
    `platform_product_line` when the line has its own rate, `platform` when it inherits the standard
    one, and empty when no rate is in force (the reseller then pays full list). `included_in_fair_use`
    marks a hosting line whose client plans cost a reseller on a flat tier nothing per client (owner
    answer A280). Cacheable: strong `ETag` and `Cache-Control: public, max-age=60`.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | ResellerTermsResponse]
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
) -> Any | Error | ResellerTermsResponse | None:
    """The platform-wide reseller wholesale discount, per product line.

     The discount off list price that every reseller gets, per product line a reseller can sell, plus the
    discount on AI credit packs. **Public**: the reseller marketing pages state the discount model from
    this rather than from a typed percentage, because the discount is a dated wholesale-rate row that
    changes without a deploy. Only the platform-wide rates are returned; a reseller's own negotiated
    rate is never public. `discount_bps` is basis points (2500 = 25%). `scope` is
    `platform_product_line` when the line has its own rate, `platform` when it inherits the standard
    one, and empty when no rate is in force (the reseller then pays full list). `included_in_fair_use`
    marks a hosting line whose client plans cost a reseller on a flat tier nothing per client (owner
    answer A280). Cacheable: strong `ETag` and `Cache-Control: public, max-age=60`.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | ResellerTermsResponse
    """

    return sync_detailed(
        client=client,
        if_none_match=if_none_match,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error | ResellerTermsResponse]:
    """The platform-wide reseller wholesale discount, per product line.

     The discount off list price that every reseller gets, per product line a reseller can sell, plus the
    discount on AI credit packs. **Public**: the reseller marketing pages state the discount model from
    this rather than from a typed percentage, because the discount is a dated wholesale-rate row that
    changes without a deploy. Only the platform-wide rates are returned; a reseller's own negotiated
    rate is never public. `discount_bps` is basis points (2500 = 25%). `scope` is
    `platform_product_line` when the line has its own rate, `platform` when it inherits the standard
    one, and empty when no rate is in force (the reseller then pays full list). `included_in_fair_use`
    marks a hosting line whose client plans cost a reseller on a flat tier nothing per client (owner
    answer A280). Cacheable: strong `ETag` and `Cache-Control: public, max-age=60`.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | ResellerTermsResponse]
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
) -> Any | Error | ResellerTermsResponse | None:
    """The platform-wide reseller wholesale discount, per product line.

     The discount off list price that every reseller gets, per product line a reseller can sell, plus the
    discount on AI credit packs. **Public**: the reseller marketing pages state the discount model from
    this rather than from a typed percentage, because the discount is a dated wholesale-rate row that
    changes without a deploy. Only the platform-wide rates are returned; a reseller's own negotiated
    rate is never public. `discount_bps` is basis points (2500 = 25%). `scope` is
    `platform_product_line` when the line has its own rate, `platform` when it inherits the standard
    one, and empty when no rate is in force (the reseller then pays full list). `included_in_fair_use`
    marks a hosting line whose client plans cost a reseller on a flat tier nothing per client (owner
    answer A280). Cacheable: strong `ETag` and `Cache-Control: public, max-age=60`.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | ResellerTermsResponse
    """

    return (
        await asyncio_detailed(
            client=client,
            if_none_match=if_none_match,
        )
    ).parsed
