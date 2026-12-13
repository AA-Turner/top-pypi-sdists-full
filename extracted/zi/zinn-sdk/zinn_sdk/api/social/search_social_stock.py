from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.search_social_stock_source import SearchSocialStockSource
from ...models.social_stock_page import SocialStockPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    q: str,
    page: int | Unset = 1,
    locale: str | Unset = "en",
    source: SearchSocialStockSource | Unset = SearchSocialStockSource.WIKIMEDIA,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["q"] = q

    params["page"] = page

    params["locale"] = locale

    json_source: str | Unset = UNSET
    if not isinstance(source, Unset):
        json_source = source.value

    params["source"] = json_source

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/social/stock",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SocialStockPage | None:
    if response.status_code == 200:
        response_200 = SocialStockPage.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SocialStockPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    q: str,
    page: int | Unset = 1,
    locale: str | Unset = "en",
    source: SearchSocialStockSource | Unset = SearchSocialStockSource.WIKIMEDIA,
) -> Response[Error | SocialStockPage]:
    """Search free-to-post stock images for the media library. Nothing is stored or billed.

     Results come from Wikimedia Commons (keyless, the default) or Pixabay (`source=pixabay`, once the
    engine holds a key, matrix row 12) and carry only licences a business
    may post: CC0, public domain, CC BY, CC BY-SA and the Pixabay Content License. Each item
    has its author, licence and a ready `credit` line. 24 per page, up to page 50; a search
    is cached for an hour (Pixabay: 24 hours, its API terms); an empty page only 5 minutes. A source
    that does not answer is
    a 503; a source this engine cannot search is a 422. Needs `syndication:view`.

    Args:
        q (str):
        page (int | Unset):  Default: 1.
        locale (str | Unset):  Default: 'en'.
        source (SearchSocialStockSource | Unset):  Default: SearchSocialStockSource.WIKIMEDIA.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialStockPage]
    """

    kwargs = _get_kwargs(
        q=q,
        page=page,
        locale=locale,
        source=source,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    q: str,
    page: int | Unset = 1,
    locale: str | Unset = "en",
    source: SearchSocialStockSource | Unset = SearchSocialStockSource.WIKIMEDIA,
) -> Error | SocialStockPage | None:
    """Search free-to-post stock images for the media library. Nothing is stored or billed.

     Results come from Wikimedia Commons (keyless, the default) or Pixabay (`source=pixabay`, once the
    engine holds a key, matrix row 12) and carry only licences a business
    may post: CC0, public domain, CC BY, CC BY-SA and the Pixabay Content License. Each item
    has its author, licence and a ready `credit` line. 24 per page, up to page 50; a search
    is cached for an hour (Pixabay: 24 hours, its API terms); an empty page only 5 minutes. A source
    that does not answer is
    a 503; a source this engine cannot search is a 422. Needs `syndication:view`.

    Args:
        q (str):
        page (int | Unset):  Default: 1.
        locale (str | Unset):  Default: 'en'.
        source (SearchSocialStockSource | Unset):  Default: SearchSocialStockSource.WIKIMEDIA.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialStockPage
    """

    return sync_detailed(
        client=client,
        q=q,
        page=page,
        locale=locale,
        source=source,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    q: str,
    page: int | Unset = 1,
    locale: str | Unset = "en",
    source: SearchSocialStockSource | Unset = SearchSocialStockSource.WIKIMEDIA,
) -> Response[Error | SocialStockPage]:
    """Search free-to-post stock images for the media library. Nothing is stored or billed.

     Results come from Wikimedia Commons (keyless, the default) or Pixabay (`source=pixabay`, once the
    engine holds a key, matrix row 12) and carry only licences a business
    may post: CC0, public domain, CC BY, CC BY-SA and the Pixabay Content License. Each item
    has its author, licence and a ready `credit` line. 24 per page, up to page 50; a search
    is cached for an hour (Pixabay: 24 hours, its API terms); an empty page only 5 minutes. A source
    that does not answer is
    a 503; a source this engine cannot search is a 422. Needs `syndication:view`.

    Args:
        q (str):
        page (int | Unset):  Default: 1.
        locale (str | Unset):  Default: 'en'.
        source (SearchSocialStockSource | Unset):  Default: SearchSocialStockSource.WIKIMEDIA.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialStockPage]
    """

    kwargs = _get_kwargs(
        q=q,
        page=page,
        locale=locale,
        source=source,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    q: str,
    page: int | Unset = 1,
    locale: str | Unset = "en",
    source: SearchSocialStockSource | Unset = SearchSocialStockSource.WIKIMEDIA,
) -> Error | SocialStockPage | None:
    """Search free-to-post stock images for the media library. Nothing is stored or billed.

     Results come from Wikimedia Commons (keyless, the default) or Pixabay (`source=pixabay`, once the
    engine holds a key, matrix row 12) and carry only licences a business
    may post: CC0, public domain, CC BY, CC BY-SA and the Pixabay Content License. Each item
    has its author, licence and a ready `credit` line. 24 per page, up to page 50; a search
    is cached for an hour (Pixabay: 24 hours, its API terms); an empty page only 5 minutes. A source
    that does not answer is
    a 503; a source this engine cannot search is a 422. Needs `syndication:view`.

    Args:
        q (str):
        page (int | Unset):  Default: 1.
        locale (str | Unset):  Default: 'en'.
        source (SearchSocialStockSource | Unset):  Default: SearchSocialStockSource.WIKIMEDIA.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialStockPage
    """

    return (
        await asyncio_detailed(
            client=client,
            q=q,
            page=page,
            locale=locale,
            source=source,
        )
    ).parsed
