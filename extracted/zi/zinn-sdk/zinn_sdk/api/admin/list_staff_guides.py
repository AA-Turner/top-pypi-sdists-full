from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.kb_article_page import KbArticlePage
from ...models.list_staff_guides_ordering import ListStaffGuidesOrdering
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    locale: str | Unset = UNSET,
    q: str | Unset = UNSET,
    ordering: ListStaffGuidesOrdering | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    params["locale"] = locale

    params["q"] = q

    json_ordering: str | Unset = UNSET
    if not isinstance(ordering, Unset):
        json_ordering = ordering.value

    params["ordering"] = json_ordering

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/kb/guides",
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
    q: str | Unset = UNSET,
    ordering: ListStaffGuidesOrdering | Unset = UNSET,
) -> Response[Error | KbArticlePage]:
    """List the staff guides.

     The **staff** knowledge base — the guides the admin console's "Learn how to use this" links open.
    Staff only, plus `kb.view`.

    ⚖️ Owner ruling 2026-09-08: staff guides live in the core knowledge base in a `staff` category,
    served only to signed-in staff through this console. They are **never** on the public site, never in
    a sitemap and never in `/llms.txt` — enforced by `KbCategory.audience`, read through the single
    predicate every non-staff read path goes through (`engine.kb.models.public_articles`).

    ⛔ Not `listKbArticles`. That is the AUTHORING queue: it returns drafts and the English source
    deliberately, because an author must see the text they are editing rather than a translation of it.
    This is a READER — published guides only, localised into the caller's language, in the same shape an
    anonymous reader receives.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        locale (str | Unset):
        q (str | Unset):
        ordering (ListStaffGuidesOrdering | Unset):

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
        q=q,
        ordering=ordering,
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
    q: str | Unset = UNSET,
    ordering: ListStaffGuidesOrdering | Unset = UNSET,
) -> Error | KbArticlePage | None:
    """List the staff guides.

     The **staff** knowledge base — the guides the admin console's "Learn how to use this" links open.
    Staff only, plus `kb.view`.

    ⚖️ Owner ruling 2026-09-08: staff guides live in the core knowledge base in a `staff` category,
    served only to signed-in staff through this console. They are **never** on the public site, never in
    a sitemap and never in `/llms.txt` — enforced by `KbCategory.audience`, read through the single
    predicate every non-staff read path goes through (`engine.kb.models.public_articles`).

    ⛔ Not `listKbArticles`. That is the AUTHORING queue: it returns drafts and the English source
    deliberately, because an author must see the text they are editing rather than a translation of it.
    This is a READER — published guides only, localised into the caller's language, in the same shape an
    anonymous reader receives.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        locale (str | Unset):
        q (str | Unset):
        ordering (ListStaffGuidesOrdering | Unset):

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
        q=q,
        ordering=ordering,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    locale: str | Unset = UNSET,
    q: str | Unset = UNSET,
    ordering: ListStaffGuidesOrdering | Unset = UNSET,
) -> Response[Error | KbArticlePage]:
    """List the staff guides.

     The **staff** knowledge base — the guides the admin console's "Learn how to use this" links open.
    Staff only, plus `kb.view`.

    ⚖️ Owner ruling 2026-09-08: staff guides live in the core knowledge base in a `staff` category,
    served only to signed-in staff through this console. They are **never** on the public site, never in
    a sitemap and never in `/llms.txt` — enforced by `KbCategory.audience`, read through the single
    predicate every non-staff read path goes through (`engine.kb.models.public_articles`).

    ⛔ Not `listKbArticles`. That is the AUTHORING queue: it returns drafts and the English source
    deliberately, because an author must see the text they are editing rather than a translation of it.
    This is a READER — published guides only, localised into the caller's language, in the same shape an
    anonymous reader receives.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        locale (str | Unset):
        q (str | Unset):
        ordering (ListStaffGuidesOrdering | Unset):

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
        q=q,
        ordering=ordering,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    locale: str | Unset = UNSET,
    q: str | Unset = UNSET,
    ordering: ListStaffGuidesOrdering | Unset = UNSET,
) -> Error | KbArticlePage | None:
    """List the staff guides.

     The **staff** knowledge base — the guides the admin console's "Learn how to use this" links open.
    Staff only, plus `kb.view`.

    ⚖️ Owner ruling 2026-09-08: staff guides live in the core knowledge base in a `staff` category,
    served only to signed-in staff through this console. They are **never** on the public site, never in
    a sitemap and never in `/llms.txt` — enforced by `KbCategory.audience`, read through the single
    predicate every non-staff read path goes through (`engine.kb.models.public_articles`).

    ⛔ Not `listKbArticles`. That is the AUTHORING queue: it returns drafts and the English source
    deliberately, because an author must see the text they are editing rather than a translation of it.
    This is a READER — published guides only, localised into the caller's language, in the same shape an
    anonymous reader receives.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        locale (str | Unset):
        q (str | Unset):
        ordering (ListStaffGuidesOrdering | Unset):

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
            q=q,
            ordering=ordering,
        )
    ).parsed
