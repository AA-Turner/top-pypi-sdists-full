from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.kb_admin_article import KbAdminArticle
from ...types import Response


def _get_kwargs(
    article_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/admin/kb/articles/{article_id}".format(
            article_id=quote(str(article_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | KbAdminArticle | None:
    if response.status_code == 200:
        response_200 = KbAdminArticle.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | KbAdminArticle]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    article_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | KbAdminArticle]:
    """Take an article off the public site.

     ⛔ **Unpublishes; it does not destroy.** A deleted article is a `404` on a URL that AI answer engines
    and other people's posts may already cite, and its copy took 57 translations to produce — which are
    kept, so putting it back does not cost a full re-translation. Returns the article, now a draft.
    Staff only plus `kb.manage`.

    Args:
        article_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | KbAdminArticle]
    """

    kwargs = _get_kwargs(
        article_id=article_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    article_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | KbAdminArticle | None:
    """Take an article off the public site.

     ⛔ **Unpublishes; it does not destroy.** A deleted article is a `404` on a URL that AI answer engines
    and other people's posts may already cite, and its copy took 57 translations to produce — which are
    kept, so putting it back does not cost a full re-translation. Returns the article, now a draft.
    Staff only plus `kb.manage`.

    Args:
        article_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | KbAdminArticle
    """

    return sync_detailed(
        article_id=article_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    article_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | KbAdminArticle]:
    """Take an article off the public site.

     ⛔ **Unpublishes; it does not destroy.** A deleted article is a `404` on a URL that AI answer engines
    and other people's posts may already cite, and its copy took 57 translations to produce — which are
    kept, so putting it back does not cost a full re-translation. Returns the article, now a draft.
    Staff only plus `kb.manage`.

    Args:
        article_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | KbAdminArticle]
    """

    kwargs = _get_kwargs(
        article_id=article_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    article_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | KbAdminArticle | None:
    """Take an article off the public site.

     ⛔ **Unpublishes; it does not destroy.** A deleted article is a `404` on a URL that AI answer engines
    and other people's posts may already cite, and its copy took 57 translations to produce — which are
    kept, so putting it back does not cost a full re-translation. Returns the article, now a draft.
    Staff only plus `kb.manage`.

    Args:
        article_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | KbAdminArticle
    """

    return (
        await asyncio_detailed(
            article_id=article_id,
            client=client,
        )
    ).parsed
