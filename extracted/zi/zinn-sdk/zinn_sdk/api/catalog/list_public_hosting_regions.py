from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_public_hosting_regions_response_200 import ListPublicHostingRegionsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    product_line: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["product_line"] = product_line

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/catalog/regions",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | Error | ListPublicHostingRegionsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListPublicHostingRegionsResponse200.from_dict(response.json())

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
) -> Response[Any | Error | ListPublicHostingRegionsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
) -> Response[Any | Error | ListPublicHostingRegionsResponse200]:
    """List the cities we can host a new site in, for public pages.

     The anonymous twin of `listHostingRegions`, for marketing pages: the cities with capacity for a new
    site right now, by our own public `slug` (`nuremberg`). It carries **no** placement code — a
    supplier's zone token on a public page leaks our vendor inventory — so it cannot be used to order;
    use `listHostingRegions` for that. Cached publicly for 60 seconds with a strong ETag.

    Args:
        product_line (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | ListPublicHostingRegionsResponse200]
    """

    kwargs = _get_kwargs(
        product_line=product_line,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
) -> Any | Error | ListPublicHostingRegionsResponse200 | None:
    """List the cities we can host a new site in, for public pages.

     The anonymous twin of `listHostingRegions`, for marketing pages: the cities with capacity for a new
    site right now, by our own public `slug` (`nuremberg`). It carries **no** placement code — a
    supplier's zone token on a public page leaks our vendor inventory — so it cannot be used to order;
    use `listHostingRegions` for that. Cached publicly for 60 seconds with a strong ETag.

    Args:
        product_line (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | ListPublicHostingRegionsResponse200
    """

    return sync_detailed(
        client=client,
        product_line=product_line,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
) -> Response[Any | Error | ListPublicHostingRegionsResponse200]:
    """List the cities we can host a new site in, for public pages.

     The anonymous twin of `listHostingRegions`, for marketing pages: the cities with capacity for a new
    site right now, by our own public `slug` (`nuremberg`). It carries **no** placement code — a
    supplier's zone token on a public page leaks our vendor inventory — so it cannot be used to order;
    use `listHostingRegions` for that. Cached publicly for 60 seconds with a strong ETag.

    Args:
        product_line (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | ListPublicHostingRegionsResponse200]
    """

    kwargs = _get_kwargs(
        product_line=product_line,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
) -> Any | Error | ListPublicHostingRegionsResponse200 | None:
    """List the cities we can host a new site in, for public pages.

     The anonymous twin of `listHostingRegions`, for marketing pages: the cities with capacity for a new
    site right now, by our own public `slug` (`nuremberg`). It carries **no** placement code — a
    supplier's zone token on a public page leaks our vendor inventory — so it cannot be used to order;
    use `listHostingRegions` for that. Cached publicly for 60 seconds with a strong ETag.

    Args:
        product_line (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | ListPublicHostingRegionsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            product_line=product_line,
        )
    ).parsed
