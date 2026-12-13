from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_category_tree import MarketplaceCategoryTree
from ...types import UNSET, Response, Unset


def _get_kwargs(
    vertical: str,
    *,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/{vertical}/categories".format(
            vertical=quote(str(vertical), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceCategoryTree | None:
    if response.status_code == 200:
        response_200 = MarketplaceCategoryTree.from_dict(response.json())

        return response_200

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarketplaceCategoryTree]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    vertical: str,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error | MarketplaceCategoryTree]:
    """A storefront's category tree, with live listing counts.

     Members-only sections (adult) are absent for an anonymous caller and listed for a signed-in one
    (bearer token); such a response is Cache-Control private. Anonymous and single-variant (s1014 J08).
    Every category of this vertical that holds at least one live listing — its own or a descendant's —
    with its translated name, its `path` (pass it to `searchPublicMarketplace` as `category`), its depth
    and parent, and the live count. Read from the taxonomy and the storefront projection only; two
    queries whatever the tree's size.

    Args:
        vertical (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceCategoryTree]
    """

    kwargs = _get_kwargs(
        vertical=vertical,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    vertical: str,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | MarketplaceCategoryTree | None:
    """A storefront's category tree, with live listing counts.

     Members-only sections (adult) are absent for an anonymous caller and listed for a signed-in one
    (bearer token); such a response is Cache-Control private. Anonymous and single-variant (s1014 J08).
    Every category of this vertical that holds at least one live listing — its own or a descendant's —
    with its translated name, its `path` (pass it to `searchPublicMarketplace` as `category`), its depth
    and parent, and the live count. Read from the taxonomy and the storefront projection only; two
    queries whatever the tree's size.

    Args:
        vertical (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceCategoryTree
    """

    return sync_detailed(
        vertical=vertical,
        client=client,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    vertical: str,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error | MarketplaceCategoryTree]:
    """A storefront's category tree, with live listing counts.

     Members-only sections (adult) are absent for an anonymous caller and listed for a signed-in one
    (bearer token); such a response is Cache-Control private. Anonymous and single-variant (s1014 J08).
    Every category of this vertical that holds at least one live listing — its own or a descendant's —
    with its translated name, its `path` (pass it to `searchPublicMarketplace` as `category`), its depth
    and parent, and the live count. Read from the taxonomy and the storefront projection only; two
    queries whatever the tree's size.

    Args:
        vertical (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceCategoryTree]
    """

    kwargs = _get_kwargs(
        vertical=vertical,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    vertical: str,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | MarketplaceCategoryTree | None:
    """A storefront's category tree, with live listing counts.

     Members-only sections (adult) are absent for an anonymous caller and listed for a signed-in one
    (bearer token); such a response is Cache-Control private. Anonymous and single-variant (s1014 J08).
    Every category of this vertical that holds at least one live listing — its own or a descendant's —
    with its translated name, its `path` (pass it to `searchPublicMarketplace` as `category`), its depth
    and parent, and the live count. Read from the taxonomy and the storefront projection only; two
    queries whatever the tree's size.

    Args:
        vertical (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceCategoryTree
    """

    return (
        await asyncio_detailed(
            vertical=vertical,
            client=client,
            locale=locale,
        )
    ).parsed
