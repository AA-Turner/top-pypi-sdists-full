from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.product_line_list import ProductLineList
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
        "url": "/v1/catalog/product-lines",
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | Error | ProductLineList | None:
    if response.status_code == 200:
        response_200 = ProductLineList.from_dict(response.json())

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
) -> Response[Any | Error | ProductLineList]:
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
) -> Response[Any | Error | ProductLineList]:
    """List the active product lines.

     Returns every active product line (Footprint-Free, Mainstream, …) with its marketing feature list
    and the entitlement grants shared by every plan in the line. **Public** — prices and product
    definitions are public marketing data (docs/35 #19). Cacheable: the response carries a strong `ETag`
    and `Cache-Control: public, max-age=60`; send `If-None-Match` for a `304`.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | ProductLineList]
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
) -> Any | Error | ProductLineList | None:
    """List the active product lines.

     Returns every active product line (Footprint-Free, Mainstream, …) with its marketing feature list
    and the entitlement grants shared by every plan in the line. **Public** — prices and product
    definitions are public marketing data (docs/35 #19). Cacheable: the response carries a strong `ETag`
    and `Cache-Control: public, max-age=60`; send `If-None-Match` for a `304`.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | ProductLineList
    """

    return sync_detailed(
        client=client,
        if_none_match=if_none_match,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error | ProductLineList]:
    """List the active product lines.

     Returns every active product line (Footprint-Free, Mainstream, …) with its marketing feature list
    and the entitlement grants shared by every plan in the line. **Public** — prices and product
    definitions are public marketing data (docs/35 #19). Cacheable: the response carries a strong `ETag`
    and `Cache-Control: public, max-age=60`; send `If-None-Match` for a `304`.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | ProductLineList]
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
) -> Any | Error | ProductLineList | None:
    """List the active product lines.

     Returns every active product line (Footprint-Free, Mainstream, …) with its marketing feature list
    and the entitlement grants shared by every plan in the line. **Public** — prices and product
    definitions are public marketing data (docs/35 #19). Cacheable: the response carries a strong `ETag`
    and `Cache-Control: public, max-age=60`; send `If-None-Match` for a `304`.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | ProductLineList
    """

    return (
        await asyncio_detailed(
            client=client,
            if_none_match=if_none_match,
        )
    ).parsed
