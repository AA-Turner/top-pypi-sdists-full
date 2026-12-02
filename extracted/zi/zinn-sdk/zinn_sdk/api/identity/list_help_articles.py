from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.kb_article_page import KbArticlePage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    locale: str | Unset = UNSET,
    category: str | Unset = UNSET,
    q: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    params["locale"] = locale

    params["category"] = category

    params["q"] = q

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/help/articles",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | KbArticlePage | None:
    if response.status_code == 200:
        response_200 = KbArticlePage.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | KbArticlePage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    locale: str | Unset = UNSET,
    category: str | Unset = UNSET,
    q: str | Unset = UNSET,
) -> Response[Error | KbArticlePage]:
    """Browse or search the help the signed-in caller may read.

     The panel's own help reader. The same published articles, search and page shape as `GET
    /v1/public/kb`, for the caller's organisation (`X-Zinn-Org` or `org_id`). A direct customer gets
    exactly the public answer. A reseller's client (ANS-146, owner Q135: "Help limited to what the
    reseller sells, under its brand") gets only the articles about product lines its reseller sells to
    it (the same predicate as the in-app catalogue and the cart), never our plugin, developer or
    reseller-programme guides, with every mark of ours voiced as the reseller's brand and every link to
    our sites made local (`/help?article=…`, a panel path) or reduced to its text.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        locale (str | Unset):
        category (str | Unset):
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | KbArticlePage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        locale=locale,
        category=category,
        q=q,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    locale: str | Unset = UNSET,
    category: str | Unset = UNSET,
    q: str | Unset = UNSET,
) -> Error | KbArticlePage | None:
    """Browse or search the help the signed-in caller may read.

     The panel's own help reader. The same published articles, search and page shape as `GET
    /v1/public/kb`, for the caller's organisation (`X-Zinn-Org` or `org_id`). A direct customer gets
    exactly the public answer. A reseller's client (ANS-146, owner Q135: "Help limited to what the
    reseller sells, under its brand") gets only the articles about product lines its reseller sells to
    it (the same predicate as the in-app catalogue and the cart), never our plugin, developer or
    reseller-programme guides, with every mark of ours voiced as the reseller's brand and every link to
    our sites made local (`/help?article=…`, a panel path) or reduced to its text.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        locale (str | Unset):
        category (str | Unset):
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | KbArticlePage
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        locale=locale,
        category=category,
        q=q,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    locale: str | Unset = UNSET,
    category: str | Unset = UNSET,
    q: str | Unset = UNSET,
) -> Response[Error | KbArticlePage]:
    """Browse or search the help the signed-in caller may read.

     The panel's own help reader. The same published articles, search and page shape as `GET
    /v1/public/kb`, for the caller's organisation (`X-Zinn-Org` or `org_id`). A direct customer gets
    exactly the public answer. A reseller's client (ANS-146, owner Q135: "Help limited to what the
    reseller sells, under its brand") gets only the articles about product lines its reseller sells to
    it (the same predicate as the in-app catalogue and the cart), never our plugin, developer or
    reseller-programme guides, with every mark of ours voiced as the reseller's brand and every link to
    our sites made local (`/help?article=…`, a panel path) or reduced to its text.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        locale (str | Unset):
        category (str | Unset):
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | KbArticlePage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        locale=locale,
        category=category,
        q=q,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    locale: str | Unset = UNSET,
    category: str | Unset = UNSET,
    q: str | Unset = UNSET,
) -> Error | KbArticlePage | None:
    """Browse or search the help the signed-in caller may read.

     The panel's own help reader. The same published articles, search and page shape as `GET
    /v1/public/kb`, for the caller's organisation (`X-Zinn-Org` or `org_id`). A direct customer gets
    exactly the public answer. A reseller's client (ANS-146, owner Q135: "Help limited to what the
    reseller sells, under its brand") gets only the articles about product lines its reseller sells to
    it (the same predicate as the in-app catalogue and the cart), never our plugin, developer or
    reseller-programme guides, with every mark of ours voiced as the reseller's brand and every link to
    our sites made local (`/help?article=…`, a panel path) or reduced to its text.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        locale (str | Unset):
        category (str | Unset):
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | KbArticlePage
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            locale=locale,
            category=category,
            q=q,
        )
    ).parsed
