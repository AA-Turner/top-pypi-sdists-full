from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.kb_admin_article_page import KbAdminArticlePage
from ...models.kb_article_status import KbArticleStatus
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: KbArticleStatus | Unset = UNSET,
    q: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    params["q"] = q

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/kb/articles",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | KbAdminArticlePage | None:
    if response.status_code == 200:
        response_200 = KbAdminArticlePage.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | KbAdminArticlePage]:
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
    status: KbArticleStatus | Unset = UNSET,
    q: str | Unset = UNSET,
) -> Response[Error | KbAdminArticlePage]:
    """List knowledge-base articles for authoring.

     The authoring queue — every article, draft and published, newest edit first. Staff only plus
    `kb.view`. ⛔ Unlike `listPublicKbArticles` this returns drafts, which is the whole point of it and
    the reason it is staff-gated. Each row carries `coverage`, counted with the **same predicate the
    public reader serves on** rather than from rows that exist, so a locale reported as covered is one a
    visitor actually receives (docs/28).

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (KbArticleStatus | Unset): Draft articles are invisible to the public surface
            entirely.
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | KbAdminArticlePage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        status=status,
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
    status: KbArticleStatus | Unset = UNSET,
    q: str | Unset = UNSET,
) -> Error | KbAdminArticlePage | None:
    """List knowledge-base articles for authoring.

     The authoring queue — every article, draft and published, newest edit first. Staff only plus
    `kb.view`. ⛔ Unlike `listPublicKbArticles` this returns drafts, which is the whole point of it and
    the reason it is staff-gated. Each row carries `coverage`, counted with the **same predicate the
    public reader serves on** rather than from rows that exist, so a locale reported as covered is one a
    visitor actually receives (docs/28).

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (KbArticleStatus | Unset): Draft articles are invisible to the public surface
            entirely.
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | KbAdminArticlePage
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        status=status,
        q=q,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: KbArticleStatus | Unset = UNSET,
    q: str | Unset = UNSET,
) -> Response[Error | KbAdminArticlePage]:
    """List knowledge-base articles for authoring.

     The authoring queue — every article, draft and published, newest edit first. Staff only plus
    `kb.view`. ⛔ Unlike `listPublicKbArticles` this returns drafts, which is the whole point of it and
    the reason it is staff-gated. Each row carries `coverage`, counted with the **same predicate the
    public reader serves on** rather than from rows that exist, so a locale reported as covered is one a
    visitor actually receives (docs/28).

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (KbArticleStatus | Unset): Draft articles are invisible to the public surface
            entirely.
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | KbAdminArticlePage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        status=status,
        q=q,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: KbArticleStatus | Unset = UNSET,
    q: str | Unset = UNSET,
) -> Error | KbAdminArticlePage | None:
    """List knowledge-base articles for authoring.

     The authoring queue — every article, draft and published, newest edit first. Staff only plus
    `kb.view`. ⛔ Unlike `listPublicKbArticles` this returns drafts, which is the whole point of it and
    the reason it is staff-gated. Each row carries `coverage`, counted with the **same predicate the
    public reader serves on** rather than from rows that exist, so a locale reported as covered is one a
    visitor actually receives (docs/28).

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (KbArticleStatus | Unset): Draft articles are invisible to the public surface
            entirely.
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | KbAdminArticlePage
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            status=status,
            q=q,
        )
    ).parsed
